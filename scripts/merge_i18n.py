#!/usr/bin/env python3
"""Extract the translation JSON from both subagent summary files, validate,
normalize, and emit src/i18n-catalog.ts."""
import json, re, sys

FILES = [
    "/home/cyanopica/.hermes/cache/delegation/subagent-summary-0-20261231_181754_199603.txt",
    "/home/cyanopica/.hermes/cache/delegation/subagent-summary-1-20261231_181754_224516.txt",
]

# The 32 UI keys the site uses (catalog only needs the 26 machine-translated
# ones; control labels fall back to English).
KNOWN_KEYS = [
    "tagline", "title", "subtitle", "placeholder", "journalCount",
    "loading", "loadFailed", "found", "noMatch", "empty",
    "ifHistory", "jcrQuartile", "casQuartile", "ifLabel",
    "jcrPrefix", "casPrefix", "majorLabel", "topLabel", "warnPrefix",
    "footSourceH", "footSource1a", "footSource1b",
    "footSource2", "footSource3", "footAgentH", "footAgentNote",
    "langLabel", "themeLabel", "themeLight", "themeDark", "themeSystem",
    "starLabel",
]

def extract_json(text):
    """Find the first balanced { ... } JSON object in the text."""
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    return None

def normalize(lang, obj, stats):
    """Keep only known keys with non-empty string values; enforce the fixed
    token / spacing constraints. Returns a cleaned dict."""
    out = {}
    for k, v in obj.items():
        if k not in KNOWN_KEYS:
            stats["dropped_extra_key"] += 1
            continue
        if not isinstance(v, str) or not v.strip():
            stats["dropped_bad_value"] += 1
            continue
        out[k] = v
    # Fixed tokens
    if "ifLabel" in out and out["ifLabel"] != "IF":
        out["ifLabel"] = "IF"; stats["fixed_iflabel"] += 1
    if "jcrPrefix" in out and out["jcrPrefix"] != "JCR ":
        out["jcrPrefix"] = "JCR "; stats["fixed_jcrprefix"] += 1
    if "casPrefix" in out and out["casPrefix"] != "CAS ":
        out["casPrefix"] = "CAS "; stats["fixed_casprefix"] += 1
    # Spacing contracts
    if "warnPrefix" in out and not out["warnPrefix"].endswith(" "):
        out["warnPrefix"] += " "; stats["fixed_warnprefix"] += 1
    if "footSource1a" in out and not out["footSource1a"].endswith(" "):
        out["footSource1a"] += " "; stats["fixed_foot1a"] += 1
    if "footSource1b" in out and not out["footSource1b"].startswith(" "):
        out["footSource1b"] = " " + out["footSource1b"]; stats["fixed_foot1b"] += 1
    return out

stats = {k: 0 for k in ["dropped_extra_key", "dropped_bad_value",
                        "fixed_iflabel", "fixed_jcrprefix", "fixed_casprefix",
                        "fixed_warnprefix", "fixed_foot1a", "fixed_foot1b"]}
catalog = {}
problems = []

for path in FILES:
    text = open(path, encoding="utf-8").read()
    raw = extract_json(text)
    if not raw:
        problems.append(f"no JSON found in {path}")
        continue
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        problems.append(f"JSON parse error in {path}: {e}")
        continue
    for lang, obj in data.items():
        if not isinstance(obj, dict):
            problems.append(f"lang {lang}: value is not an object")
            continue
        cleaned = normalize(lang, obj, stats)
        if len(cleaned) < 20:
            problems.append(f"lang {lang}: only {len(cleaned)} keys (suspicious)")
        # merge: first file wins on duplicate keys
        if lang in catalog:
            catalog[lang].update(cleaned)
        else:
            catalog[lang] = cleaned

print("languages:", len(catalog))
print("stats:", {k: v for k, v in stats.items() if v})
if problems:
    print("PROBLEMS:")
    for p in problems:
        print("  -", p)
else:
    print("no problems")

# Per-language key coverage report
missing = {}
for lang, obj in sorted(catalog.items()):
    core = [k for k in KNOWN_KEYS[:26] if k not in obj]
    if core:
        missing[lang] = core
print("langs missing some of the 26 core keys:", len(missing))
for l, m in list(missing.items())[:10]:
    print("  ", l, m)

# Emit the TS file
ordered = {}
for lang, obj in catalog.items():
    ordered[lang] = {k: obj[k] for k in KNOWN_KEYS if k in obj}
json_str = json.dumps(ordered, ensure_ascii=False, indent=1)
ts = (
    "// Machine-translated UI strings for locales other than en/zh.\n"
    "// Generated from the English source dict (i18n.ts) by an LLM translation\n"
    "// fan-out; missing keys fall back to English at runtime — never throw.\n"
    "import type { MsgKey } from \"./i18n\";\n\n"
    "export const catalog: Record<string, Partial<Record<MsgKey, string>>> = "
    + json_str + ";\n"
)
open("/home/cyanopica/work/jcr-query/src/i18n-catalog.ts", "w", encoding="utf-8").write(ts)
print("wrote src/i18n-catalog.ts,", len(ts), "chars")
