import { createSignal, createMemo, createEffect } from "solid-js";
import { catalog } from "./i18n-catalog";

export type Locale = string;

// Canonical UI strings. English is the fallback for every locale.
export const dict = {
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
  ifHistory: { en: "Historical Impact Factor (JCR)", zh: "历年影响因子(JCR)" },
  jcrQuartile: { en: "JCR Subject Quartiles (2025)", zh: "JCR 学科分区(2025)" },
  casQuartile: { en: "CAS Partitions (2025)", zh: "中科院分区(2025)" },
  ifLabel: { en: "IF", zh: "IF" },
  jcrPrefix: { en: "JCR ", zh: "JCR " },
  casPrefix: { en: "CAS ", zh: "中科院 " },
  majorLabel: { en: "Major", zh: "大类" },
  topLabel: { en: "Top Journal", zh: "Top 期刊" },
  warnPrefix: { en: "2025 International Journal Warning List: ", zh: "2025 国际期刊预警名单：" },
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
  langLabel: { en: "Language", zh: "语言" },
  themeLabel: { en: "Theme", zh: "主题" },
  themeLight: { en: "Light", zh: "浅色" },
  themeDark: { en: "Dark", zh: "深色" },
  themeSystem: { en: "System", zh: "跟随系统" },
  starLabel: { en: "Star", zh: "Star" },
} as const;

export type MsgKey = keyof typeof dict;

const MSG_KEYS = Object.keys(dict) as MsgKey[];

// Flat English view of the authored dict, used as the universal fallback.
const EN_FLAT: Record<MsgKey, string> = Object.fromEntries(
  MSG_KEYS.map((k) => [k, (dict[k] as { en: string }).en])
) as Record<MsgKey, string>;

// Flat Chinese view of the authored dict.
const ZH_FLAT: Record<MsgKey, string> = Object.fromEntries(
  MSG_KEYS.map((k) => [k, (dict[k] as { zh: string }).zh])
) as Record<MsgKey, string>;

// Native names for the language dropdown. en/zh are first; the rest are
// ordered roughly by global speaker population. Every code here has an entry
// in `catalog` (or is en/zh, which live in `dict`).
export const LOCALES: { code: string; name: string }[] = [
  { code: "en", name: "English" },
  { code: "zh", name: "中文（简体）" },
  { code: "zh-TW", name: "中文（繁體）" },
  { code: "ja", name: "日本語" },
  { code: "ko", name: "한국어" },
  { code: "de", name: "Deutsch" },
  { code: "fr", name: "Français" },
  { code: "es", name: "Español" },
  { code: "pt", name: "Português" },
  { code: "pt-BR", name: "Português (Brasil)" },
  { code: "ru", name: "Русский" },
  { code: "it", name: "Italiano" },
  { code: "nl", name: "Nederlands" },
  { code: "pl", name: "Polski" },
  { code: "tr", name: "Türkçe" },
  { code: "ar", name: "العربية" },
  { code: "he", name: "עברית" },
  { code: "fa", name: "فارسی" },
  { code: "ur", name: "اردو" },
  { code: "hi", name: "हिन्दी" },
  { code: "bn", name: "বাংলা" },
  { code: "ta", name: "தமிழ்" },
  { code: "te", name: "తెలుగు" },
  { code: "ml", name: "മലയാളം" },
  { code: "kn", name: "ಕನ್ನಡ" },
  { code: "mr", name: "मराठी" },
  { code: "gu", name: "ગુજરાતી" },
  { code: "pa", name: "ਪੰਜਾਬੀ" },
  { code: "th", name: "ไทย" },
  { code: "vi", name: "Tiếng Việt" },
  { code: "id", name: "Bahasa Indonesia" },
  { code: "ms", name: "Bahasa Melayu" },
  { code: "tl", name: "Filipino" },
  { code: "my", name: "မြန်မာ" },
  { code: "km", name: "ខ្មែរ" },
  { code: "lo", name: "ລາວ" },
  { code: "ne", name: "नेपाली" },
  { code: "si", name: "සිංහල" },
  { code: "sw", name: "Kiswahili" },
  { code: "af", name: "Afrikaans" },
  { code: "am", name: "አማርኛ" },
  { code: "so", name: "Soomaali" },
  { code: "ha", name: "Hausa" },
  { code: "yo", name: "Yorùbá" },
  { code: "zu", name: "isiZulu" },
  { code: "sn", name: "chiShona" },
  { code: "lg", name: "Luganda" },
  { code: "sv", name: "Svenska" },
  { code: "da", name: "Dansk" },
  { code: "nb", name: "Norsk bokmål" },
  { code: "fi", name: "Suomi" },
  { code: "is", name: "Íslenska" },
  { code: "et", name: "Eesti" },
  { code: "lv", name: "Latviešu" },
  { code: "lt", name: "Lietuvių" },
  { code: "cs", name: "Čeština" },
  { code: "sk", name: "Slovenčina" },
  { code: "hu", name: "Magyar" },
  { code: "ro", name: "Română" },
  { code: "bg", name: "Български" },
  { code: "uk", name: "Українська" },
  { code: "be", name: "Беларуская" },
  { code: "hr", name: "Hrvatski" },
  { code: "sr", name: "Српски" },
  { code: "bs", name: "Bosanski" },
  { code: "sl", name: "Slovenščina" },
  { code: "mk", name: "Македонски" },
  { code: "sq", name: "Shqip" },
  { code: "el", name: "Ελληνικά" },
  { code: "ca", name: "Català" },
  { code: "eu", name: "Euskara" },
  { code: "gl", name: "Galego" },
  { code: "cy", name: "Cymraeg" },
  { code: "ga", name: "Gaeilge" },
  { code: "mt", name: "Malti" },
  { code: "la", name: "Latina" },
  { code: "kk", name: "Қазақша" },
  { code: "ky", name: "Кыргызча" },
  { code: "uz", name: "Oʻzbekcha" },
  { code: "az", name: "Azərbaycanca" },
  { code: "ka", name: "ქართული" },
  { code: "hy", name: "Հայերեն" },
  { code: "mn", name: "Монгол" },
  { code: "bo", name: "བོད་སྐད" },
  { code: "ps", name: "پښتو" },
  { code: "ku", name: "Kurdî" },
  { code: "ug", name: "ئۇيغۇرچە" },
];

const LS_KEY = "sci-if-locale";
const KNOWN = new Set(LOCALES.map((l) => l.code));
const BASE_OF = (code: string) => code.split("-")[0];

// Map a raw browser language tag to one we actually ship: exact match first,
// then the base language, then English.
function matchLocale(tag: string | undefined): string | null {
  if (!tag) return null;
  const norm = tag.replace("_", "-");
  if (KNOWN.has(norm)) return norm;
  const base = BASE_OF(norm);
  if (KNOWN.has(base)) return base;
  return null;
}

function detect(): Locale {
  try {
    const saved = localStorage.getItem(LS_KEY);
    if (saved && KNOWN.has(saved)) return saved;
  } catch {
    /* storage unavailable */
  }
  const tags = navigator.languages?.length ? navigator.languages : [navigator.language];
  for (const tag of tags) {
    const hit = matchLocale(tag);
    if (hit) return hit;
  }
  return "en";
}

const [locale, setLocaleSignal] = createSignal<Locale>(detect());

// en/zh are authored in `dict`; everything else comes from the machine
// catalog. Missing keys fall back to English — never throw.
function dictFor(code: Locale): Record<MsgKey, string> {
  if (code === "zh" || code.startsWith("zh-")) {
    // zh-TW/zh-HK have their own machine translations; zh itself is authored.
    if (code === "zh") return ZH_FLAT;
  }
  if (code === "en") return EN_FLAT;
  const mach = catalog[code];
  if (mach) return mach as Record<MsgKey, string>;
  // Unknown or untranslated locale: fall back to the base language, then English.
  const base = BASE_OF(code);
  if (base === "zh") return ZH_FLAT;
  if (base === "en") return EN_FLAT;
  return EN_FLAT;
}

export function t(key: MsgKey): string {
  const d = dictFor(locale());
  return d[key] ?? EN_FLAT[key];
}

export function setLocale(next: Locale) {
  if (!KNOWN.has(next)) return;
  setLocaleSignal(next);
  try {
    localStorage.setItem(LS_KEY, next);
  } catch {
    /* ignore */
  }
}

export const localeSignal = createMemo(() => locale());

// Keep <html lang> in sync so screen readers pick the right locale.
createEffect(
  () => locale(),
  (next) => {
    document.documentElement.lang = next === "zh" ? "zh-CN" : next;
  }
);

// --- Data-level translations -------------------------------------------------
// Journal metadata (CAS categories, warning reasons, notes) is Chinese in the
// source dataset, so these keep their own zh/en pair: zh for Chinese locales,
// English for every other locale. No machine translation of scientific
// terminology here on purpose.

const isZh = () => BASE_OF(locale()) === "zh";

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
  return isZh() ? name : casBigEn[name] ?? name;
}

const warnEn: Record<string, string> = { 论文工厂: "paper mill" };
export function trWarn(reason: string | null | undefined): string {
  if (!reason) return "";
  return isZh() ? reason : warnEn[reason] ?? reason;
}

const noteEn: Record<string, string> = {
  MegaJournal: "Mega-Journal",
  中国SCI期刊支持计划: "China SCI Journal Support Program",
  '中英文期刊"同质等效"评价': 'Chinese/English journals "homogeneous & equivalent" review',
  "2025年《国际期刊预警名单》": "2025 International Journal Warning List",
};
export function trNote(note: string | null | undefined): string {
  if (!note) return "";
  return isZh() ? note : noteEn[note] ?? note;
}

// CAS partition "1 区" -> zh "1 区 7/5603", en "Tier 1 7/5603".
export function trCasPart(p: [number, number | null, number | null] | null): string {
  if (!p) return "—";
  const rank = p[1] != null ? ` ${p[1]}/${p[2]}` : "";
  return isZh() ? `${p[0]} 区${rank}` : `Tier ${p[0]}${rank}`;
}
