import {
  createSignal,
  createMemo,
  createEffect,
  onSettled,
  For,
  Show,
} from "solid-js";
import {
  loadBundle,
  search,
  fmtIF,
  fmtRank,
  fmtCasPart,
  type Journal,
} from "./data";

function JournalCard(props: { j: Journal; open: boolean; onToggle: () => void }) {
  const y25 = () => props.j.if[5];
  const q25 = () => props.j.q[5];
  const casBig = () => props.j.cas?.big;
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
          <span class={"q-badge " + (q25()!.toLowerCase() === "q1" ? "q1" : q25()!.toLowerCase() === "q2" ? "q2" : q25()!.toLowerCase() === "q3" ? "q3" : "q4")}>
            JCR {q25()}
          </span>
        </Show>
        <Show when={casBig()}>
          <span class="cas-badge">中科院 {casBig()}</span>
        </Show>
        <Show when={y25() !== null}>
          <span class="if-badge">
            <span class="lbl">IF</span>
            {fmtIF(y25())}
          </span>
        </Show>
        <span class={"caret" + (props.open ? " open" : "")}>▶</span>
      </div>
      <Show when={props.open}>
        <div class="card-body">
          <div class="detail">
            <Show when={props.j.warn}>
              <div class="warn-banner">⚠ 2025 国际期刊预警名单:{props.j.warn}</div>
              <br />
            </Show>
            <div class="sec">
              <div class="sec-h">历年影响因子(JCR)</div>
              <table class="if-table">
                <tbody>
                  <tr>
                    {["2020","2021","2022","2023","2024","2025"].map((y, idx) => (
                      <th>{y}</th>
                    ))}
                  </tr>
                  <tr>
                    {props.j.if.map((v, idx) => (
                      <td class={idx === 5 ? "hi" : ""}>{fmtIF(v)}</td>
                    ))}
                  </tr>
                  <tr>
                    {props.j.q.map((v, idx) => (
                      <td>{v ?? ""}</td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
            <Show when={props.j.c.length > 0}>
              <div class="sec">
                <div class="sec-h">JCR 学科分区(2025)</div>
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
                <div class="sec-h">中科院分区(2025)</div>
                <div class="cat-list">
                  <span class="cat-chip">
                    大类 {props.j.cas?.big ?? "—"}
                    <span class="rk">{fmtCasPart(props.j.cas?.bp ?? null)}</span>
                  </span>
                  <Show when={props.j.cas?.top}>
                    <span class="cat-chip" style={{ "border-color": "var(--warn)" }}>Top 期刊</span>
                  </Show>
                  <For each={props.j.cas?.s ?? []}>
                    {(s) => (
                      <span class="cat-chip">
                        {s[0]}
                        <span class="rk">{fmtCasPart(s[1])}</span>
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

  onSettled(() => {
    loadBundle()
      .then((b) => setBundle(b.journals))
      .catch((e) => setLoadErr(String(e)));
  });

  const hits = createMemo(() => {
    const b = bundle();
    if (!b) return [];
    return search(b, query(), 60);
  });

  const searching = createMemo(() => query().trim().length > 0);

  const toggle = (rank: number) => setOpen(open() === rank ? null : rank);

  return (
    <div class="wrap">
      <div class="top">
        <span class="logo">SCI-IF<span class="dot">.</span>openquery</span>
        <span class="tag">开放静态查询 · JCR 2020–2025 · 中科院分区 · 预警名单</span>
      </div>

      <div class="hero">
        <h1 class="h1">期刊影响因子 / 分区查询</h1>
        <p class="h-sub">
          输入期刊名或 ISSN,查 JCR 历年 IF、JCR 学科分区、中科院大类/小类分区与 2025 预警名单。
          纯静态页面,数据文件可直接 <code>curl</code>,附 agent 调用说明。
        </p>
        <div class="searchbox">
          <input
            type="text"
            placeholder="期刊名或 ISSN,如 The Lancet / 0140-6736"
            value={query()}
            onInput={(e) => setQuery(e.currentTarget.value)}
            autofocus
          />
        </div>
        <div class="meta-line">
          <Show when={loadErr()}>
            <span style={{ color: "var(--danger)" }}>数据加载失败:{loadErr()}</span>
          </Show>
          <Show when={bundle()}>
            <b>{bundle()!.length.toLocaleString()}</b> 本期刊 · JCR 2025 版 · 中科院 2025 · 预警 2025
          </Show>
          <Show when={!bundle() && !loadErr()}>
            <span class="spin" /> 加载数据…
          </Show>
        </div>
      </div>

      <div class="status">
        <Show when={searching()}>
          <Show when={hits().length > 0}>
            找到 <b>{hits().length}</b> 条(最多显示 60)
          </Show>
          <Show when={hits().length === 0 && bundle()}>
            无匹配结果
          </Show>
        </Show>
      </div>

      <div class="results">
        <Show when={searching() && hits().length === 0 && bundle()}>
          <div class="empty">
            没有匹配的期刊。试试更短的刊名片段或标准 ISSN(不带连字符也行)。
          </div>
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
        <div class="cols">
          <div>
            <h4>数据与更新</h4>
            <p>
              来源:<a class="a-link" href="https://github.com/hitfyd/ShowJCR" target="_blank">hitfyd/ShowJCR</a>(社区再分发,非官方)
            </p>
            <p>JIF 版权归 Clarivate,仅供个人/学术查询。</p>
            <p>每年 6 月 JCR 发布后更新数据文件。</p>
          </div>
          <div>
            <h4>Agent 调用</h4>
            <ul>
              <li><code>curl ./data/journals.json</code> — 全量 JSON</li>
              <li><code>curl ./data/jcr-flat.tsv</code> — 扁平 TSV</li>
              <li><code>curl ./data/meta.json</code> — 字段图例</li>
            </ul>
            <p>本页为纯静态,无后端、无鉴权、可缓存。</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
