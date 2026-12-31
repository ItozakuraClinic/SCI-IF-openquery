// Data layer: fetch + index + search over the static JCR bundle.

export type CasSmall = [string, [number, number | null, number | null] | null];
export type Cas = {
  big: string | null;
  bp: [number, number | null, number | null] | null;
  top: string | null;
  s: CasSmall[];
  note: string | null;
};
export type Cr = [string | null, [number, number] | null];
export type Journal = {
  n: string;
  i: string | null;
  e: string | null;
  w: string | null;
  if: (number | null)[];
  q: (string | null)[];
  c: string[];
  cr: Cr[];
  cas: Cas | null;
  warn: string | null;
};
export type Bundle = { years: number[]; journals: Journal[] };

const norm = (s: string | null | undefined) => (s || "").toUpperCase().replace(/[^A-Z0-9]/g, "");

export async function loadBundle(): Promise<Bundle> {
  const res = await fetch("./data/journals.json");
  if (!res.ok) throw new Error(`journals.json HTTP ${res.status}`);
  return res.json() as Promise<Bundle>;
}

export type Hit = { j: Journal; rank: number };

export function search(journals: Journal[], query: string, limit: number): Hit[] {
  const q = query.trim().toUpperCase();
  if (!q) return [];
  const qIssn = q.replace(/-/g, "");
  const hits: Hit[] = [];
  for (let rank = 0; rank < journals.length; rank++) {
    const j = journals[rank];
    let score = -1;
    if (j.i && qIssn && (j.i.includes(qIssn) || j.i.startsWith(qIssn))) score = 0;
    else if (j.e && qIssn && j.e.includes(qIssn)) score = 1;
    else {
      const name = j.n.toUpperCase();
      if (name.startsWith(q)) score = 2;
      else if (name.includes(q)) score = 3;
    }
    if (score >= 0) hits.push({ j, rank });
    if (hits.length >= limit) break;
  }
  return hits.sort((a, b) => {
    const an = a.j.n.toUpperCase();
    const bn = b.j.n.toUpperCase();
    if (a.rank !== b.rank) {
      // exact name match first, then prefix, then substring (rank order as tiebreak)
      const sa = an === q ? 0 : an.startsWith(q) ? 1 : 2;
      const sb = bn === q ? 0 : bn.startsWith(q) ? 1 : 2;
      if (sa !== sb) return sa - sb;
    }
    return a.j.n.localeCompare(b.j.n) || a.rank - b.rank;
  });
}

export const fmtIF = (v: number | null): string => (v === null ? "—" : String(v));
export const fmtRank = (rk: [number, number] | null): string => (rk ? `${rk[0]}/${rk[1]}` : "—");
export const fmtCasPart = (p: [number, number | null, number | null] | null): string =>
  p ? `${p[0]} 区${p[1] ? ` ${p[1]}/${p[2]}` : ""}` : "—";
