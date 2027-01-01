#!/usr/bin/env python3
"""Census of every character the rendered site can display, per layer.

Layering contract (unicode-range must be mutually exclusive per glyph):
  L1 TsukuARd  : latin (basic + ext + currency + punctuation), greek, cyrillic
  L2 Sarasa JP : kana (incl. halfwidth), Japanese-only CJK (CJK Compat, kana ext)
  L2 Sarasa SC : CJK Unified (shared, Chinese-preferred glyphs), CJK punct
  L3 SourceSans3: latin only (safety net under TsukuARd for missing glyphs)
  L4 Noto Sans : every script NOT covered above (thai, arabic, devanagari, ...)
  L4 NotoCJK   : CJK Unified safety net under Sarasa SC
"""
import json, os, re, sys, unicodedata
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_chars():
    chars = set()
    # 1. all journal metadata (names rendered in cards)
    bundle = json.load(open(f"{BASE}/public/data/journals.json", encoding="utf-8"))
    def walk(o):
        if isinstance(o, str):
            chars.update(o)
        elif isinstance(o, dict):
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(bundle)
    # 2. every i18n string (en/zh dict + machine catalog)
    src = open(f"{BASE}/src/i18n.ts", encoding="utf-8").read()
    chars.update(src)
    cat = open(f"{BASE}/src/i18n-catalog.ts", encoding="utf-8").read()
    chars.update(cat)
    # 3. static UI text (index.html, App literals)
    for p in [f"{BASE}/index.html", f"{BASE}/src/App.tsx", f"{BASE}/src/data.ts"]:
        chars.update(open(p, encoding="utf-8").read())
    # 4. user-typed queries are unbounded -> keep full basic latin + common
    return chars

chars = load_chars()

def in_range(cp, ranges):
    return any(a <= cp <= b for a, b in ranges)

L1_LATIN = [(0x0021, 0x007E), (0x00A1, 0x00FF), (0x0100, 0x024F), (0x0250, 0x02AF),
            (0x0370, 0x0378), (0x0391, 0x03C9),  # greek
            (0x0400, 0x04FF)]  # cyrillic
L2_KANA = [(0x3040, 0x30FF), (0xFF61, 0xFF9F), (0x31F0, 0x31FF), (0xFE30, 0xFE52)]
L2_CJK = [(0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),
          (0x3000, 0x303F), (0xFF00, 0xFF5E),  # CJK punct + fullwidth
          (0x20000, 0x2A6DF), (0x2A700, 0x2EBEF), (0x30000, 0x323FF)]

def assign(ch):
    cp = ord(ch)
    if in_range(cp, L1_LATIN):
        return "tsukuard"
    if in_range(cp, L2_KANA):
        return "sarasa_jp"
    if in_range(cp, L2_CJK):
        return "sarasa_sc"
    if cp in (0x20, 0x09) or cp < 0x20:
        return "skip_control"
    return "noto_sans"  # everything else (thai, arabic, devanagari, hebrew, ...)

buckets = Counter()
details = {"tsukuard": Counter(), "sarasa_jp": Counter(), "sarasa_sc": Counter(), "noto_sans": Counter()}
for ch in sorted(chars):
    b = assign(ch)
    buckets[b] += 1
    if b in details and not unicodedata.category(ch).startswith(("P", "S", "Z")):
        details[b][ch] += 1

print("total unique chars:", len(chars))
print(buckets)
print()
# Show the non-latin stuff going to noto (must be full scripts, not missing latin)
noto_samples = sorted(details["noto_sans"], key=ord)[:80]
print("noto samples:", "".join(noto_samples))
tsu = sorted(details["tsukuard"], key=ord)
print("tsukuard nonbasic-latin samples:", "".join(c for c in tsu if ord(c) > 0x7E)[:60])
cjk = sorted(details["sarasa_sc"], key=ord)
print("sarasa_sc sample:", "".join(cjk[:40]))
kana = sorted(details["sarasa_jp"], key=ord)
print("sarasa_jp sample:", "".join(kana[:40]))
# CJK count (drives SARASA/NOTO-CJK subset size)
print("cjk unified count:", sum(1 for c in cjk if 0x4E00 <= ord(c) <= 0x9FFF))
