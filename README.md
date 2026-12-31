# SCI-IF-openquery

[![Deploy (GitHub Pages)](https://github.com/artefaritaKuniklo/SCI-IF-openquery/actions/workflows/deploy.yml/badge.svg)](https://github.com/artefaritaKuniklo/SCI-IF-openquery/actions/workflows/deploy.yml)
[![Live site](https://img.shields.io/badge/live-https%3A%2F%2Fartefaritakuniklo.github.io%2FSCI--IF--openquery-2ea44f)](https://artefaritakuniklo.github.io/SCI-IF-openquery/)

An open, static query for journal impact factors and rankings. Type a journal name or ISSN and get JCR impact factors (2020–2025), JCR subject quartiles, CAS (Chinese Academy of Sciences) major/minor-category rankings, and the 2025 international journal warning list.

Purely static: no backend, no authentication, no cookies. The data is just a few JSON/TSV files you can `curl` directly; the page is only a visualization shell around them.

## Usage

Open the site (GitHub Pages), type a journal name or ISSN (hyphens optional) into the input box, and results appear as you type. Click a card to expand full details.

## Data files (agent-callable interface)

All files deploy from the same origin as the page. `BASE` below means the site root (`https://<user>.github.io/SCI-IF-openquery/` in production, `./` in this repo's dev/preview).

| File | Contents | Size |
|---|---|---|
| `data/journals.json` | Full journal records (JCR 2025 primary table + historical IF + CAS 2025 + warning list) | ~8 MB |
| `data/jcr-flat.tsv` | Flat TSV, one journal per line, friendly to `grep`/`cut`/`awk` | ~3 MB |
| `data/meta.json` | Field legend, year-alignment notes, provenance | 1 KB |
| `data/warn-2025.json` | 2025 warning list as a standalone file (includes journals missing from the JCR 2025 primary table) | <1 KB |

### Typical calls

```bash
# One-line flat lookup: Lancet by ISSN
curl -s "$BASE/data/jcr-flat.tsv" | grep -i "^0140-6736\|^LANCET"

# Fuzzy lookup by name fragment
curl -s "$BASE/data/jcr-flat.tsv" | grep -i "neuro"

# Full JSON, build your own index
curl -s "$BASE/data/journals.json"
```

### `jcr-flat.tsv` columns

```
journal  issn  eissn  wos
if2020  if2021  if2022  if2023  if2024  if2025
q2022  q2023  q2024  q2025       (JCR quartile, primary subject, from 2022)
cat1  cat1_rank                     (JCR 2025 first subject + rank)
cas_big  cas_big_part  cas_top      (CAS 2025 major category / major partition / Top)
warning                             (2025 warning reason; empty = not warned)
```

### `journals.json` record shape

```jsonc
{
  "years": [2020, 2021, 2022, 2023, 2024, 2025],
  "journals": [
    {
      "n": "LANCET",              // journal name
      "i": "01406736",            // print ISSN
      "e": "1474547X",            // electronic ISSN
      "w": "SCIE",                // WoS index
      "if": [79.3, 202.7, 168.9, 98.4, 88.5, 109],  // IF by year, null where absent
      "q": [null, null, "Q1", "Q1", "Q1", "Q1"],    // JCR quartile by year (from 2022)
      "c": ["MEDICINE, GENERAL & INTERNAL"],         // JCR 2025 subjects
      "cr": [["Q1", [1, 336]]],                      // [quartile, [rank, total]] per subject in c
      "cas": {                                  // CAS 2025, or null
        "big": "医学", "bp": [1, 7, 5603],      // major category / [partition, rank, total]
        "top": "是",
        "s": [["MEDICINE, GENERAL & INTERNAL 医学：内科", [1, 2, 327]]],
        "note": null
      },
      "warn": null                     // warning reason, or null
    }
  ]
}
```

The `if`/`q` arrays are index-aligned with `years`. Missing historical values are real, not a bug: JCR 2020 covered roughly 13k SCIE/SSCI titles, growing to 22,643 by the 2025 edition.

## Data source and updates

- Raw CSVs come from [hitfyd/ShowJCR](https://github.com/hitfyd/ShowJCR) (a community redistribution, not the official Clarivate release): `JCR2020–2025-UTF8.csv`, `FQBJCR2025-UTF8.csv` (CAS rankings), `GJQKYJMD2025.csv` (warning list).
- Merge script `aggregate.py`: JCR 2025 as the primary table; 2023/2024 aligned by ISSN; 2020–2022 aligned by name (the early tables carry no ISSN); CAS 2025 aligned by ISSN; warning list merged through both name and CAS-note paths.
- Once a year, after Clarivate releases the new JCR (June) and the upstream repo refreshes its CSVs, run `python3 aggregate.py`, copy `out/` into `public/data/`, commit, and push.

### Data caveats

- CAS rankings are available for 2025 only (upstream ships the latest year exclusively).
- The 2023 quartiles use the pre-2024 single-subject JCR scheme, so they are not directly comparable with the multi-subject 2024/2025 editions.
- About 1,761 of the 22,643 journals (mostly newly indexed or in a suppression transition) do not match a CAS partition.

## Building

```bash
npm install
python3 aggregate.py     # generate out/* from src/*.csv
cp out/{journals.json,jcr-flat.tsv,meta.json,warn-2025.json} public/data/
npm run build            # tsc + vite, output in dist/
```

Deploys to GitHub Pages (Actions, see `.github/workflows/deploy.yml`). The aggregated data is committed under `public/data/`; Vite copies `public/` into `dist/` at build time, so CI is just `npm ci && npm run build`. To update the data: drop fresh upstream CSVs into `src/`, run `aggregate.py`, copy `out/` into `public/data/`, commit and push. `src/*.csv` is gitignored to keep the repo lean.

## License and data notice

Code: MIT. JIF/JCR data is copyright Clarivate; CAS ranking data is copyright the National Science Library, CAS. This repo is a non-commercial, personal/academic re-aggregation and does not carry any license for commercial use; respect the upstream terms.

---

# SCI-IF-openquery（中文）

期刊影响因子 / 分区开放静态查询。输入期刊名或 ISSN，返回 JCR 历年影响因子（2020–2025）、JCR 学科分区、中科院大类/小类分区和 2025 国际期刊预警名单。

纯静态页面：没有后端、没有鉴权、没有 cookie。数据就是几个可直接 `curl` 的 JSON/TSV 文件，页面只是它们的可视化外壳。

## 使用

打开站点（GitHub Pages），在输入框里填期刊名或 ISSN（连字符可省），输入即出结果，点卡片展开详情。

## 数据文件（agent 调用接口）

所有文件与页面同源部署。下文以站点根 `BASE` 指代（线上为 `https://<user>.github.io/SCI-IF-openquery/`，本仓库开发态为 `./`）。

| 文件 | 内容 | 大小 |
|---|---|---|
| `data/journals.json` | 全量期刊记录（JCR 2025 主表 + 历年 IF + 中科院 2025 + 预警） | ~8 MB |
| `data/jcr-flat.tsv` | 扁平 TSV，每本期刊一行，适合 `grep`/`cut`/`awk` | ~3 MB |
| `data/meta.json` | 字段图例、年份对齐说明、数据来源 | 1 KB |
| `data/warn-2025.json` | 2025 预警名单独立文件（含不在 JCR 2025 主表内的期刊） | <1 KB |

### 典型调用

```bash
# 单行扁平查询:按 ISSN 查 Lancet
curl -s "$BASE/data/jcr-flat.tsv" | grep -i "^0140-6736\|^LANCET"

# 按刊名模糊查
curl -s "$BASE/data/jcr-flat.tsv" | grep -i "neuro"

# 全量 JSON,自己建索引
curl -s "$BASE/data/journals.json"
```

### `jcr-flat.tsv` 列定义

```
journal  issn  eissn  wos
if2020  if2021  if2022  if2023  if2024  if2025
q2022  q2023  q2024  q2025       (JCR 分区,主学科,2022 年起)
cat1  cat1_rank                     (JCR 2025 第一学科 + 排名)
cas_big  cas_big_part  cas_top      (中科院 2025 大类 / 大类分区 / Top)
warning                             (2025 预警原因,空 = 未预警)
```

### `journals.json` 记录结构

```jsonc
{
  "years": [2020, 2021, 2022, 2023, 2024, 2025],
  "journals": [
    {
      "n": "LANCET",              // 刊名
      "i": "01406736",            // 纸质 ISSN
      "e": "1474547X",            // 电子 ISSN
      "w": "SCIE",                // WoS 索引
      "if": [79.3, 202.7, 168.9, 98.4, 88.5, 109],  // 历年 IF,缺年 = null
      "q": [null, null, "Q1", "Q1", "Q1", "Q1"],    // 历年 JCR 分区(2022 起)
      "c": ["MEDICINE, GENERAL & INTERNAL"],         // JCR 2025 学科
      "cr": [["Q1", [1, 336]]],                      // [分区, [排名, 总数]] 对应 c
      "cas": {                                  // 中科院 2025,无 = null
        "big": "医学", "bp": [1, 7, 5603],      // 大类 / [分区, 排名, 总数]
        "top": "是",
        "s": [["MEDICINE, GENERAL & INTERNAL 医学：内科", [1, 2, 327]]],
        "note": null
      },
      "warn": null                     // 预警原因,无 = null
    }
  ]
}
```

`if`/`q` 数组下标与 `years` 对齐。历史年份缺数据是真实的：JCR 2020 只覆盖约 1.3 万本（SCIE/SSCI 等），逐年扩展到 2025 版的 22,643 本。

## 数据来源与更新

- 原始 CSV 来自 [hitfyd/ShowJCR](https://github.com/hitfyd/ShowJCR)（社区再分发，非 Clarivate 官方）：`JCR2020–2025-UTF8.csv`、`FQBJCR2025-UTF8.csv`（中科院分区）、`GJQKYJMD2025.csv`（预警名单）。
- 合并脚本 `aggregate.py`：以 JCR 2025 为主表，2023/2024 按 ISSN 对齐，2020–2022 按刊名对齐（早期表无 ISSN），中科院 2025 按 ISSN 对齐，预警名单双路合并。
- 每年 6 月 JCR 发布、上游仓库更新 CSV 后，本地跑 `python3 aggregate.py`，把 `out/` 拷进 `public/data/`，提交推送即可。

### 数据边界

- 中科院分区目前只有 2025 一年（上游仅提供最新版）。
- 2023 分区数据来自 2024 改版前的单学科口径，与 2024/2025 的多学科口径不完全可比。
- 22,643 本中有约 1,761 本（多为新收录/停刊过渡期刊）匹配不到中科院分区。

## 构建

```bash
npm install
python3 aggregate.py     # 从 src/*.csv 生成 out/*
cp out/{journals.json,jcr-flat.tsv,meta.json,warn-2025.json} public/data/
npm run build            # tsc + vite,产物在 dist/
```

部署走 GitHub Pages（Actions 自动构建，见 `.github/workflows/deploy.yml`）。数据文件提交在 `public/data/`，Vite 构建时原样拷入 `dist/`，CI 只做 `npm ci && npm run build`。数据更新流程：上游 CSV 更新后，本地 `src/` 放新 CSV，跑 `aggregate.py`，把 `out/` 拷进 `public/data/`，提交推送即可（`src/*.csv` 不入版本控制，避免 repo 膨胀）。

## 许可与数据声明

代码 MIT。JIF/JCR 数据版权归 Clarivate，中科院分区数据版权归中国科学院文献情报中心；本仓库属于个人学术用途的数据再聚合，不提供商业使用授权，请遵守各自原始许可。
