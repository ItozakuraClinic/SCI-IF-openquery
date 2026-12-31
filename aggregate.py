#!/usr/bin/env python3
"""Aggregate ShowJCR CSVs (JCR 2020-2025 + CAS 2025 + warning list 2025)
into compact JSON + TSV indexes for the static query site.

Output (data/):
  journals.json  - one record per journal (2025 JCR as primary), short keys
  jcr-flat.tsv   - flat table, grep/jq friendly for agents
  meta.json      - schema legend + provenance + counts
"""
import csv, json, re, os

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "src")
OUT = os.path.join(BASE, "out")
os.makedirs(OUT, exist_ok=True)

YEARS = list(range(2020, 2026))  # IF(2020) .. IF(2025); 2025 = JCR released 2026

def norm_name(s):
    s = (s or "").upper().strip()
    s = re.sub(r"[^A-Z0-9 ]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def norm_issn(s):
    return re.sub(r"[-\s]", "", (s or "").strip()).upper()

def fnum(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        v = float(s)
        return int(v) if v == int(v) else v
    except ValueError:
        return None

def parse_rank(s):
    # "1/333" -> [1, 333]
    s = (s or "").strip()
    m = re.match(r"(\d+)\s*/\s*(\d+)", s)
    if not m:
        return None
    return [int(m.group(1)), int(m.group(2))]

def parse_cas_part(s):
    # "3 [168/495]" -> (tier, rank, total)
    s = (s or "").strip()
    if not s:
        return None
    m = re.match(r"(\d)\s*\[\s*(\d+)\s*/\s*(\d+)\s*\]", s)
    if m:
        return [int(m.group(1)), int(m.group(2)), int(m.group(3))]
    if s.isdigit():
        return [int(s), None, None]
    return None

# ---------- read primary: JCR 2025 ----------
with open(os.path.join(SRC, "JCR2025-UTF8.csv"), encoding="utf-8-sig") as f:
    rows25 = list(csv.DictReader(f))
for r in rows25:
    r = { (k or "").strip(): (v or "").strip() for k, v in r.items() }

journals = {}   # key: norm ISSN print (fallback eissn, fallback name)
order = []

for r in rows25:
    issn = norm_issn(r.get("ISSN"))
    eissn = norm_issn(r.get("EISSN"))
    key = issn or eissn or norm_name(r.get("Journal"))
    rec = {
        "n": r.get("Journal", "").strip(),
        "i": issn or None,
        "e": eissn or None,
        "w": r.get("Web of Science", "").strip() or None,
        "if": [None] * len(YEARS),   # index = year-2020
        "q": [None] * len(YEARS),
        "c": [],                     # categories 2025
        "cr": [],                    # [quartile, [rank,total]] per category 2025
        "cas": None,
        "warn": None,
    }
    rec["if"][5] = fnum(r.get("IF(2025)"))
    for k in range(1, 7):
        cat = r.get(f"Category_{k}", "").strip()
        if not cat:
            continue
        rec["c"].append(cat)
        q = r.get(f"IF Quartile(2025)_{k}", "").strip() or None
        rk = parse_rank(r.get(f"IF Rank(2025)_{k}"))
        rec["cr"].append([q, rk])
    if rec["cr"]:
        rec["q"][5] = rec["cr"][0][0]
    journals[key] = rec
    order.append(key)

def get_rec(issn_p, issn_e, name):
    k = norm_issn(issn_p) or norm_issn(issn_e) or norm_name(name)
    return journals.get(k), k

# ---------- merge historical IF: 2023, 2024 by ISSN ----------
for year, fname, issn_col, if_col, q_col in [
    (2023, "JCR2023-UTF8.csv", "ISSN", "IF(2023)", "IF Quartile(2023)"),  # key is stripped; raw header has a leading space
    (2024, "JCR2024-UTF8.csv", "ISSN", "IF(2024)", "IF Quartile(2024)"),
]:
    with open(os.path.join(SRC, fname), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    matched = 0
    for r in rows:
        r = { (k or "").strip(): (v or "").strip() for k, v in r.items() }
        rec, _ = get_rec(r.get(issn_col), r.get("EISSN") or r.get("eISSN"), r.get("Journal"))
        if rec is None:
            continue
        rec["if"][year - 2020] = fnum(r.get(if_col))
        q = (r.get(q_col) or "").strip() or None
        if q:
            rec["q"][year - 2020] = q
        matched += 1
    print(f"JCR{year}: matched {matched}/{len(rows)}")

# ---------- merge historical IF: 2020-2022 by name ----------
by_name = { norm_name(rec["n"]): rec for rec in journals.values() }
for year in (2020, 2021, 2022):
    if_col = f"IF({year})" if year >= 2021 else f"IF ({year})"
    q_col = f"IF Quartile({year})"
    with open(os.path.join(SRC, f"JCR{year}-UTF8.csv"), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    matched = 0
    for r in rows:
        r = { (k or "").strip(): (v or "").strip() for k, v in r.items() }
        rec = by_name.get(norm_name(r.get("Journal")))
        if rec is None:
            continue
        if rec["if"][year - 2020] is None:
            rec["if"][year - 2020] = fnum(r.get(if_col))
        if q_col in r and not rec["q"][year - 2020]:
            rec["q"][year - 2020] = (r.get(q_col) or "").strip() or None
        matched += 1
    print(f"JCR{year}: name-matched {matched}/{len(rows)}")

# ---------- CAS 2025 ----------
with open(os.path.join(SRC, "FQBJCR2025-UTF8.csv"), encoding="utf-8-sig") as f:
    cas_rows = list(csv.DictReader(f))
cas_matched = cas_unmatched = 0
for r in cas_rows:
    r = { (k or "").strip(): (v or "").strip() for k, v in r.items() }
    issn_pair = r.get("ISSN/EISSN", "")
    parts = [p for p in issn_pair.split("/")]
    issn_p = norm_issn(parts[0]) if parts else None
    issn_e = norm_issn(parts[1]) if len(parts) > 1 else None
    rec, _ = get_rec(issn_p, issn_e, r.get("Journal"))
    if rec is None:
        cas_unmatched += 1
        continue
    small = []
    for k in range(1, 6):
        sname = r.get(f"小类{k}", "").strip()
        if not sname:
            continue
        small.append([sname, parse_cas_part(r.get(f"小类{k}分区"))])
    rec["cas"] = {
        "big": r.get("大类", "").strip() or None,
        "bp": parse_cas_part(r.get("大类分区")),
        "top": r.get("Top", "").strip() or None,
        "s": small,
        "note": r.get("标注", "").strip() or None,
    }
    cas_matched += 1
print(f"CAS2025: matched {cas_matched}, unmatched {cas_unmatched}")

# ---------- warning list 2025 ----------
warn_by_name = {}
with open(os.path.join(SRC, "GJQKYJMD2025.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        warn_by_name[norm_name(r.get("Journal"))] = (r.get("预警原因（2025）") or "").strip() or None
warn_cnt = 0
for rec in journals.values():
    reason = warn_by_name.get(norm_name(rec["n"]))
    if reason:
        rec["warn"] = reason
        warn_cnt += 1
    elif rec["cas"] and rec["cas"].get("note") == "2025年《国际期刊预警名单》":
        rec["warn"] = "2025年《国际期刊预警名单》"
        warn_cnt += 1
print(f"warning list: {warn_cnt} journals")

# ---------- drop empty records (no name) ----------
order = [k for k in order if journals[k]["n"]]

# ---------- emit journals.json ----------
years = YEARS
with open(os.path.join(OUT, "journals.json"), "w", encoding="utf-8") as f:
    json.dump({"years": years, "journals": [journals[k] for k in order]}, f,
              ensure_ascii=False, separators=(",", ":"))
print(f"journals.json records: {len(order)}")

# ---------- emit flat TSV (agent-friendly) ----------
def ifhist(rec):
    return "|".join("" if v is None else str(v) for v in rec["if"])

with open(os.path.join(OUT, "jcr-flat.tsv"), "w", encoding="utf-8") as f:
    f.write("journal\tissn\teissn\twos\tif2020\tif2021\tif2022\tif2023\tif2024\tif2025\t"
            "q2022\tq2023\tq2024\tq2025\tcat1\tcat1_rank\tcas_big\tcas_big_part\tcas_top\twarning\n")
    for k in order:
        rec = journals[k]
        cas = rec["cas"] or {}
        cr0 = rec["cr"][0] if rec["cr"] else [None, None]
        rank = f"{cr0[1][0]}/{cr0[1][1]}" if cr0[1] else ""
        f.write("\t".join([
            rec["n"], rec["i"] or "", rec["e"] or "", rec["w"] or "",
            *["" if v is None else str(v) for v in rec["if"]],
            rec["q"][2] or "", rec["q"][3] or "", rec["q"][4] or "", rec["q"][5] or "",
            (rec["c"][0] if rec["c"] else ""), rank,
            cas.get("big") or "",
            (f"{cas['bp'][0]}区" if cas.get("bp") else ""),
            cas.get("top") or "",
            rec["warn"] or "",
        ]) + "\n")
print("jcr-flat.tsv written")

# ---------- warning list standalone (covers journals absent from JCR 2025) ----------
warn_full = {}
with open(os.path.join(SRC, "GJQKYJMD2025.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        warn_full[(r.get("Journal") or "").strip()] = (r.get("预警原因（2025）") or "").strip()
with open(os.path.join(OUT, "warn-2025.json"), "w", encoding="utf-8") as f:
    json.dump({"year": 2025, "journals": warn_full}, f, ensure_ascii=False, indent=1)
print("warn-2025.json written")

# ---------- meta ----------
meta = {
    "years": years,
    "note": "if/q arrays align with 'years'. cr[i]=[quartile,[rank,total]] for category c[i]. "
            "cas.bp=[tier 1-4, rank, total]. Source: github.com/hitfyd/ShowJCR (raw ShowJCR CSVs).",
    "record_count": len(order),
    "fields": {
        "n": "journal name (JCR 2025 spelling)", "i": "print ISSN", "e": "electronic ISSN",
        "w": "WoS index (SCIE/SSCI/AHCI/ESCI/...)", "if": "IF per year (null if not in that year's JCR)",
        "q": "JCR quartile per year (primary category; 2022+ only)", "c": "JCR categories (2025)",
        "cr": "[quartile, [rank, total]] per JCR category (2025)",
        "cas": "CAS 2025: big category, big partition [tier,rank,total], top flag, small categories, note",
        "warn": "2025 international warning-list reason, or null",
    },
    "provenance": {
        "source_repo": "https://github.com/hitfyd/ShowJCR",
        "files": ["JCR2020..2025-UTF8.csv", "FQBJCR2025-UTF8.csv", "GJQKYJMD2025.csv"],
        "jcr_release": "JCR 2025 edition (Clarivate, released June 2026), 22,643 journals",
        "license_note": "JIF data copyright Clarivate; this dataset is a non-official community redistribution for personal/academic lookup only.",
    },
}
with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print("meta.json written")
