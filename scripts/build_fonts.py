#!/usr/bin/env python3
"""Self-hosted font pipeline for SCI-IF-openquery.

Produces woff2 subsets in public/fonts/ and generates src/fonts.css.

Cascade (body font stack):
  1. TsukuARd Gothic Std  (licensed; files dropped into fonts-src/tsukuard/)
  2. Sarasa Gothic SC     (CJK, CN forms — zh + journal data)
  3. Sarasa Gothic JP     (kana + JP-only kanji)
  4. Source Sans 3        (variable; latin/cyrillic completion)
  5. Noto Sans SC         (variable; CJK safety net)
  6. Noto Sans            (variable; all remaining scripts, safety net)

Per-glyph fallback within the family list handles missing glyphs, so
unicode-range overlaps between fallback layers are intentional.

SOURCES (none are committed — this repo ships only the built woff2 in
src/assets/fonts, ~1.2 MB). Point the FONT_SRC env var at a directory that
holds these downloads before running (the script does not fetch anything):
  Sarasa-TTC     -> sarasa-ttc.7z (be5invis/Sarasa-Gothic v1.0.44, OFL)
  Source Sans 3  -> SourceSans3.ttf (OFL)
  Noto Sans / SC -> NotoSans{,SC}.ttf + noto-scripts/ (per-script, OFL)
  TsukuARd (筑紫A丸ゴシック) -> fonts-src/tsukuard/ (user-licensed, gitignored —
                    never commit these; regenerate the 3 woff2 on demand)

Run with the fontTools/brotli-capable interpreter:
  FONT_SRC=/path/to/font-sources python3 scripts/build_fonts.py
"""
import json, os, re, shutil, subprocess, sys, unicodedata
from collections import Counter

import py7zr
from fontTools import ttLib
from fontTools.subset import Subsetter, Options
from fontTools.ttLib import TTFont, TTCollection

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Sarasa/Noto/Source-Sans-3 source downloads. Point FONT_SRC at the dir
# holding sarasa-ttc.7z, SourceSans3.ttf, NotoSans.ttf, NotoSansSC.ttf and
# noto-scripts/; the script re-downloads nothing.
SCRATCH = os.environ.get("FONT_SRC", "/tmp/fonts-src")
# Fonts live under src/assets so Vite treats them as build assets (hashed,
# correctly referenced from the inlined fonts.css) rather than public/ files.
OUT = f"{BASE}/src/assets/fonts"
TSU_SRC = f"{BASE}/fonts-src/tsukuard"
WEIGHTS = [400, 500, 600, 700]

# ---------------------------------------------------------------- census ---
def cjk(ch):
    cp = ord(ch)
    return (0x3400 <= cp <= 0x4DBF) or (0x4E00 <= cp <= 0x9FFF) or (0xF900 <= cp <= 0xFAFF) \
        or (0x3000 <= cp <= 0x303F) or (0x20000 <= cp <= 0x2A6DF) or (0x2A700 <= cp <= 0x2EBEF)

def latin_greek_cyrillic(ch):
    cp = ord(ch)
    return (0x0020 <= cp <= 0x007E) or (0x00A0 <= cp <= 0x02AF) \
        or (0x0370 <= cp <= 0x0378) or (0x0386 <= cp <= 0x03A9) or (0x03AA <= cp <= 0x03CF) \
        or (0x0400 <= cp <= 0x052F) or (0x1E00 <= cp <= 0x1EFF) \
        or (0x2000 <= cp <= 0x206F) or (0x2190 <= cp <= 0x2199) \
        or cp in (0x2116, 0x2122, 0x2190, 0x2194, 0x2212, 0x2264, 0x2265, 0x2502, 0x2514,
                  0x2550, 0x2551, 0x2554, 0x2557, 0x255A, 0x255D, 0x255E, 0x2561, 0x2566,
                  0x256D, 0x2570, 0x2571, 0x2574, 0x2575, 0x2578, 0x257B, 0x257C, 0x2583,
                  0x2584, 0x2587, 0x2588, 0x2593, 0x2594, 0x25A1, 0x2013, 0x2014)

def kana(ch):
    cp = ord(ch)
    return (0x3040 <= cp <= 0x30FF) or (0x31F0 <= cp <= 0x31FF) or (0xFE30 <= cp <= 0xFE52) \
        or (0xFF61 <= cp <= 0xFF9F) or cp in (0x30FB, 0x30FC, 0xFF5E, 0x301C, 0x301D, 0xFF9E, 0xFF9F, 0xFF62)

def fullwidth(ch):
    return 0xFF00 <= ord(ch) <= 0xFF5E

def all_text():
    t = ""
    bundle = json.load(open(f"{BASE}/public/data/journals.json", encoding="utf-8"))
    def walk(o):
        nonlocal t
        if isinstance(o, str): t += o
        elif isinstance(o, dict):
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(bundle)
    for p in [f"{BASE}/src/i18n.ts", f"{BASE}/index.html", f"{BASE}/src/App.tsx"]:
        t += open(p, encoding="utf-8").read()
    # per-locale catalog strings — these 73 locales drive the whole point of the
    # Noto Sans script safety net, so they must be in the census.
    cat = open(f"{BASE}/src/i18n-catalog.ts", encoding="utf-8").read()
    m = re.search(r"= (\{.*\});\s*$", cat, re.S)
    catalog = json.loads(m.group(1))
    t += "".join("".join(v.values()) for v in catalog.values())
    return t, catalog

ALL_TEXT, CATALOG = all_text()

cjk_sc = set()
cjk_jp = set()
latin_set = set()
other_set = set()
kana_set = set()

for ch in set(ALL_TEXT):
    if cjk(ch):
        cjk_sc.add(ch)  # zh + journal data default to SC
    elif kana(ch):
        kana_set.add(ch)
    elif latin_greek_cyrillic(ch):
        latin_set.add(ch)
    elif unicodedata.category(ch)[0] in ("P", "S", "Z"):
        latin_set.add(ch)  # punctuation: SS3/Noto render
    else:
        other_set.add(ch)

# Japanese UI kanji: characters used by the ja locale strings
ja_text = "".join(CATALOG.get("ja", {}).values())
for ch in set(ja_text):
    if cjk(ch):
        cjk_jp.add(ch)
# JP face = kana + JP kanji; SC face = everything else (superset for shared codepoints)
jp_only_cjk = cjk_jp - cjk_sc  # normally empty; shared codepoints go to SC
sc_face_chars = cjk_sc | {c for c in jp_only_cjk}  # keep shared in SC (CN forms dominate)
jp_face_chars = (cjk_jp | jp_only_cjk)  # JP face also carries shared (harmless, same codepoints)

# Punctuation that belongs to CJK faces
cjk_punct = {c for c in ALL_TEXT if cjk(c) or fullwidth(c) or 0x3000 <= ord(c) <= 0x303F}
sc_face_chars |= cjk_punct
jp_face_chars |= kana_set

# Noto Sans: all non-CJK scripts + latin/greek/cyrillic safety net
noto_chars = other_set | latin_set
# Noto Sans SC: full CJK safety net under Sarasa
noto_sc_chars = cjk_sc | cjk_jp | cjk_punct

print("census: sc_cjk=%d jp_cjk=%d kana=%d latin=%d other=%d" % (
    len(cjk_sc), len(cjk_jp), len(kana_set), len(latin_set), len(other_set)))

# ------------------------------------------------------------- utilities ---
def opts_for(chars):
    o = Options()
    o.flavor = "woff2"
    o.hinting = False
    o.legacy_cmap = True
    o.name_IDs = ["*"]
    o.name_languages = ["*"]
    o.name_legacy = True
    o.notdef_outline = True
    o.recommended_glyphs = True
    o.symbol_cmap = True
    o.safeguard_post = True
    o.layout_features = ["*"]  # keep ligatures/kerning for latin faces
    o.name_pruning = False
    return o, chars

def subset_save(font, chars, path, keep_variations=True):
    o = Options()
    o.flavor = "woff2"
    o.hinting = False
    o.legacy_cmap = True
    o.name_IDs = ["*"]
    o.name_languages = ["*"]
    o.name_legacy = True
    o.notdef_outline = True
    o.recommended_glyphs = True
    o.symbol_cmap = True
    o.safeguard_post = True
    o.layout_features = ["*"]
    o.name_pruning = False
    o.desubroutinize = "glyf" in font
    if keep_variations:
        o.variations = True
    sub = Subsetter(options=o)
    sub.populate(text="".join(sorted(set(chars))))
    sub.subset(font)
    # The fontTools subset CLI sets font.flavor itself; the API does NOT.
    # Without this every output is silently a TTF wearing a .woff2 name.
    font.flavor = o.flavor or None
    font.save(path)

def face_info(font):
    name = font["name"]
    fam = name.getDebugName(16) or name.getDebugName(1) or "?"
    subfam = name.getDebugName(17) or name.getDebugName(2) or "?"
    wc = font["OS/2"].usWeightClass
    return fam, subfam, wc

def find_sarasa(extract_dir):
    """Yield (family_prefix, weight, TTFont) for Sarasa SC/JP faces."""
    found = []
    for root, _, files in os.walk(extract_dir):
        for f in files:
            p = os.path.join(root, f)
            try:
                if f.lower().endswith(".ttc"):
                    col = TTCollection(p)
                    for i, font in enumerate(col.fonts):
                        fam, sub, wc = face_info(font)
                        found.append((fam, sub, wc, p, i))
                elif f.lower().endswith((".ttf", ".otf")):
                    font = ttLib.TTFont(p)
                    fam, sub, wc = face_info(font)
                    found.append((fam, sub, wc, p, None))
            except Exception as e:
                print("  skip", p, e)
    return found

def ttc_face_standalone(path, idx, cache_dir):
    """Extract one face from a TTC into a standalone TTF, then reload it.

    A TTC shares glyf/loca/post/VORG across all faces. Subsetting
    col.fonts[i] in place leaves those shared tables still keyed to the
    48-face pool, and Chromium rejects the saved file with 'Invalid font
    data' even though fontTools accepts it. Saving the face to its own TTF
    (which rewrites the tables consistently) and reloading detaches them.
    This save+reload path is what fontTools' subset CLI does implicitly."""
    from fontTools.ttLib import TTCollection
    col = TTCollection(path, lazy=True)
    face = col.fonts[idx]
    os.makedirs(cache_dir, exist_ok=True)
    tmp = os.path.join(cache_dir, os.path.basename(path) + f".face{idx}.ttf")
    if not os.path.exists(tmp):
        face.save(tmp)
    return TTFont(tmp)

# ---------------------------------------------------------------- build ----
os.makedirs(OUT, exist_ok=True)
built = []  # (family, subfamily, weight_or_range, filename, is_variable, unicode_ranges)

def emit(name, family, subfam, path, uranges, var_range=None):
    css_path = "./assets/fonts/" + os.path.basename(path)
    wspec = f"font-weight: {var_range[0]} {var_range[1]};" if var_range else "font-weight: 400;"
    built.append((family, subfam, wspec, css_path, var_range, uranges))
    print("  built %s (%.0f KB)" % (os.path.basename(path), os.path.getsize(path) / 1024))

def chars_to_uranges(chars):
    cps = sorted({ord(c) for c in chars})
    ranges, s, prev = [], None, None
    for cp in cps:
        if prev is None or cp > prev + 1:
            if s is not None:
                ranges.append((s, prev))
            s = cp
        prev = cp
    if s is not None:
        ranges.append((s, prev))
    out = []
    for a, b in ranges:
        if a == b: out.append(f"U+{a:04X}")
        else: out.append(f"U+{a:04X}-{b:04X}")
    return ", ".join(out)

def weight_spec(w, var_range):
    if var_range:
        return f"font-weight: {var_range[0]} {var_range[1]};"
    return f"font-weight: {w};"

# --- 1. Sarasa -------------------------------------------------------------
# Sarasa-TTC release layout: one .ttc per weight, 48 faces each
# (SC/TC/HC/J/K x Gothic/UI/Mono/Slab). Medium (500) does not exist —
# 500 reuses the Regular outlines (visually close enough for UI text).
print("== Sarasa ==")
extract_dir = f"{SCRATCH}/sarasa-extract"
sevenz = f"{SCRATCH}/sarasa-ttc.7z"
if os.path.exists(extract_dir):
    shutil.rmtree(extract_dir)
os.makedirs(extract_dir)
if os.path.exists(sevenz):
    with py7zr.SevenZipFile(sevenz) as z:
        z.extractall(extract_dir)
    print("extracted sarasa")

WEIGHT_FILE = {400: "Sarasa-Regular.ttc", 500: "Sarasa-Regular.ttc",
               600: "Sarasa-SemiBold.ttc", 700: "Sarasa-Bold.ttc"}
SC_IDX = JP_IDX = None
probe = f"{extract_dir}/{WEIGHT_FILE[400]}"
if os.path.exists(probe):
    col = TTCollection(probe)
    for i, font in enumerate(col.fonts):
        fam = (font["name"].getDebugName(16) or "").lower().replace(" ", "")
        if fam == "sarasagothicsc": SC_IDX = i
        elif fam == "sarasagothicj": JP_IDX = i
    print(f"sarasa face indices: SC={SC_IDX} JP={JP_IDX}")

for w, fname in sorted(WEIGHT_FILE.items()):
    p = f"{extract_dir}/{fname}"
    if SC_IDX is None or JP_IDX is None or not os.path.exists(p):
        print(f"  MISSING {fname} (SC_IDX={SC_IDX} JP_IDX={JP_IDX})")
        continue
    col = TTCollection(p)
    for tag, idx, chars in (("sc", SC_IDX, sc_face_chars),
                            ("jp", JP_IDX, jp_face_chars | kana_set)):
        outp = f"{OUT}/sarasa-{tag}-{w}.woff2"
        # Standalone extraction: the TTC shares glyf/loca/post/VORG across
        # all 48 faces; in-place subsetting leaves tables (VORG glyph
        # indices, loca) referencing the 48-face pool, which Chromium
        # rejects as 'Invalid font data' even though fontTools accepts it.
        font = ttc_face_standalone(p, idx, f"{SCRATCH}/sarasa-standalone")
        subset_save(font, chars, outp)
        family = "Sarasa Gothic SC" if tag == "sc" else "Sarasa Gothic JP"
        emit(f"fonts/sarasa-{tag}-{w}.woff2", family, "Regular", outp,
             [chars_to_uranges(chars)], var_range=(w, w))

# --- 2. Source Sans 3 (variable) -------------------------------------------
print("== Source Sans 3 ==")
ss3 = f"{SCRATCH}/SourceSans3.ttf"
if os.path.exists(ss3):
    font = ttLib.TTFont(ss3)
    fvar = font["fvar"]
    wmin = min(a.minValue for a in fvar.axes if a.axisTag == "wght")
    wmax = max(a.maxValue for a in fvar.axes if a.axisTag == "wght")
    outp = f"{OUT}/sourcesans3-var.woff2"
    subset_save(font, latin_set, outp, keep_variations=True)
    emit("fonts/sourcesans3-var.woff2", "Source Sans 3", "wght", outp,
         [chars_to_uranges(latin_set)], var_range=(int(wmin), int(wmax)))

# --- 3. Noto Sans (safety net: latin/cyrillic/greek + per-script fonts) -------
# google/fonts' NotoSans variable only covers latin/greek/cyrillic (+devanagari).
# The other 18 scripts the 73-locale catalog uses come from the notofonts
# per-script releases. Each is subsetted to the actual census chars and tagged
# under the single family "Noto Sans" with a unicode-range — the browser only
# downloads the scripts a page actually uses.
print("== Noto Sans ==")
ns = f"{SCRATCH}/NotoSans.ttf"
noto_uranges = []
if os.path.exists(ns):
    font = TTFont(ns)
    fvar = font["fvar"]
    wmin = min(a.minValue for a in fvar.axes if a.axisTag == "wght")
    wmax = max(a.maxValue for a in fvar.axes if a.axisTag == "wght")
    outp = f"{OUT}/notosans-var.woff2"
    subset_save(font, noto_chars, outp, keep_variations=True)
    emit("fonts/notosans-var.woff2", "Noto Sans", "wght", outp,
         [chars_to_uranges(noto_chars)], var_range=(int(wmin), int(wmax)))
    noto_uranges.append(chars_to_uranges(noto_chars))

SCRIPT_FONTS = {
    "NotoSansArabic-Regular.ttf": None,
    "NotoSansArmenian-Regular.ttf": None,
    "NotoSansBengali-Regular.ttf": None,
    "NotoSansDevanagari-Regular.ttf": None,
    "NotoSansEthiopic-Regular.ttf": None,
    "NotoSansGeorgian-Regular.ttf": None,
    "NotoSansGujarati-Regular.ttf": None,
    "NotoSansGurmukhi-Regular.ttf": None,
    "NotoSansHebrew-Regular.ttf": None,
    "NotoSansKannada-Regular.ttf": None,
    "NotoSansKhmer-Regular.ttf": None,
    "NotoSansLao-Regular.ttf": None,
    "NotoSansMalayalam-Regular.ttf": None,
    "NotoSansMyanmar-Regular.ttf": None,
    "NotoSansSinhala-Regular.ttf": None,
    "NotoSansTamil-Regular.ttf": None,
    "NotoSansTelugu-Regular.ttf": None,
    "NotoSansThai-Regular.ttf": None,
    "NotoSansKR-var.ttf": None,
}
for fname in sorted(SCRIPT_FONTS):
    p = f"{SCRATCH}/noto-scripts/{fname}"
    if not os.path.exists(p):
        print(f"  skip missing script font: {fname}")
        continue
    font = TTFont(p)
    cmap = font.getBestCmap() or {}
    have = {c for c in noto_chars if ord(c) in cmap}
    if len(have) < 8:
        print(f"  {fname}: no census chars in this font, skip")
        continue
    var = "fvar" in font
    tag = fname.replace("NotoSans", "noto").replace(".ttf", "").lower().replace("-", "")
    outp = f"{OUT}/{tag}.woff2"
    subset_save(font, have, outp, keep_variations=var)
    vrange = None
    if var:
        fvar = font["fvar"]
        vrange = (int(min(a.minValue for a in fvar.axes if a.axisTag == "wght")),
                  int(max(a.maxValue for a in fvar.axes if a.axisTag == "wght")))
    emit(f"fonts/{tag}.woff2", "Noto Sans", "wght" if var else "Regular", outp,
         [chars_to_uranges(have)], var_range=vrange)

# --- 4. Noto Sans SC (variable, CJK safety net) ------------------------------
print("== Noto Sans SC ==")
nsc = f"{SCRATCH}/NotoSansSC.ttf"
if os.path.exists(nsc):
    font = ttLib.TTFont(nsc)
    fvar = font["fvar"]
    wmin = min(a.minValue for a in fvar.axes if a.axisTag == "wght")
    wmax = max(a.maxValue for a in fvar.axes if a.axisTag == "wght")
    outp = f"{OUT}/notosanssc-var.woff2"
    subset_save(font, noto_sc_chars, outp, keep_variations=True)
    emit("fonts/notosanssc-var.woff2", "Noto Sans SC", "wght", outp,
         [chars_to_uranges(noto_sc_chars)], var_range=(int(wmin), int(wmax)))

# --- 5. TsukuARd (licensed; user-provided files) -----------------------------
# Files dropped into fonts-src/tsukuard/ are auto-subsetted on the next build.
# The font-family in @font-face is read from the file's name table, so the
# cascade entry matches whatever the actual file calls itself.
print("== TsukuARd ==")
TSU_FAMILY = None
# TsukuARd carries its own latin, kana and JP kanji — give it all three so the
# round style shows through before falling back to Sarasa/Source Sans 3.
tsu_chars = latin_set | kana_set | cjk_jp | {
    ch for ch in ALL_TEXT
    if unicodedata.category(ch)[0] in ("P", "S", "Z") and not cjk(ch) and not fullwidth(ch)
}
if os.path.isdir(TSU_SRC):
    tsu_files = [os.path.join(TSU_SRC, f) for f in sorted(os.listdir(TSU_SRC))
                 if f.lower().endswith((".otf", ".ttf", ".ttc"))]
    if tsu_files:
        for p in tsu_files:
            if p.lower().endswith(".ttc"):
                col = TTCollection(p)
                items = [(i, f) for i, f in enumerate(col.fonts)]
            else:
                items = [(None, ttLib.TTFont(p))]
            for i, font in items:
                fam, sub, wc = face_info(font)
                TSU_FAMILY = fam
                if wc not in WEIGHTS:
                    continue
                outp = f"{OUT}/tsukuard-{wc}.woff2"
                subset_save(font, tsu_chars, outp, keep_variations=("fvar" in font))
                emit(f"fonts/tsukuard-{wc}.woff2", fam, sub, outp,
                     [chars_to_uranges(tsu_chars)])
        print("  TsukuARd family name:", TSU_FAMILY)
    else:
        print("  no TsukuARd files yet — @font-face will be added when files land in fonts-src/tsukuard/")
else:
    os.makedirs(TSU_SRC, exist_ok=True)
    print("  created fonts-src/tsukuard/ (empty; awaiting user files)")

# --- emit fonts.css -----------------------------------------------------------
print("== fonts.css ==")
first = TSU_FAMILY or "TsukuARd Gothic Std"
stack = [f'"{first}"', '"Sarasa Gothic SC"', '"Sarasa Gothic JP"',
         '"Source Sans 3"', '"Noto Sans SC"', '"Noto Sans"', "sans-serif"]
# If no TsukuARd built, the first entry is just never resolved (harmless).
lines = [
    "/* Self-hosted font stack (all woff2 served from /fonts/).",
    "   Cascade per glyph: TsukuARd -> Sarasa SC -> Sarasa JP -> Source Sans 3 ->",
    "   Noto Sans SC -> Noto Sans -> system sans-serif. unicode-range overlaps",
    "   between fallback layers are intentional safety nets. */",
    ":root {",
    f"  --font-sans: {', '.join(stack)};",
    "}",
    "",
]
for family, subfam, wspec, rel, var_range, uranges in built:
    path = rel
    lines.append(f"@font-face {{")
    lines.append(f'  font-family: "{family}";')
    lines.append(f"  font-style: normal;")
    lines.append(f"  {wspec}")
    lines.append(f"  font-display: swap;")
    lines.append(f'  src: url("./{path}") format("woff2");')
    for ur in uranges:
        lines.append(f"  unicode-range: {ur};")
    lines.append("}")
    lines.append("")
open(f"{BASE}/src/fonts.css", "w", encoding="utf-8").write("\n".join(lines))

total = sum(os.path.getsize(os.path.join(OUT, os.path.basename(b[3]))) for b in built)
print(f"TOTAL: {len(built)} faces, {total/1024/1024:.2f} MB")
