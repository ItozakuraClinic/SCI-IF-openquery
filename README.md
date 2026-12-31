# SCI-IF-openquery

期刊影响因子 / 分区开放静态查询。输入期刊名或 ISSN，返回 JCR 历年 IF（2020–2025）、JCR 学科分区、中科院大类/小类分区和 2025 国际期刊预警名单。

纯静态页面：没有后端、没有鉴权、没有 cookie。数据就是几个可直接 `curl` 的 JSON/TSV 文件，页面只是它们的可视化外壳。

## 使用

打开站点（GitHub Pages），在输入框里填期刊名或 ISSN（连字符可省），回车出结果，点卡片展开详情。

## 数据文件（agent 调用接口）

所有文件与页面同源部署，路径前缀相同。以下以站点根 `BASE` 指代（部署后为 `https://<user>.github.io/SCI-IF-openquery/`，本仓库开发态为 `./`）。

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

`if`/`q` 数组下标与 `years` 对齐。历史年份缺数据是真实的：JCR 2020 只覆盖 SCIE/SSCI 等（约 1.3 万本），逐年扩展到 2025 的 22,643 本。

## 数据来源与更新

- 原始 CSV 来自 [hitfyd/ShowJCR](https://github.com/hitfyd/ShowJCR)（社区再分发，非 Clarivate 官方）：`JCR2020–2025-UTF8.csv`、`FQBJCR2025-UTF8.csv`（中科院分区）、`GJQKYJMD2025.csv`（预警名单）。
- 合并脚本 `aggregate.py`：以 JCR 2025 为主表，2023/2024 按 ISSN 对齐，2020–2022 按刊名对齐（早期表无 ISSN），中科院 2025 按 ISSN 对齐，预警名单双路合并。
- 每年 6 月 JCR 发布后，上游仓库更新 CSV，本仓库同步跑一次 `python3 aggregate.py && npm run build` 即可。

### 数据边界

- 中科院分区目前只有 2025 一年（上游仅提供最新版）。
- 2023 分区数据来自单学科口径（当年 JCR 改版前），与 2024/2025 的多学科口径不完全可比。
- 22,643 本中有约 1,761 本（多为 2025 新收录/停刊过渡期刊）匹配不到中科院分区。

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
