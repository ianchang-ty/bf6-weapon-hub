"""Self-contained, offline HTML hall for one analysed snapshot.

Pure HTML + CSS3 + vanilla JS, no external resources (works offline and under a
strict CSP).  Game-agnostic: it only reads the result JSON produced by lab.run.
"""
from __future__ import annotations

import json
from typing import Dict

CLS_ORDER = ["ar", "carbine", "smg", "lmg", "dmr", "sniper", "shotgun", "sidearm"]


def _slim(res: Dict) -> Dict:
    ws = []
    for w in res["weapons"]:
        sw = w["swaps"]
        free = [s for s in sw if s["kind"] == "free"][:5]
        buy = sorted([s for s in sw if s["kind"] == "buy" and s["yield"]], key=lambda s: -s["yield"])[:6]
        bad = sorted([s for s in sw if s["kind"] == "bad" and s["d_cost"] > 0], key=lambda s: -s["d_ms"])[:4]
        pick = lambda s: [s["slot_name"], s["name"], s["d_cost"], s["d_ms"], s["yield"]]
        ws.append({
            "k": w["key"], "n": w["name"], "c": w["cls"], "cn": w["cls_name"],
            "pf": w["profile"], "wt": w["weights"],
            "s0": w["stock"]["score"], "s1": w["best"]["score"], "g": w["best"]["gain_pct"],
            "c0": w["stock"]["curve"], "c1": w["best"]["curve"],
            "cost": w["best"]["cost"], "bud": w["budget"] - w["reserved"],
            "fx": [[f["name"], f["cost"]] for f in w["fixed"]],
            "it": [[i["slot_name"], i["name"], i["cost"], 1 if i["stock"] else 0, 1 if i["stable"] else 0, i["slot"]]
                   for i in w["best"]["items"]],
            "ct": {c["slot"]: [c["ms"], c["per_pt"]] for c in w["contribution"]},
            "path": [[p["slot_name"], p["name"], p["d_cost"], p["gain_ms"], p["yield"], p["total_cost"]] for p in w["path"]],
            "mg": [[m["name"], m["mag"], m["ads"], m["reload"], m["band_ms"], m["chosen"], m["stock"], m["heavy"], m["fits"]]
                   for m in w.get("mags", [])],
            "free": [pick(s) for s in free], "buy": [pick(s) for s in buy], "bad": [pick(s) for s in bad],
            "q": w.get("qualitative", []),
            "st": w["best"]["stats"],
            "ro": [[r["name"], r["score"], r["stock_score"], r["gain_pct"], r["cost"],
                    [[i["slot_name"], i["name"], i["cost"], 1 if i["stock"] else 0] for i in r["items"]], r["bands"]]
                   for r in w.get("roles", [])],
        })
    m = res["meta"]
    return {"meta": {"date": m["date"], "build": m["build"], "source": m["source"], "d": m["distances"],
                     "prior": m["prior"], "bands": m["bands"], "skill": m["combat"]["skill"],
                     "radius": m["combat"]["target_radius_m"]},
            "ref": res["class_ref"], "w": ws}


CSS = r"""
:root{
  --bg:#f5f6f8;--panel:#ffffff;--panel-2:#f0f2f5;--line:#e2e5ea;--text:#1d2330;--muted:#5d6676;
  --accent:#2563eb;--accent-soft:#e3ecff;--good:#15803d;--good-soft:#dcf5e5;--warn:#b45309;--warn-soft:#fdf0d9;
  --bad:#b91c1c;--bad-soft:#fde4e4;--chart-stock:#9aa3b2;--chart-ref:#c08a2d;--shadow:0 1px 2px rgba(16,24,40,.06),0 4px 16px rgba(16,24,40,.06);
  --radius:14px;--font:"PingFang SC","Microsoft YaHei","Noto Sans SC","Segoe UI",system-ui,sans-serif;
}
:root[data-theme="dark"]{
  --bg:#0f1218;--panel:#171b23;--panel-2:#1e2430;--line:#2a313f;--text:#e7eaf0;--muted:#9aa3b2;
  --accent:#6ea0ff;--accent-soft:#1d2b4a;--good:#4ade80;--good-soft:#14301f;--warn:#fbbf24;--warn-soft:#3a2c0d;
  --bad:#f87171;--bad-soft:#3b1717;--chart-stock:#6b7486;--chart-ref:#d6a54a;--shadow:0 1px 2px rgba(0,0,0,.4),0 6px 20px rgba(0,0,0,.35);
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#0f1218;--panel:#171b23;--panel-2:#1e2430;--line:#2a313f;--text:#e7eaf0;--muted:#9aa3b2;
    --accent:#6ea0ff;--accent-soft:#1d2b4a;--good:#4ade80;--good-soft:#14301f;--warn:#fbbf24;--warn-soft:#3a2c0d;
    --bad:#f87171;--bad-soft:#3b1717;--chart-stock:#6b7486;--chart-ref:#d6a54a;--shadow:0 1px 2px rgba(0,0,0,.4),0 6px 20px rgba(0,0,0,.35);
  }
}
*{box-sizing:border-box}
html{font-size:15px}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--font);line-height:1.6;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
.num{font-variant-numeric:tabular-nums;font-feature-settings:"tnum"}
header.top{padding:20px clamp(14px,3vw,32px) 8px;display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;justify-content:space-between}
header.top h1{margin:0;font-size:clamp(1.25rem,2.2vw,1.6rem);letter-spacing:.01em}
header.top .sub{color:var(--muted);font-size:.9rem;margin-top:2px}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{display:inline-flex;align-items:center;gap:4px;padding:2px 10px;border-radius:999px;background:var(--panel-2);
  color:var(--muted);font-size:.8rem;border:1px solid var(--line);white-space:nowrap}
.chip.accent{background:var(--accent-soft);color:var(--accent);border-color:transparent;font-weight:600}
.btn{appearance:none;border:1px solid var(--line);background:var(--panel);color:var(--text);border-radius:10px;
  padding:6px 12px;font:inherit;font-size:.88rem;cursor:pointer;transition:background .15s,border-color .15s,color .15s,transform .1s}
.btn:hover{border-color:var(--accent)}
.btn:active{transform:translateY(1px)}
.btn:focus-visible,.seg button:focus-visible,input:focus-visible,select:focus-visible,.item:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.toolbar{position:sticky;top:0;z-index:5;backdrop-filter:saturate(1.4) blur(10px);-webkit-backdrop-filter:saturate(1.4) blur(10px);
  background:color-mix(in srgb,var(--bg) 82%,transparent);border-bottom:1px solid var(--line);
  padding:10px clamp(14px,3vw,32px);display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.seg{display:inline-flex;flex-wrap:wrap;background:var(--panel-2);border:1px solid var(--line);border-radius:12px;padding:3px;gap:2px}
.seg button{border:0;background:transparent;color:var(--muted);font:inherit;font-size:.85rem;padding:5px 11px;border-radius:9px;cursor:pointer;transition:all .15s}
.seg button[aria-pressed="true"]{background:var(--panel);color:var(--text);font-weight:600;box-shadow:var(--shadow)}
.toolbar input,.toolbar select{font:inherit;font-size:.88rem;color:var(--text);background:var(--panel);border:1px solid var(--line);
  border-radius:10px;padding:6px 10px;min-width:0}
.toolbar input{flex:1 1 180px;max-width:260px}
.toolbar .grow{flex:1}
main{display:grid;grid-template-columns:minmax(260px,340px) minmax(0,1fr);gap:18px;padding:16px clamp(14px,3vw,32px) 40px;align-items:start}
@media (max-width:860px){
  main{grid-template-columns:minmax(0,1fr)}
  .list{position:static!important;max-height:46vh!important;border:1px solid var(--line);border-radius:var(--radius);padding:8px;background:var(--panel-2)}
  .toolbar{position:static}
  .toolbar input{max-width:none}
  .card{padding:14px}
}
.grp{position:sticky;top:0;z-index:1;margin:8px 0 2px;padding:4px 4px;font-size:.78rem;font-weight:700;color:var(--muted);
  letter-spacing:.06em;background:var(--bg);display:flex;justify-content:space-between}
@media (max-width:860px){.grp{background:var(--panel-2)}}
.list{position:sticky;top:64px;max-height:calc(100vh - 84px);overflow:auto;padding-right:4px;display:flex;flex-direction:column;gap:6px;
  scrollbar-width:thin}
.item{display:grid;grid-template-columns:1fr auto;gap:2px 8px;padding:10px 12px;border-radius:12px;background:var(--panel);
  border:1px solid var(--line);cursor:pointer;transition:border-color .15s,box-shadow .15s,transform .15s}
.item:hover{border-color:var(--accent);transform:translateX(2px)}
.item[aria-current="true"]{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.item .name{font-weight:700}
.item .meta{grid-column:1/-1;display:flex;gap:8px;align-items:center;color:var(--muted);font-size:.8rem}
.item .score{font-weight:700;text-align:right}
.bar{grid-column:1/-1;height:5px;border-radius:99px;background:var(--panel-2);overflow:hidden}
.bar>i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--accent),color-mix(in srgb,var(--accent) 55%,var(--good)))}
.empty{color:var(--muted);padding:20px;text-align:center}
.detail{display:flex;flex-direction:column;gap:16px;min-width:0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:16px 18px;min-width:0;
  animation:rise .25s ease}
@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
.card h2{margin:0 0 4px;font-size:1.35rem}
.card h3{margin:0 0 10px;font-size:1rem;display:flex;align-items:center;gap:8px}
.card h3 small{color:var(--muted);font-weight:400;font-size:.8rem}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-top:12px}
.kpi{background:var(--panel-2);border-radius:12px;padding:10px 12px}
.kpi b{display:block;font-size:1.25rem}
.kpi span{color:var(--muted);font-size:.8rem}
.kpi.good b{color:var(--good)}
.chart{width:100%;height:auto;display:block}
.chart .grid line{stroke:var(--line);stroke-width:1}
.chart text{fill:var(--muted);font-size:11px;font-family:var(--font)}
.chart .w{fill:var(--accent);opacity:.12}
.chart .stock{stroke:var(--chart-stock);stroke-width:2;fill:none;stroke-dasharray:6 5}
.chart .ref{stroke:var(--chart-ref);stroke-width:1.6;fill:none;stroke-dasharray:2 4}
.chart .best{stroke:var(--accent);stroke-width:2.6;fill:none}
.chart .dot{fill:var(--accent)}
.legend{display:flex;flex-wrap:wrap;gap:14px;color:var(--muted);font-size:.8rem;margin-top:6px}
.legend i{display:inline-block;width:18px;height:0;border-top:3px solid;vertical-align:middle;margin-right:5px}
.tbl{width:100%;border-collapse:separate;border-spacing:0;font-size:.9rem}
.tbl th{position:sticky;top:0;text-align:left;font-weight:600;color:var(--muted);font-size:.78rem;padding:8px 10px;border-bottom:1px solid var(--line);background:var(--panel)}
.tbl td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
.tbl tr:last-child td{border-bottom:0}
.tbl tbody tr{transition:background .12s}
.tbl tbody tr:hover{background:var(--panel-2)}
.tbl td.r,.tbl th.r{text-align:right}
.tbl tr.on td{background:var(--accent-soft)}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -4px;padding:0 4px}
.tag{display:inline-block;padding:1px 8px;border-radius:999px;font-size:.75rem;font-weight:600;white-space:nowrap}
.tag.good{background:var(--good-soft);color:var(--good)}
.tag.warn{background:var(--warn-soft);color:var(--warn)}
.tag.bad{background:var(--bad-soft);color:var(--bad)}
.tag.muted{background:var(--panel-2);color:var(--muted)}
.tag.accent{background:var(--accent-soft);color:var(--accent)}
.best-cell{font-weight:700;color:var(--good)}
.steps{list-style:none;margin:0;padding:0;counter-reset:s;display:flex;flex-direction:column;gap:8px}
.steps li{counter-increment:s;display:grid;grid-template-columns:30px 1fr auto;gap:10px;align-items:center;padding:8px 10px;border-radius:12px;background:var(--panel-2)}
.steps li::before{content:counter(s);display:grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--accent);color:#fff;font-weight:700;font-size:.8rem}
.steps .what b{font-weight:700}
.steps .what small{display:block;color:var(--muted);font-size:.78rem}
.steps .gain{text-align:right;font-weight:700;color:var(--good);white-space:nowrap}
.steps .gain small{display:block;color:var(--muted);font-weight:400;font-size:.75rem}
.prog{height:6px;border-radius:99px;background:var(--line);overflow:hidden;grid-column:2/-1}
.prog>i{display:block;height:100%;background:var(--accent);border-radius:99px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
.mini{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;font-size:.88rem}
.mini li{display:flex;justify-content:space-between;gap:10px;padding:6px 10px;border-radius:10px;background:var(--panel-2)}
.mini li span:last-child{white-space:nowrap;font-weight:600}
.note{color:var(--muted);font-size:.85rem}
details.help{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:12px 16px}
details.help summary{cursor:pointer;font-weight:600}
details.help li{margin:4px 0}
footer{color:var(--muted);font-size:.8rem;text-align:center;padding:0 16px 28px}
/* ---------- navigation ---------- */
.tabs{display:inline-flex;background:var(--panel-2);border:1px solid var(--line);border-radius:12px;padding:3px;gap:2px}
.tabs a{color:var(--muted);text-decoration:none;font-size:.88rem;padding:6px 14px;border-radius:9px;transition:all .15s}
.tabs a[aria-current="page"]{background:var(--panel);color:var(--text);font-weight:700;box-shadow:var(--shadow)}
.top-actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
[hidden]{display:none!important}
/* ---------- guide page ---------- */
.intro{max-width:1180px;margin:0 auto;padding:8px clamp(14px,3vw,32px) 40px;display:flex;flex-direction:column;gap:18px}
.hero{display:grid;grid-template-columns:1.25fr 1fr;gap:24px;align-items:center;padding:28px;border-radius:22px;
  background:radial-gradient(1200px 400px at -10% -40%,var(--accent-soft),transparent 60%),
             radial-gradient(800px 300px at 120% 140%,var(--good-soft),transparent 60%),var(--panel);
  border:1px solid var(--line);box-shadow:var(--shadow);animation:rise .35s ease}
@media (max-width:860px){.hero{grid-template-columns:1fr;padding:20px}}
.eyebrow{margin:0;color:var(--accent);font-weight:700;font-size:.8rem;letter-spacing:.08em}
.hero h1{margin:6px 0 10px;font-size:clamp(1.6rem,3.4vw,2.4rem);line-height:1.2;letter-spacing:.01em}
.lead{margin:0;color:var(--muted);font-size:1.02rem;max-width:56ch}
.lead b{color:var(--text)}
.hero-actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:18px}
.btn{text-decoration:none;display:inline-flex;align-items:center;gap:6px}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:700;padding:9px 18px;box-shadow:0 6px 18px color-mix(in srgb,var(--accent) 35%,transparent)}
.btn.primary:hover{filter:brightness(1.08)}
.skip{color:var(--muted);font-size:.85rem;display:inline-flex;gap:6px;align-items:center;cursor:pointer}
.flow{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px;counter-reset:f}
.flow li{counter-increment:f;position:relative;padding:12px 14px 12px 52px;border-radius:14px;background:var(--panel);border:1px solid var(--line)}
.flow li::before{content:counter(f);position:absolute;left:14px;top:50%;transform:translateY(-50%);width:28px;height:28px;border-radius:50%;
  display:grid;place-items:center;background:var(--accent);color:#fff;font-weight:800}
.flow li b{display:block}
.flow li span{color:var(--muted);font-size:.86rem}
.sec{margin:14px 0 0;font-size:1.3rem;display:flex;align-items:center;gap:10px}
.sec::after{content:"";flex:1;height:1px;background:var(--line)}
.intro .card h3{font-size:1.05rem}
.intro .card p{margin:.2em 0 .8em}
.alloc{display:flex;flex-direction:column;gap:8px;margin:8px 0}
.alloc-row{display:grid;grid-template-columns:120px 1fr 190px;gap:12px;align-items:center}
@media (max-width:700px){.alloc-row{grid-template-columns:1fr}.alloc-top{text-align:left!important}}
.alloc-name{font-weight:700}
.alloc-name small,.alloc-top small{display:block;color:var(--muted);font-weight:400;font-size:.75rem}
.alloc-bar{display:flex;height:16px;border-radius:99px;overflow:hidden;background:var(--panel-2)}
.alloc-bar i{display:block;height:100%;transition:filter .15s}
.alloc-bar i:hover{filter:brightness(1.15)}
.alloc-top{font-size:.82rem;text-align:right;color:var(--muted)}
.alloc-legend{display:flex;flex-wrap:wrap;gap:12px;font-size:.78rem;color:var(--muted);margin-bottom:6px}
.alloc-legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.rules{margin:.4em 0 0;padding-left:1.2em}
.rules li{margin:.35em 0}
.grid2{display:grid;grid-template-columns:1.1fr 1fr;gap:18px}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
@media (max-width:860px){.grid2{grid-template-columns:1fr}}
.stack{display:flex;flex-direction:column;gap:10px}
.callout{padding:12px 14px;border-radius:12px;background:var(--panel-2);border-left:4px solid var(--accent);font-size:.92rem}
.callout.good{border-left-color:var(--good);background:var(--good-soft)}
.callout.bad{border-left-color:var(--bad);background:var(--bad-soft)}
.mini-card{padding:14px;border-radius:14px;background:var(--panel-2);border:1px solid var(--line)}
.mini-card b{display:block;margin-bottom:4px}
.mini-card p{margin:0;color:var(--muted);font-size:.9rem}
.mini-card.good{border-top:3px solid var(--good)}
.mini-card.warn{border-top:3px solid var(--warn)}
.mini-card.bad{border-top:3px solid var(--bad)}
.howto{margin:0;padding-left:1.3em}
.howto li{margin:.45em 0}
.terrain td small{display:block;margin-top:2px}
.terrain td.muted{color:var(--muted)}
.lnk{color:var(--accent);text-decoration:none}
.lnk:hover{text-decoration:underline}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:6px}
.fact{padding:10px 12px;border-radius:12px;background:var(--panel-2);display:flex;flex-direction:column}
.fact span{color:var(--muted);font-size:.78rem}
.fact b{font-size:1.15rem}
.fact em{font-style:normal;font-size:.8rem;font-weight:700;color:var(--muted)}
.fact.warn em{color:var(--warn)}.fact.bad em{color:var(--bad)}.fact.good em{color:var(--good)}
code{font-family:ui-monospace,Consolas,monospace;font-size:.85em;background:var(--panel-2);padding:1px 6px;border-radius:6px}
.roles{display:flex;flex-wrap:wrap;gap:6px;margin:-2px 0 10px}
details.fold{margin-top:8px;border:1px solid var(--line);border-radius:12px;padding:8px 12px;background:var(--panel-2)}
details.fold summary{cursor:pointer;font-weight:600;font-size:.88rem;color:var(--accent)}
details.fold[open] summary{margin-bottom:8px}
"""

JS = r"""
const D = __DATA__;
const M = D.meta;
const CLS_ORDER = __CLS__;
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (v, n = 0) => v == null ? '—' : Number(v).toFixed(n);
const st = { cls: 'all', band: 'weighted', q: '', sort: 'score', key: null, role: -1 };

function bandMs(curve, band) {
  let s = 0, q = 0;
  M.d.forEach((d, i) => { if (d >= band[1] && d < band[2]) { s += curve[i] * M.prior[i]; q += M.prior[i]; } });
  return q ? s / q : Infinity;
}
function metric(w) {
  if (st.band === 'weighted') return w.s1;
  const b = M.bands.find(b => b[0] === st.band);
  return bandMs(w.c1, b);
}
function filtered() {
  const q = st.q.trim().toLowerCase();
  let L = D.w.filter(w => (st.cls === 'all' || w.c === st.cls) && (!q || (w.n + ' ' + w.k + ' ' + w.cn).toLowerCase().includes(q)));
  const key = { score: metric, gain: w => -w.g, name: w => w.n }[st.sort];
  const ci = c => (CLS_ORDER.indexOf(c) + 99) % 99;
  const grouped = st.cls === 'all' && st.sort !== 'name';
  L.sort((a, b) => {
    if (grouped && a.c !== b.c) return ci(a.c) - ci(b.c);
    const x = key(a), y = key(b); return typeof x === 'string' ? x.localeCompare(y) : x - y;
  });
  return L;
}

function renderControls() {
  const classes = [...new Set(D.w.map(w => w.c))].sort((a, b) => (CLS_ORDER.indexOf(a) + 99) % 99 - (CLS_ORDER.indexOf(b) + 99) % 99);
  const name = c => (D.w.find(w => w.c === c) || {}).cn || c;
  $('#cls').innerHTML = [['all', '全部']].concat(classes.map(c => [c, name(c)])).map(([c, t]) =>
    `<button type="button" data-c="${c}" aria-pressed="${st.cls === c}">${esc(t)}</button>`).join('');
  $('#cls').querySelectorAll('button').forEach(b => b.onclick = () => { st.cls = b.dataset.c; render(); });
  $('#band').innerHTML = [['weighted', '按优势距离加权']].concat(M.bands.slice(0, 4).map(b => [b[0], `${b[0]} ${b[1]}–${b[2] >= 1000 ? '∞' : b[2]}m`]))
    .map(([v, t]) => `<option value="${v}" ${st.band === v ? 'selected' : ''}>${esc(t)}</option>`).join('');
}

function itemHtml(w, lo, hi) {
  const v = metric(w);
  const pct = Number.isFinite(v) && hi > lo ? 100 - 85 * (v - lo) / (hi - lo) : 100;
  return `<div class="item" role="button" tabindex="0" data-k="${w.k}" aria-current="${w.k === st.key}">
    <span class="name">${esc(w.n)}</span><span class="score num">${fmt(v)}<small class="note"> ms</small></span>
    <div class="meta"><span>${esc(w.cn)}</span><span class="tag accent">${esc(w.pf.best_band)}</span><span class="num">提升 ${fmt(w.g, 1)}%</span></div>
    <div class="bar"><i style="width:${pct.toFixed(1)}%"></i></div></div>`;
}
function range(L) {
  const vals = L.map(metric).filter(Number.isFinite);
  return [Math.min(...vals), Math.max(...vals)];
}
function renderList(L) {
  const el = $('#list');
  if (!L.length) { el.innerHTML = '<div class="empty">没有匹配的武器</div>'; return; }
  if (st.cls === 'all' && st.sort !== 'name') {
    // different classes are not comparable on one scale: group them, bars are relative within a class
    const groups = {};
    L.forEach(w => (groups[w.c] = groups[w.c] || []).push(w));
    const order = Object.keys(groups).sort((a, b) => (CLS_ORDER.indexOf(a) + 99) % 99 - (CLS_ORDER.indexOf(b) + 99) % 99);
    el.innerHTML = order.map(c => { const g = groups[c], [lo, hi] = range(g);
      return `<div class="grp"><span>${esc(g[0].cn)}</span><span class="num">${g.length}</span></div>` + g.map(w => itemHtml(w, lo, hi)).join(''); }).join('');
  } else {
    const [lo, hi] = range(L);
    el.innerHTML = L.map(w => itemHtml(w, lo, hi)).join('');
  }
  el.querySelectorAll('.item').forEach(it => {
    const go = () => { st.key = it.dataset.k; render(); if (innerWidth < 860) $('#detail').scrollIntoView({behavior: 'smooth'}); };
    it.onclick = go; it.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
  });
}

function chart(w) {
  const W = 760, H = 260, pl = 46, pr = 14, pt = 12, pb = 34;
  const ds = M.d, cap = 3000;
  const x = d => pl + (W - pl - pr) * Math.log(d / ds[0]) / Math.log(ds[ds.length - 1] / ds[0]);
  const ref = D.ref[w.c] || [];
  const ymax = Math.min(cap, Math.max(...w.c0, ...w.c1, ...ref) * 1.05);
  const y = v => pt + (H - pt - pb) * (1 - Math.min(v, ymax) / ymax);
  const path = c => c.map((v, i) => `${i ? 'L' : 'M'}${x(ds[i]).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const wmax = Math.max(...w.wt);
  const bars = w.wt.map((v, i) => {
    const x0 = i ? (x(ds[i - 1]) + x(ds[i])) / 2 : pl, x1 = i < ds.length - 1 ? (x(ds[i]) + x(ds[i + 1])) / 2 : W - pr;
    const h = (H - pt - pb) * 0.9 * v / wmax;
    return `<rect class="w" x="${x0.toFixed(1)}" y="${(H - pb - h).toFixed(1)}" width="${(x1 - x0).toFixed(1)}" height="${h.toFixed(1)}"><title>${ds[i]}m 权重 ${(v * 100).toFixed(1)}%</title></rect>`;
  }).join('');
  const ticks = [0, .25, .5, .75, 1].map(f => Math.round(ymax * f / 100) * 100);
  const grid = ticks.map(t => `<line x1="${pl}" x2="${W - pr}" y1="${y(t)}" y2="${y(t)}"/><text x="${pl - 6}" y="${y(t) + 4}" text-anchor="end">${t}</text>`).join('');
  const xt = ds.filter(d => [3, 10, 20, 30, 50, 75, 110, 150].includes(d)).map(d => `<text x="${x(d)}" y="${H - 12}" text-anchor="middle">${d}m</text>`).join('');
  const dots = w.c1.map((v, i) => `<circle class="dot" cx="${x(ds[i]).toFixed(1)}" cy="${y(v).toFixed(1)}" r="3"><title>${ds[i]}m：原厂 ${w.c0[i]} → 满配 ${v} ms</title></circle>`).join('');
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(w.n)} 各距离 eTTK 曲线">
    <g class="grid">${grid}</g>${bars}${xt}
    ${ref.length ? `<path class="ref" d="${path(ref)}"/>` : ''}<path class="stock" d="${path(w.c0)}"/><path class="best" d="${path(w.c1)}"/>${dots}</svg>
    <div class="legend"><span><i style="border-color:var(--accent)"></i>满配</span><span><i style="border-color:var(--chart-stock);border-top-style:dashed"></i>原厂</span>
    <span><i style="border-color:var(--chart-ref);border-top-style:dotted"></i>同类中位数</span><span><i style="border-color:var(--accent);opacity:.3;border-top-width:8px"></i>优势距离权重</span>
    <span>纵轴越低越快，超过 ${cap}ms 截断</span></div>`;
}

function renderDetail(w) {
  const el = $('#detail');
  if (!w) { el.innerHTML = ''; return; }
  const pf = w.pf;
  const share = Object.entries(pf.band_share).filter(([, v]) => v >= .05).map(([k, v]) => `<span class="chip">${esc(k)} ${Math.round(v * 100)}%</span>`).join('');
  const tag = it => it[3] ? '<span class="tag muted">原厂</span>' : (it[4] ? '<span class="tag good">稳</span>' : '<span class="tag warn">看打法</span>');
  const role = st.role >= 0 && w.ro[st.role] ? w.ro[st.role] : null;
  const roleBtns = w.ro.length ? `<div class="roles seg" role="group" aria-label="打法">
      <button type="button" data-r="-1" aria-pressed="${!role}">按优势距离（推荐）</button>
      ${w.ro.map((r, i) => `<button type="button" data-r="${i}" aria-pressed="${st.role === i}">${esc(r[0])}</button>`).join('')}</div>` : '';
  const items = role
    ? role[5].map(it => `<tr><td>${esc(it[0])}</td><td><b>${esc(it[1])}</b></td><td class="r num">${fmt(it[2])}</td><td class="r">—</td><td class="r">—</td><td>${it[3] ? '<span class="tag muted">原厂</span>' : ''}</td></tr>`).join('')
    : w.it.map(it => { const c = w.ct[it[5]];
    return `<tr><td>${esc(it[0])}</td><td><b>${esc(it[1])}</b></td><td class="r num">${fmt(it[2])}</td>
      <td class="r num">${c ? fmt(c[0]) : '—'}</td><td class="r num">${c && c[1] != null ? fmt(c[1], 1) : '—'}</td><td>${tag(it)}</td></tr>`; }).join('');
  const path = w.path.map(p => `<li><div class="what"><b>${esc(p[0])} → ${esc(p[1])}</b>
      <small>${p[2] > 0 ? '+' : ''}${fmt(p[2])} 点 · 累计 ${fmt(p[5])}/${fmt(w.bud)} 点</small></div>
      <div class="gain num">-${fmt(p[3])} ms<small>${p[4] == null ? '免费替换' : fmt(p[4], 1) + ' ms/点'}</small></div>
      <div class="prog"><i style="width:${Math.min(100, 100 * p[5] / w.bud).toFixed(0)}%"></i></div></li>`).join('');
  const bands = M.bands.slice(0, 4).map(b => b[0]).filter(b => w.mg.some(m => b in m[4]));
  const bestB = Object.fromEntries(bands.map(b => [b, Math.min(...w.mg.map(m => m[4][b] ?? 1e9))]));
  const mags = w.mg.map(m => `<tr class="${m[5] ? 'on' : ''}"><td><b>${esc(m[0])}</b></td><td class="r num">${m[1]}</td>
      <td class="r num">${fmt(m[2], 2)}s</td><td class="r num">${fmt(m[3], 2)}s</td>
      ${bands.map(b => `<td class="r num ${m[4][b] === bestB[b] ? 'best-cell' : ''}">${m[4][b] ?? '—'}</td>`).join('')}
      <td>${[m[5] ? '<span class="tag accent">满配选择</span>' : '', m[6] ? '<span class="tag muted">原厂</span>' : '',
             m[7] ? '<span class="tag bad">负面偏大</span>' : '', !m[8] ? '<span class="tag warn">超预算</span>' : ''].join(' ')}</td></tr>`).join('');
  const li = (arr, f) => arr.length ? `<ul class="mini">${arr.map(f).join('')}</ul>` : '<p class="note">无</p>';
  el.innerHTML = `
  <section class="card">
    <h2>${esc(w.n)} <small class="note">${esc(w.cn)}</small></h2>
    <div class="chips"><span class="chip accent">优势距离：${esc(pf.best_band)}</span><span class="chip">核心 ${pf.core[0]}–${pf.core[1]}m</span>${share}
      ${w.fx.map(f => `<span class="chip">预留 ${esc(f[0])}（${fmt(f[1])}点）</span>`).join('')}</div>
    <div class="kpis">
      <div class="kpi"><span>原厂加权 eTTK</span><b class="num">${fmt(w.s0)} ms</b></div>
      <div class="kpi good"><span>满配加权 eTTK</span><b class="num">${fmt(w.s1)} ms</b></div>
      <div class="kpi good"><span>提升</span><b class="num">${fmt(w.g, 1)}%</b></div>
      <div class="kpi"><span>满配点数</span><b class="num">${fmt(w.cost)} / ${fmt(w.bud)}</b></div>
      <div class="kpi"><span>射速 · 弹匣 · 开镜</span><b class="num" style="font-size:1rem">${fmt(w.st.rpm)} · ${w.st.mag} · ${fmt(w.st.ads, 2)}s</b></div>
    </div>
  </section>
  <section class="card"><h3>各距离击杀时间 <small>阴影越高 = 这把枪在该距离越占优</small></h3>${chart(w)}</section>
  <section class="card"><h3>毕业配装 <small>${role ? `${esc(role[0])}：只看 ${role[6].map(esc).join('、')} 距离段，该段 eTTK ${fmt(role[2])} → ${fmt(role[1])} ms（快 ${fmt(role[3], 1)}%），${fmt(role[4])}/${fmt(w.bud)} 点` : '贡献 = 换回原厂会慢多少 ms'}</small></h3>
    ${roleBtns}
    <div class="scroll"><table class="tbl"><thead><tr><th>槽位</th><th>配件</th><th class="r">点数</th><th class="r">贡献 ms</th><th class="r">ms/点</th><th>稳定性</th></tr></thead><tbody>${items}</tbody></table></div></section>
  ${w.path.length ? `<section class="card"><h3>未满级升级顺序 <small>解锁到哪一步就装到哪一步</small></h3><ol class="steps">${path}</ol></section>` : ''}
  ${w.mg.length > 1 ? `<section class="card"><h3>弹匣取舍 <small>其余按满配不变；各距离段 eTTK（ms），绿色为该段最快</small></h3>
    <div class="scroll"><table class="tbl"><thead><tr><th>弹匣</th><th class="r">容量</th><th class="r">开镜</th><th class="r">换弹</th>${bands.map(b => `<th class="r">${esc(b)}</th>`).join('')}<th>说明</th></tr></thead><tbody>${mags}</tbody></table></div>
    <p class="note">中远距离按持续交战计算：一个弹匣通常要打不止一个敌人、也不需要快速转点，所以容量更重要；开镜速度在远处的权重更低。“负面偏大”指开镜慢了 0.05 秒以上，或换弹慢了 25% 以上。</p></section>` : ''}
  <section class="card cols">
    <div><h3>免费提升 <small>不加点就能更快</small></h3>${li(w.free, s => `<li><span>${esc(s[0])} → ${esc(s[1])}</span><span class="num" style="color:var(--good)">${fmt(s[3])} ms</span></li>`)}</div>
    <div><h3>最划算的加点 <small>ms/点</small></h3>${li(w.buy, s => `<li><span>${esc(s[0])} → ${esc(s[1])}（+${fmt(s[2])}）</span><span class="num">${fmt(s[4], 1)}</span></li>`)}</div>
    <div><h3>避坑 <small>加点反而变慢</small></h3>${li(w.bad, s => `<li><span>${esc(s[1])}</span><span class="num" style="color:var(--bad)">+${fmt(s[3])} ms</span></li>`)}</div>
  </section>
  ${w.q.length ? `<p class="note">定性配件（模型没有计入，按需取舍）：${w.q.map(esc).join('、')}</p>` : ''}`;
  el.querySelectorAll('[data-r]').forEach(b => b.onclick = () => { st.role = +b.dataset.r; renderDetail(w); });
}

function render() {
  renderControls();
  const L = filtered();
  if (!L.some(w => w.k === st.key)) st.key = L.length ? L[0].k : null;
  renderList(L);
  renderDetail(D.w.find(w => w.k === st.key));
  $('#count').textContent = `${L.length} 把`;
}

$('#q').oninput = e => { st.q = e.target.value; render(); };
$('#band').onchange = e => { st.band = e.target.value; render(); };
$('#sort').onchange = e => { st.sort = e.target.value; render(); };
$('#theme').onclick = () => {
  const r = document.documentElement, dark = r.dataset.theme ? r.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  r.dataset.theme = dark ? 'light' : 'dark';
};

// ---------- landing page / hall switching ----------
const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
                set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };
function show(view, anchor, smooth) {
  const hall = view === 'hall';
  $('#introView').hidden = hall; $('#hallView').hidden = !hall;
  $('#tabIntro').setAttribute('aria-current', hall ? 'false' : 'page');
  $('#tabHall').setAttribute('aria-current', hall ? 'page' : 'false');
  if (hall) render();
  const target = anchor && document.getElementById(anchor);
  if (target) target.scrollIntoView({behavior: smooth ? 'smooth' : 'auto'}); else window.scrollTo(0, 0);
}
document.addEventListener('click', e => {
  const a = e.target.closest('a[href^="#"]');
  if (!a) return;
  const id = a.getAttribute('href').slice(1);
  e.preventDefault();
  if (a.dataset.cls) { st.cls = a.dataset.cls; st.key = null; }
  if (id === 'hall' || a.dataset.go === 'hall') { history.replaceState(null, '', '#hall'); show('hall'); }
  else { history.replaceState(null, '', '#' + id); show('intro', id === 'intro' ? null : id, true); }
});
const skip = $('#skipIntro');
if (skip) { skip.checked = store.get('skipIntro') === '1'; skip.onchange = () => store.set('skipIntro', skip.checked ? '1' : '0'); }
show(location.hash === '#hall' || store.get('skipIntro') === '1' ? 'hall' : 'intro',
     ['logic', 'tactics'].includes(location.hash.slice(1)) ? location.hash.slice(1) : null);
"""

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<title>__TITLE__ · 配件交换收益率大厅</title>
<style>__CSS__</style>
</head>
<body>
<header class="top">
  <div>
    <h1>__TITLE__ · 配件交换收益率大厅</h1>
    <div class="sub">数据 __DATE__（构建 __BUILD__）· 压枪补偿 __SKILL__% · 目标半径 __RADIUS__ m · eTTK 越低越快</div>
  </div>
  <div class="top-actions">
    <nav class="tabs" aria-label="页面">
      <a href="#intro" data-go="intro" id="tabIntro">配枪逻辑与策略</a>
      <a href="#hall" data-go="hall" id="tabHall">配装大厅</a>
    </nav>
    __EXTRA_LINKS__
    <button class="btn" id="theme" type="button" aria-label="切换深浅色">◐ 深浅色</button>
  </div>
</header>
<div id="introView">__INTRO__</div>
<div id="hallView" hidden>
<div class="toolbar" role="toolbar" aria-label="筛选">
  <div class="seg" id="cls" aria-label="枪种"></div>
  <select id="band" aria-label="排序距离"></select>
  <select id="sort" aria-label="排序方式">
    <option value="score">按 eTTK 从快到慢</option>
    <option value="gain">按改装提升幅度</option>
    <option value="name">按名称</option>
  </select>
  <input id="q" type="search" placeholder="搜索枪名…" aria-label="搜索枪名">
  <span class="grow"></span><span class="chip num" id="count"></span>
</div>
<main>
  <nav class="list" id="list" aria-label="武器列表"></nav>
  <div class="detail" id="detail" aria-live="polite"></div>
</main>
<div style="padding:0 clamp(14px,3vw,32px) 24px">
<details class="help"><summary>怎么读这页</summary><ul>
  <li><b>eTTK</b>：从开始交战到击杀一个满血目标的期望用时（毫秒），开镜、子弹飞行、后坐和散布造成的脱靶、换弹都算在内。</li>
  <li><b>优势距离</b>：只看原厂素体，和同类枪的中位数比；比同类快的距离权重高。列表默认按这个权重加权排序，也可以切换到某个距离段。</li>
  <li><b>ms/点</b>：每多花 1 点配件预算，在优势距离上能快多少毫秒。“免费替换”指不加点也能更快。</li>
  <li><b>稳 / 看打法</b>：压枪水平取弱、中、强三档时都会入选的配件标“稳”。</li>
</ul></details>
</div>
</div>
<footer>数据来源：__SOURCE__ · 非官方计算工具，结果用于比较相对强弱，不代表逐毫秒的实测值</footer>
<script>__JS__</script>
</body>
</html>
"""


def render(res: Dict, cfg: Dict, patch: Dict = None) -> str:
    from . import guide_html, insights
    data = _slim(res)
    m = data["meta"]
    js = JS.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))) \
           .replace("__CLS__", json.dumps(CLS_ORDER))
    title = cfg.get("title", res["meta"]["game"])
    intro = guide_html.render(insights.build(res), res["meta"], cfg, patch=patch)
    pages = (cfg.get("pages_url") or "").rstrip("/")
    repo = (cfg.get("repo_url") or "").rstrip("/")
    extra = []
    if pages:
        extra.append(f'<a class="btn" href="{pages}/" title="打开手机端单手速查版">📱 手机版</a>')
    if repo:
        extra.append(f'<a class="btn" href="{repo}/releases/latest" title="下载离线 Windows EXE 与零权限 Android APK">📦 离线下载</a>')
    rep = {"__TITLE__": title, "__DATE__": m["date"], "__BUILD__": m["build"],
           "__SKILL__": str(int(round(m["skill"] * 100))), "__RADIUS__": str(m["radius"]),
           "__SOURCE__": m["source"], "__CSS__": CSS, "__JS__": js,
           "__EXTRA_LINKS__": "".join(extra)}
    out = HTML
    for k in ("__CSS__", "__TITLE__", "__DATE__", "__BUILD__", "__SKILL__", "__RADIUS__", "__SOURCE__", "__EXTRA_LINKS__"):
        out = out.replace(k, rep[k])
    return out.replace("__INTRO__", intro).replace("__JS__", js)
