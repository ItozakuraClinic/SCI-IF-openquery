import { createSignal, createMemo, createEffect } from "solid-js";

export type Locale = "en" | "zh";

const dict = {
  // top bar / hero
  tagline: {
    en: "Open static query · JCR 2020–2025 · CAS partitions · warning list",
    zh: "开放静态查询 · JCR 2020–2025 · 中科院分区 · 预警名单",
  },
  title: { en: "Journal Impact Factor / Partition Query", zh: "期刊影响因子 / 分区查询" },
  subtitle: {
    en: "Type a journal name or ISSN to get historical JCR impact factors, JCR subject quartiles, CAS major/minor partitions and the 2025 international warning list. Purely static; the data files can be curled directly, with an agent-callable interface.",
    zh: "输入期刊名或 ISSN，查 JCR 历年 IF、JCR 学科分区、中科院大类/小类分区与 2025 预警名单。纯静态页面，数据文件可直接 curl，附 agent 调用说明。",
  },
  placeholder: {
    en: "Journal name or ISSN, e.g. The Lancet / 0140-6736",
    zh: "期刊名或 ISSN，如 The Lancet / 0140-6736",
  },
  journalCount: { en: "journals · JCR 2025 · CAS 2025 · warning 2025", zh: "本期刊 · JCR 2025 版 · 中科院 2025 · 预警 2025" },
  loading: { en: "Loading data…", zh: "加载数据…" },
  loadFailed: { en: "Failed to load data:", zh: "数据加载失败：" },
  found: { en: "found (showing up to 60)", zh: "条结果(最多显示 60)" },
  noMatch: { en: "no matches", zh: "无匹配结果" },
  empty: {
    en: "No journal matched. Try a shorter name fragment or the standard ISSN (hyphens optional).",
    zh: "没有匹配的期刊。试试更短的刊名片段或标准 ISSN(不带连字符也行)。",
  },
  // detail sections
  ifHistory: { en: "Historical Impact Factor (JCR)", zh: "历年影响因子(JCR)" },
  jcrQuartile: { en: "JCR Subject Quartiles (2025)", zh: "JCR 学科分区(2025)" },
  casQuartile: { en: "CAS Partitions (2025)", zh: "中科院分区(2025)" },
  ifLabel: { en: "IF", zh: "IF" },
  jcrPrefix: { en: "JCR ", zh: "JCR " },
  casPrefix: { en: "CAS ", zh: "中科院 " },
  majorLabel: { en: "Major", zh: "大类" },
  topLabel: { en: "Top Journal", zh: "Top 期刊" },
  warnPrefix: { en: "2025 International Journal Warning List: ", zh: "2025 国际期刊预警名单：" },
  // footer
  footSourceH: { en: "Data & Updates", zh: "数据与更新" },
  footSource1a: { en: "Source: ", zh: "来源：" },
  footSource1b: {
    en: " (community redistribution, unofficial)",
    zh: "（社区再分发，非官方）",
  },
  footSource2: {
    en: "JIF is copyright Clarivate; for personal/academic lookup only.",
    zh: "JIF 版权归 Clarivate，仅供个人/学术查询。",
  },
  footSource3: { en: "Data refreshed each June after the new JCR release.", zh: "每年 6 月 JCR 发布后更新数据。" },
  footAgentH: { en: "Agent Calls", zh: "Agent 调用" },
  footAgentNote: {
    en: "Purely static: no backend, no auth, fully cacheable.",
    zh: "纯静态，无后端、无鉴权、可缓存。",
  },
  // controls
  langLabel: { en: "Language", zh: "语言" },
  themeLabel: { en: "Theme", zh: "主题" },
  themeLight: { en: "Light", zh: "浅色" },
  themeDark: { en: "Dark", zh: "深色" },
  themeSystem: { en: "System", zh: "跟随系统" },
} as const;

export type MsgKey = keyof typeof dict;

const LS_KEY = "sci-if-locale";

function detect(): Locale {
  try {
    const saved = localStorage.getItem(LS_KEY);
    if (saved === "en" || saved === "zh") return saved;
  } catch {
    /* storage unavailable */
  }
  return navigator.language?.toLowerCase().startsWith("zh") ? "zh" : "en";
}

const [locale, setLocale] = createSignal<Locale>(detect());

export function t(key: MsgKey): string {
  return dict[key][locale()];
}

export function setLocaleFn(next: Locale) {
  setLocale(next);
  try {
    localStorage.setItem(LS_KEY, next);
  } catch {
    /* ignore */
  }
}

export function cycleLocale() {
  setLocaleFn(locale() === "en" ? "zh" : "en");
}

// Keep <html lang> in sync so screen readers pick the right locale.
createEffect(
  () => locale(),
  (next) => {
    document.documentElement.lang = next === "zh" ? "zh-CN" : "en";
  }
);

// CAS major categories: data carries the Chinese names; map to English for the EN locale.
const casBigEn: Record<string, string> = {
  医学: "Medicine",
  社会学: "Sociology",
  工程技术: "Engineering & Technology",
  文学: "Literature",
  管理学: "Management",
  生物学: "Biology",
  农林科学: "Agriculture & Forestry",
  教育学: "Education",
  数学: "Mathematics",
  历史学: "History",
  哲学: "Philosophy",
  经济学: "Economics",
  计算机科学: "Computer Science",
  心理学: "Psychology",
  地球科学: "Earth Sciences",
  化学: "Chemistry",
  环境科学与生态学: "Environment & Ecology",
  艺术学: "Arts",
  材料科学: "Materials Science",
  物理与天体物理: "Physics & Astronomy",
  综合性期刊: "Multidisciplinary",
};

export function trCasBig(name: string | null | undefined): string {
  if (!name) return "—";
  return locale() === "en" ? casBigEn[name] ?? name : name;
}

const warnEn: Record<string, string> = {
  论文工厂: "paper mill",
};
export function trWarn(reason: string | null | undefined): string {
  if (!reason) return "";
  return locale() === "en" ? warnEn[reason] ?? reason : reason;
}

const noteEn: Record<string, string> = {
  MegaJournal: "Mega-Journal",
  中国SCI期刊支持计划: "China SCI Journal Support Program",
  '中英文期刊"同质等效"评价': 'Chinese/English journals "homogeneous & equivalent" review',
  "2025年《国际期刊预警名单》": "2025 International Journal Warning List",
};
export function trNote(note: string | null | undefined): string {
  if (!note) return "";
  return locale() === "en" ? noteEn[note] ?? note : note;
}

// CAS partition "1 区" → "light/dark" aware: zh "1 区 7/5603", en "Tier 1 7/5603".
export function trCasPart(p: [number, number | null, number | null] | null): string {
  if (!p) return "—";
  const rank = p[1] != null ? ` ${p[1]}/${p[2]}` : "";
  return locale() === "en" ? `Tier ${p[0]}${rank}` : `${p[0]} 区${rank}`;
}

const topEn: Record<string, string> = { 是: "Top Journal", 否: "" };
export function trTop(top: string | null | undefined): string {
  if (!top) return "";
  return locale() === "en" ? topEn[top] ?? top : top === "是" ? "Top" : top;
}

// CAS partition "1 区" → "Q1" style is wrong (CAS uses 区), keep "1st tier".
export function trTier(n: number | null | undefined): string {
  if (!n) return "";
  return locale() === "en" ? `${n} tier` : `${n} 区`;
}

export const localeSignal = createMemo(() => locale());
