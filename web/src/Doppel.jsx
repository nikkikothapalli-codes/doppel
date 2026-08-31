import React, { useState, useEffect } from "react";

/**
 * Doppel — cross-catalog matcher.
 *
 * Design runs on riso misregistration: two spot inks, offset, overprinting
 * where they meet. Two impressions of the same thing that don't quite line up
 * is what the product is about, so the visual language argues the same thing
 * the algorithm does.
 *
 * Falls back to bundled data when the API is unreachable.
 */

const API = "http://localhost:8000";

const C = {
  paper: "#F2EFE6",
  ink: "#17171A",
  blue: "#2B4FE0",   // spot 1
  red: "#FF4B3E",    // spot 2
  dim: "#6B6862",
  faint: "#9C9890",
  line: "#DCD7C9",
  card: "#FBF9F3",
};

const SOURCE_INK = { thriftly: C.blue, swapshop: C.red };

const EXAMPLES = [
  "levis denim jacket medium under $60",
  "grey hoodie extra large",
  "black puffer jacket size M excellent",
  "carhartt jacket large new",
];

const FALLBACK_SEARCH = {
  parsed: { brand: "Levi's", size: "M", condition: null, color: null,
            category: "jacket", max_price: 60, min_price: null },
  results: [
    { listing: { id: "t1", title: "Vintage Levis Trucker Jacket Medium Denim", price: 48,
                 source: "thriftly", brand: "Levi's", size: "M", condition: null,
                 color: "denim", category: "jacket" },
      score: 0.94, reasons: ["brand Levi's", "jacket", "size M", "denim"] },
    { listing: { id: "t2", title: "levi's type III sherpa jkt - sz M, good condition", price: 52,
                 source: "swapshop", brand: "Levi's", size: "M", condition: "good",
                 color: null, category: "jacket" },
      score: 0.825, reasons: ["brand Levi's", "jacket", "size M"] },
    { listing: { id: "t21", title: "Levis Trucker Jacket Black Large fair some wear", price: 29,
                 source: "thriftly", brand: "Levi's", size: "L", condition: "fair",
                 color: "black", category: "jacket" },
      score: 0.68, reasons: ["brand Levi's", "jacket"] },
  ],
};

const FALLBACK_DUPES = {
  pairs: [
    { score: 1.0,
      a: { title: "Ralph Lauren Polo Sweater Cable Knit Cream L", price: 55, source: "thriftly",
           brand: "Ralph Lauren", size: "L", color: "cream", category: "sweater", condition: null },
      b: { title: "polo rl cable knit sweater cream large gently used", price: 49, source: "swapshop",
           brand: "Ralph Lauren", size: "L", color: "cream", category: "sweater", condition: "very good" } },
    { score: 0.92,
      a: { title: "Carhartt Detroit Jacket Brown Large NWT", price: 145, source: "thriftly",
           brand: "Carhartt", size: "L", color: "brown", category: "jacket", condition: "new" },
      b: { title: "carhart detroit jkt lg brown new with tags", price: 139, source: "swapshop",
           brand: "Carhartt", size: "L", color: "brown", category: "jacket", condition: "new" } },
    { score: 0.804,
      a: { title: "The North Face Nuptse Puffer Black M like new", price: 180, source: "thriftly",
           brand: "The North Face", size: "M", color: "black", category: "jacket", condition: "excellent" },
      b: { title: "tnf nuptse 700 black medium mint", price: 175, source: "swapshop",
           brand: "The North Face", size: "M", color: "black", category: "jacket", condition: "excellent" } },
  ],
};

const money = (n) => `$${Number(n).toFixed(0)}`;

/* Text printed twice, second impression offset — the core device. Used for
   the logotype and headline only; overused it becomes illegible. */
const Doubled = ({ children, size, offset = 4, weight = 800 }) => (
  <span style={{ position: "relative", display: "inline-block", isolation: "isolate" }}>
    <span aria-hidden="true"
          style={{ position: "absolute", left: offset, top: offset, color: C.red,
                   mixBlendMode: "multiply", fontSize: size, fontWeight: weight,
                   letterSpacing: "-.04em", whiteSpace: "pre" }}>
      {children}
    </span>
    <span style={{ position: "relative", color: C.blue, mixBlendMode: "multiply",
                   fontSize: size, fontWeight: weight, letterSpacing: "-.04em",
                   whiteSpace: "pre" }}>
      {children}
    </span>
  </span>
);

export default function Doppel() {
  const [q, setQ] = useState(EXAMPLES[0]);
  const [view, setView] = useState("results");
  const [data, setData] = useState(null);
  const [dupes, setDupes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [offline, setOffline] = useState(false);

  const runSearch = async (text = q) => {
    setBusy(true); setOffline(false);
    try {
      const r = await fetch(`${API}/search`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ q: text, limit: 20 }),
      });
      if (!r.ok) throw new Error();
      setData(await r.json());
    } catch { setOffline(true); setData(FALLBACK_SEARCH); }
    finally { setBusy(false); }
  };

  const runDupes = async () => {
    try {
      const r = await fetch(`${API}/duplicates`);
      if (!r.ok) throw new Error();
      setDupes(await r.json());
    } catch { setOffline(true); setDupes(FALLBACK_DUPES); }
  };

  useEffect(() => { runSearch(); runDupes(); /* eslint-disable-next-line */ }, []);

  const css = `
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700;800;900&family=DM+Mono:wght@400;500&display=swap');
.dp, .dp * { box-sizing: border-box; }
.dp { font-family: Archivo, system-ui, sans-serif; color: ${C.ink}; background: ${C.paper};
      min-height: 100vh; position: relative; -webkit-font-smoothing: antialiased; }
.dp .mono { font-family: 'DM Mono', ui-monospace, monospace; font-variant-numeric: tabular-nums; }
.dp .lab { font-family: 'DM Mono', monospace; font-size: 10px; letter-spacing: .15em;
           text-transform: uppercase; color: ${C.faint}; }

/* halftone — riso prints tone as dots, not gradients */
.dp .halftone { position: absolute; inset: 0; pointer-events: none; z-index: 0;
  background-image: radial-gradient(${C.ink} 1px, transparent 1.1px);
  background-size: 7px 7px; opacity: .045; }

.dp .rule2 { height: 5px; position: relative; }
.dp .rule2::before, .dp .rule2::after { content: ""; position: absolute; left: 0; right: 0;
  height: 2px; mix-blend-mode: multiply; }
.dp .rule2::before { background: ${C.blue}; top: 0; }
.dp .rule2::after { background: ${C.red}; top: 3px; }

.dp .card { background: ${C.card}; border: 1.5px solid ${C.ink}; border-radius: 0;
            box-shadow: 4px 4px 0 ${C.ink}; }
.dp .card.blue { box-shadow: 4px 4px 0 ${C.blue}; }
.dp .card.red { box-shadow: -4px 4px 0 ${C.red}; }

.dp .chip { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
            font-size: 12px; font-weight: 500; border: 1.5px solid ${C.line};
            background: transparent; color: ${C.dim}; }
.dp .chip.on { border-color: ${C.blue}; color: ${C.blue}; background: rgba(43,79,224,.07); }
.dp .chip.hot { border-color: ${C.red}; color: ${C.red}; background: rgba(255,75,62,.07); }

.dp input.search { width: 100%; border: 1.5px solid ${C.ink}; background: ${C.card};
  padding: 17px 19px; font-size: 17px; font-family: Archivo, sans-serif; color: ${C.ink};
  font-weight: 500; }
.dp input.search:focus { outline: none; box-shadow: 4px 4px 0 ${C.blue}; }

.dp .btn { font-family: Archivo, sans-serif; font-size: 14px; font-weight: 700; letter-spacing: -.01em;
  padding: 12px 22px; cursor: pointer; border: 1.5px solid ${C.ink}; background: ${C.ink};
  color: ${C.paper}; transition: transform .1s, box-shadow .1s; }
.dp .btn:hover { transform: translate(-2px,-2px); box-shadow: 3px 3px 0 ${C.red}; }
.dp .btn:active { transform: none; box-shadow: none; }
.dp .btn.ghost { background: transparent; color: ${C.dim}; border-color: ${C.line}; font-weight: 500; }
.dp .btn.ghost:hover { color: ${C.ink}; border-color: ${C.ink}; box-shadow: 3px 3px 0 ${C.blue}; }
.dp .btn.tiny { font-size: 12px; padding: 6px 11px; }

.dp .tab { font-family: Archivo, sans-serif; font-size: 13px; font-weight: 700; padding: 9px 16px;
  cursor: pointer; border: 1.5px solid ${C.ink}; background: transparent; color: ${C.ink};
  margin-right: -1.5px; }
.dp .tab.on { background: ${C.ink}; color: ${C.paper}; }

.dp .row { display: flex; align-items: flex-start; gap: 16px; padding: 17px 18px;
           border-bottom: 1.5px solid ${C.line}; }
.dp .row:last-child { border-bottom: none; }
.dp .row:hover { background: rgba(43,79,224,.035); }

/* score shown as two impressions — blue is the score, red trails behind it */
.dp .reg { position: relative; width: 54px; height: 9px; }
.dp .reg > i { position: absolute; height: 4px; mix-blend-mode: multiply; }
.dp .reg > i.b { background: ${C.blue}; top: 0; left: 0; }
.dp .reg > i.r { background: ${C.red}; top: 4px; left: 3px; }

.dp .pair { display: grid; grid-template-columns: 1fr 76px 1fr; align-items: stretch; }
.dp .seam { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; }
.dp .seam-line { flex: 1; width: 1.5px; background: ${C.line}; }
@media (max-width: 880px) {
  .dp .pair { grid-template-columns: 1fr; }
  .dp .seam { flex-direction: row; padding: 12px 0; }
  .dp .seam-line { flex: 1; height: 1.5px; width: auto; }
}
.dp :focus-visible { outline: 2px solid ${C.red}; outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) { .dp * { transition: none !important; } }
`;

  const Attr = ({ label, value }) => (
    <span className={`chip${value ? " on" : ""}`}>
      <span className="lab" style={{ color: "inherit", opacity: .6 }}>{label}</span>
      {value || "any"}
    </span>
  );

  const Source = ({ source }) => (
    <span className="mono" style={{ fontSize: 10, letterSpacing: ".1em", textTransform: "uppercase",
                                    color: SOURCE_INK[source] || C.dim, fontWeight: 500 }}>
      ◆ {source}
    </span>
  );

  const Half = ({ l, align = "left", ink }) => (
    <div style={{ padding: "18px 20px", textAlign: align }}>
      <div style={{ display: "flex", gap: 10, marginBottom: 10, alignItems: "baseline",
                    justifyContent: align === "right" ? "flex-end" : "flex-start" }}>
        <Source source={l.source} />
        <span className="mono" style={{ fontSize: 15, fontWeight: 500 }}>{money(l.price)}</span>
      </div>
      <div style={{ fontSize: 14.5, lineHeight: 1.45, marginBottom: 11, fontWeight: 500 }}>
        {l.title}
      </div>
      <div style={{ display: "flex", gap: 5, flexWrap: "wrap",
                    justifyContent: align === "right" ? "flex-end" : "flex-start" }}>
        {[l.brand, l.size, l.color, l.condition].filter(Boolean).map((v, i) => (
          <span key={i} className="chip" style={{ fontSize: 11, padding: "2px 8px",
                                                  borderColor: `${ink}55`, color: ink }}>
            {v}
          </span>
        ))}
      </div>
    </div>
  );

  return (
    <div className="dp">
      <style>{css}</style>
      <div className="halftone" />

      <div style={{ maxWidth: 940, margin: "0 auto", padding: "0 26px 90px",
                    position: "relative", zIndex: 1 }}>

        {/* masthead */}
        <header style={{ paddingTop: 44 }}>
          <div style={{ display: "flex", alignItems: "baseline", gap: 14, marginBottom: 34 }}>
            <Doubled size={27} offset={3}>Doppel</Doubled>
            <span className="lab" style={{ marginLeft: "auto" }}>Cross-catalog matching</span>
          </div>
          <div className="rule2" />

          <h1 style={{ margin: "34px 0 0", lineHeight: .96 }}>
            <span style={{ display: "block", fontSize: 62, fontWeight: 800, letterSpacing: "-.04em" }}>
              The same jacket,
            </span>
            <Doubled size={62} offset={5}>written four ways.</Doubled>
          </h1>

          <p style={{ fontSize: 17, color: C.dim, marginTop: 22, maxWidth: 520, lineHeight: 1.6 }}>
            Thousands of unrelated sellers describe one garment thousands of ways.
            Search all of them in plain English — and find the listings that are
            secretly the same item.
          </p>
        </header>

        {/* search */}
        <section style={{ marginTop: 34 }}>
          <div style={{ display: "flex", gap: 10 }}>
            <input className="search" value={q} onChange={(e) => setQ(e.target.value)}
                   onKeyDown={(e) => e.key === "Enter" && runSearch()}
                   placeholder="grey hoodie extra large under $50" />
            <button className="btn" onClick={() => runSearch()} disabled={busy}
                    style={{ padding: "0 28px", whiteSpace: "nowrap" }}>
              {busy ? "···" : "Search"}
            </button>
          </div>

          <div style={{ display: "flex", gap: 7, marginTop: 12, flexWrap: "wrap" }}>
            {EXAMPLES.map((ex) => (
              <button key={ex} className="btn ghost tiny"
                      onClick={() => { setQ(ex); runSearch(ex); setView("results"); }}>
                {ex}
              </button>
            ))}
          </div>

          {offline && (
            <div className="lab" style={{ marginTop: 13, color: C.red }}>
              ◆ API offline · bundled sample
            </div>
          )}
        </section>

        {/* parsed query */}
        {data?.parsed && view === "results" && (
          <section className="card blue" style={{ marginTop: 26, padding: "17px 19px" }}>
            <div className="lab" style={{ marginBottom: 12 }}>What it understood</div>
            <div style={{ display: "flex", gap: 7, flexWrap: "wrap" }}>
              <Attr label="brand" value={data.parsed.brand} />
              <Attr label="type" value={data.parsed.category} />
              <Attr label="size" value={data.parsed.size} />
              <Attr label="colour" value={data.parsed.color} />
              <Attr label="cond" value={data.parsed.condition} />
              {data.parsed.max_price && (
                <span className="chip hot">
                  <span className="lab" style={{ color: "inherit", opacity: .6 }}>max</span>
                  {money(data.parsed.max_price)}
                </span>
              )}
            </div>
            <p style={{ fontSize: 13, color: C.faint, margin: "13px 0 0", lineHeight: 1.55 }}>
              <span style={{ color: C.red }}>Red</span> filters hard —
              a buyer with a budget can't buy the $200 one.
              <span style={{ color: C.blue }}> Blue</span> scores soft —
              someone who said "brown" might still want the tan.
            </p>
          </section>
        )}

        {/* tabs */}
        <div style={{ display: "flex", margin: "30px 0 14px" }}>
          {[["results", `Results ${data ? data.results.length : ""}`],
            ["dupes", `Doppels ${dupes ? dupes.pairs.length : ""}`]].map(([k, label]) => (
            <button key={k} className={`tab${view === k ? " on" : ""}`} onClick={() => setView(k)}>
              {label}
            </button>
          ))}
        </div>

        {/* results */}
        {view === "results" && data && (
          <section className="card">
            {data.results.map(({ listing: l, score, reasons }) => (
              <div key={l.id} className="row">
                <div style={{ paddingTop: 3, minWidth: 54 }}>
                  <div className="mono" style={{ fontSize: 12, marginBottom: 6, fontWeight: 500 }}>
                    {score.toFixed(2)}
                  </div>
                  <div className="reg">
                    <i className="b" style={{ width: `${score * 100}%` }} />
                    <i className="r" style={{ width: `${Math.max(0, score * 100 - 8)}%` }} />
                  </div>
                </div>

                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 15.5, lineHeight: 1.4, marginBottom: 10, fontWeight: 500 }}>
                    {l.title}
                  </div>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                    <Source source={l.source} />
                    {reasons.map((r, i) => (
                      <span key={i} className="chip on" style={{ fontSize: 11, padding: "2px 8px" }}>
                        {r}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mono" style={{ fontSize: 17, fontWeight: 500, paddingTop: 1 }}>
                  {money(l.price)}
                </div>
              </div>
            ))}
            {data.results.length === 0 && (
              <div style={{ padding: "36px 18px", textAlign: "center", color: C.dim }}>
                Nothing matched those constraints.
              </div>
            )}
          </section>
        )}

        {/* doppels */}
        {view === "dupes" && dupes && (
          <>
            <p style={{ fontSize: 14.5, color: C.dim, lineHeight: 1.6, margin: "0 0 16px",
                        maxWidth: 620 }}>
              One garment, two sites, two sellers sharing almost no vocabulary.
              Only cross-site pairs count — two similar listings on one site are
              two things for sale.
            </p>
            {dupes.pairs.map((p, i) => (
              <div key={i} className="card" style={{ marginBottom: 16 }}>
                <div className="pair">
                  <Half l={p.a} ink={C.blue} />
                  <div className="seam">
                    <span className="seam-line" />
                    <span className="mono" style={{ fontSize: 11, fontWeight: 500, padding: "5px 8px",
                                                    border: `1.5px solid ${C.ink}`, background: C.paper,
                                                    whiteSpace: "nowrap" }}>
                      {p.score.toFixed(2)}
                    </span>
                    <span className="seam-line" />
                  </div>
                  <Half l={p.b} align="right" ink={C.red} />
                </div>
                <div style={{ borderTop: `1.5px solid ${C.line}`, padding: "11px 20px",
                              display: "flex", alignItems: "center", gap: 11 }}>
                  <span className="lab">Price gap</span>
                  <span className="mono" style={{ fontSize: 14, fontWeight: 500 }}>
                    {money(Math.abs(p.a.price - p.b.price))}
                  </span>
                  <span style={{ fontSize: 13.5, color: C.dim, marginLeft: "auto" }}>
                    cheaper on{" "}
                    <strong style={{ fontWeight: 700,
                                     color: SOURCE_INK[p.a.price <= p.b.price ? p.a.source : p.b.source] }}>
                      {p.a.price <= p.b.price ? p.a.source : p.b.source}
                    </strong>
                  </span>
                </div>
              </div>
            ))}
          </>
        )}

        {/* notes */}
        <div className="rule2" style={{ marginTop: 46, marginBottom: 26 }} />
        <section style={{ display: "grid",
                          gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))", gap: 16 }}>
          {[["01", "Extract first, match second",
             "Throwing whole titles at a similarity metric fails both ways. \"Levi's jacket M\" and \"Levi's jeans M\" share most of their characters and are different products. \"tnf nuptse 700 black medium\" and \"The North Face Nuptse Puffer Black M\" share almost none and are the same one."],
            ["02", "Missing means neutral, not no",
             "Around 40% of listings omit an attribute. Scoring silence as disagreement buries every sparse listing beneath fully-filled ones, so absent values score half and carry less weight."],
            ["03", "Longest match wins",
             "The size parser matched the trailing \"large\" inside \"extra large\" and returned L for XL garments — a silent one-size error on every such listing. The brand table had the same bug with \"north face\" inside \"the north face\"."]]
            .map(([n, h, b]) => (
            <div key={n}>
              <div className="mono" style={{ fontSize: 11, color: C.red, marginBottom: 9,
                                             fontWeight: 500 }}>{n}</div>
              <div style={{ fontSize: 16, fontWeight: 700, marginBottom: 9, letterSpacing: "-.02em" }}>
                {h}
              </div>
              <p style={{ fontSize: 13.5, color: C.dim, lineHeight: 1.65, margin: 0 }}>{b}</p>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
