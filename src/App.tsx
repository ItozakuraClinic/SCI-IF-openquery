import {
  createSignal,
  createMemo,
  onSettled,
  For,
  Show,
} from "solid-js";
import {
  loadBundle,
  search,
  fmtIF,
  fmtRank,
  type Journal,
} from "./data";
import {
  t,
  setLocale,
  localeSignal,
  LOCALES,
  trCasBig,
  trWarn,
  trNote,
  trCasPart,
} from "./i18n";
import { cycleTheme, themeMode } from "./theme";

const REPO = "ItozakuraClinic/SCI-IF-openquery";
const REPO_URL = `https://github.com/${REPO}`;

const qClass = (q: string) =>
  q === "Q1" ? "q1" : q === "Q2" ? "q2" : q === "Q3" ? "q3" : "q4";

function JournalCard(props: { j: Journal; open: boolean; onToggle: () => void }) {
  const y25 = () => props.j.if[5];
  const q25 = () => props.j.q[5];
  return (
    <div class={"card" + (props.open ? " sel" : "")}>
      <div class="card-head" onClick={props.onToggle}>
        <div class="jn">
          {props.j.n}
          <Show when={props.j.i}>
            <span class="issn">{props.j.i}</span>
          </Show>
          <Show when={props.j.w}>
            <span class="issn">{props.j.w}</span>
          </Show>
        </div>
        <Show when={q25()}>
          <span class={"q-badge " + qClass(q25()!)}>{t("jcrPrefix")}{q25()}</span>
        </Show>
        <Show when={props.j.cas?.big}>
          <span class="cas-badge">{t("casPrefix")}{trCasBig(props.j.cas!.big)}</span>
        </Show>
        <Show when={y25() !== null}>
          <span class="if-badge">
            <span class="lbl">{t("ifLabel")}</span>
            {fmtIF(y25())}
          </span>
        </Show>
        <span class={"caret" + (props.open ? " open" : "")}>▶</span>
      </div>
      <Show when={props.open}>
        <div class="card-body">
          <div class="detail">
            <Show when={props.j.warn}>
              <div class="warn-banner">
                ⚠ {t("warnPrefix")}{trWarn(props.j.warn)}
              </div>
              <br />
            </Show>
            <div class="sec">
              <div class="sec-h">{t("ifHistory")}</div>
              <table class="if-table">
                <tbody>
                  <tr>
                    {["2020", "2021", "2022", "2023", "2024", "2025"].map((y) => (
                      <th>{y}</th>
                    ))}
                  </tr>
                  <tr>
                    {props.j.if.map((v, idx) => (
                      <td class={idx === 5 ? "hi" : ""}>{fmtIF(v)}</td>
                    ))}
                  </tr>
                  <tr>
                    {props.j.q.map((v) => (
                      <td>{v ?? ""}</td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
            <Show when={props.j.c.length > 0}>
              <div class="sec">
                <div class="sec-h">{t("jcrQuartile")}</div>
                <div class="cat-list">
                  <For each={props.j.c}>
                    {(cat, i) => (
                      <span class="cat-chip">
                        {cat}
                        <span class="rk">
                          {props.j.cr[i()]?.[0] ?? ""} {fmtRank(props.j.cr[i()]?.[1] ?? null)}
                        </span>
                      </span>
                    )}
                  </For>
                </div>
              </div>
            </Show>
            <Show when={props.j.cas}>
              <div class="sec">
                <div class="sec-h">{t("casQuartile")}</div>
                <div class="cat-list">
                  <span class="cat-chip">
                    {t("majorLabel")} {trCasBig(props.j.cas!.big)}
                    <span class="rk">{trCasPart(props.j.cas!.bp)}</span>
                  </span>
                  <Show when={props.j.cas?.top === "是"}>
                    <span class="cat-chip" style={{ "border-color": "var(--warn)" }}>
                      {t("topLabel")}
                    </span>
                  </Show>
                  <Show when={props.j.cas?.note}>
                    <span class="cat-chip">{trNote(props.j.cas!.note)}</span>
                  </Show>
                  <For each={props.j.cas?.s ?? []}>
                    {(s) => (
                      <span class="cat-chip">
                        {s[0]}
                        <span class="rk">{trCasPart(s[1])}</span>
                      </span>
                    )}
                  </For>
                </div>
              </div>
            </Show>
          </div>
        </div>
      </Show>
    </div>
  );
}

function App() {
  const [bundle, setBundle] = createSignal<Journal[] | null>(null);
  const [loadErr, setLoadErr] = createSignal<string | null>(null);
  const [query, setQuery] = createSignal("");
  const [open, setOpen] = createSignal<number | null>(null);
  const [stars, setStars] = createSignal<number | null>(null);

  onSettled(() => {
    loadBundle()
      .then((b) => setBundle(b.journals))
      .catch((e) => setLoadErr(String(e)));
  });

  // Star count is best-effort; hide it if the GitHub API is unavailable.
  onSettled(() => {
    fetch(`https://api.github.com/repos/${REPO}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d && typeof d.stargazers_count === "number") setStars(d.stargazers_count);
      })
      .catch(() => {});
  });

  const hits = createMemo(() => {
    const b = bundle();
    if (!b) return [];
    return search(b, query(), 60);
  });

  const searching = createMemo(() => query().trim().length > 0);
  const toggle = (rank: number) => setOpen(open() === rank ? null : rank);

  const themeWord = () =>
    themeMode() === "light"
      ? t("themeLight")
      : themeMode() === "dark"
        ? t("themeDark")
        : t("themeSystem");
  const themeIcon = () =>
    themeMode() === "light" ? "☀️" : themeMode() === "dark" ? "🌙" : "🖥️";

  return (
    <div class="wrap">
      <div class="top">
        <span class="logo">
          SCI-IF<span class="dot">.</span>openquery
        </span>
        <span class="tag">{t("tagline")}</span>
        <div class="controls">
          <select
            class="ctl-select"
            title={t("langLabel")}
            aria-label={t("langLabel")}
            value={localeSignal()}
            onChange={(e) => setLocale(e.currentTarget.value)}
          >
            <For each={LOCALES}>
              {(l) => <option value={l.code}>{l.name}</option>}
            </For>
          </select>
          <button
            class="ctl-btn"
            onClick={cycleTheme}
            title={t("themeLabel")}
            aria-label={t("themeLabel")}
          >
            <span aria-hidden="true">{themeIcon()}</span>
            {themeWord()}
          </button>
        </div>
      </div>

      <div class="hero">
        <h1 class="h1">{t("title")}</h1>
        <p class="h-sub">{t("subtitle")}</p>
        <div class="searchbox">
          <input
            type="text"
            placeholder={t("placeholder")}
            value={query()}
            onInput={(e) => setQuery(e.currentTarget.value)}
            autofocus
          />
        </div>
        <div class="meta-line">
          <Show when={loadErr()}>
            <span style={{ color: "var(--danger)" }}>
              {t("loadFailed")}
              {loadErr()}
            </span>
          </Show>
          <Show when={bundle()}>
            <b>{bundle()!.length.toLocaleString()}</b> {t("journalCount")}
          </Show>
          <Show when={!bundle() && !loadErr()}>
            <span class="spin" /> {t("loading")}
          </Show>
        </div>
      </div>

      <div class="status">
        <Show when={searching()}>
          <Show when={hits().length > 0}>
            {hits().length} {t("found")}
          </Show>
          <Show when={hits().length === 0 && bundle()}>{t("noMatch")}</Show>
        </Show>
      </div>

      <div class="results">
        <Show when={searching() && hits().length === 0 && bundle()}>
          <div class="empty">{t("empty")}</div>
        </Show>
        <For each={hits()} keyed={(h) => h.rank}>
          {(h) => (
            <JournalCard
              j={h().j}
              open={open() === h().rank}
              onToggle={() => toggle(h().rank)}
            />
          )}
        </For>
      </div>

      <div class="foot">
        <div class="gh-links">
          <a class="gh-logo-btn" href={REPO_URL} target="_blank" rel="noreferrer" title={REPO}>
            <svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
              <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
            </svg>
            <span>GitHub</span>
          </a>
          <a class="star-btn" href={REPO_URL} target="_blank" rel="noreferrer">
            <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
              <path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.75.75 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z" />
            </svg>
            {t("starLabel")}
            <Show when={stars() !== null}>
              <span class="star-count">{stars()}</span>
            </Show>
          </a>
        </div>
        <div class="cols">
          <div>
            <h4>{t("footSourceH")}</h4>
            <p>
              {t("footSource1a")}
              <a
                class="a-link"
                href="https://github.com/hitfyd/ShowJCR"
                target="_blank"
                rel="noreferrer"
              >
                hitfyd/ShowJCR
              </a>
              {t("footSource1b")}
            </p>
            <p>{t("footSource2")}</p>
            <p>{t("footSource3")}</p>
          </div>
          <div>
            <h4>{t("footAgentH")}</h4>
            <ul>
              <li>
                <code>curl ./data/journals.json</code>
              </li>
              <li>
                <code>curl ./data/jcr-flat.tsv</code>
              </li>
              <li>
                <code>curl ./data/meta.json</code>
              </li>
            </ul>
            <p>{t("footAgentNote")}</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
