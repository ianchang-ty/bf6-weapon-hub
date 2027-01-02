"""Self-contained, offline SaaS Bento HTML workspace with progressive disclosure.

Single-screen core focus + 180ms debounced hover popovers + symmetric 3D card flips +
contextual filter/compare jumps & slide-over detail drawer. Zero external dependencies.
"""
from __future__ import annotations

import json
from typing import Dict

CLS_ORDER = ["ar", "carbine", "smg", "lmg", "dmr", "sniper", "shotgun", "sidearm"]

ICON_THEME = (
    '<svg class="ic theme-ic" viewBox="0 0 24 24" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41'
    'M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'
)
ICON_PHONE = (
    '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">'
    '<rect x="6" y="2" width="12" height="20" rx="2.5"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>'
)
ICON_DOWNLOAD = (
    '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/>'
    '<line x1="12" y1="15" x2="12" y2="3"/></svg>'
)


def _slim(res: Dict) -> Dict:
    ws = []
    for w in res["weapons"]:
        sw = w["swaps"]
        free = [s for s in sw if s["kind"] == "free"][:5]
        buy = sorted([s for s in sw if s["kind"] == "buy" and s["yield"]], key=lambda s: -s["yield"])[:6]
        bad = sorted([s for s in sw if s["kind"] == "bad" and s["d_cost"] > 0], key=lambda s: -s["d_ms"])[:5]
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
            "st0": w["stock"]["stats"],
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
  --bg:#f4f7fb;--bg-mesh-1:rgba(59,130,246,.08);--bg-mesh-2:rgba(16,185,129,.06);
  --panel:#ffffff;--panel-2:#f1f5fb;--panel-3:#e6edf7;
  --line:#dbe3ef;--line-strong:#c1cfe3;
  --text:#0f172a;--muted:#5b677d;
  --accent:#2563eb;--accent-fg:#ffffff;--accent-soft:rgba(37,99,235,.11);--accent-glow:rgba(37,99,235,.22);
  --cmp:#0891b2;--cmp-soft:rgba(8,145,178,.13);
  --good:#059669;--good-soft:rgba(5,150,105,.12);
  --warn:#d97706;--warn-soft:rgba(217,119,6,.13);
  --bad:#dc2626;--bad-soft:rgba(220,38,38,.12);
  --chart-stock:#94a3b8;--chart-ref:#d97706;
  --shadow-sm:0 1px 2px rgba(15,23,42,.04);
  --shadow:0 1px 3px rgba(15,23,42,.05),0 10px 26px -6px rgba(15,23,42,.07);
  --shadow-pop:0 14px 36px -6px rgba(15,23,42,.22),0 2px 8px rgba(15,23,42,.08);
  --radius:15px;--radius-sm:10px;
  --ease:cubic-bezier(.22,1,.36,1);
  --font:"Inter","PingFang SC","Microsoft YaHei","Noto Sans SC","Segoe UI",system-ui,sans-serif;
}
:root[data-theme="dark"]{
  --bg:#090d16;--bg-mesh-1:rgba(59,130,246,.13);--bg-mesh-2:rgba(16,185,129,.08);
  --panel:#111726;--panel-2:#172033;--panel-3:#1f2b44;
  --line:#243047;--line-strong:#364869;
  --text:#ecf2fc;--muted:#93a3bc;
  --accent:#60a5fa;--accent-fg:#081120;--accent-soft:rgba(96,165,250,.15);--accent-glow:rgba(96,165,250,.28);
  --cmp:#22d3ee;--cmp-soft:rgba(34,211,238,.15);
  --good:#34d399;--good-soft:rgba(52,211,153,.14);
  --warn:#fbbf24;--warn-soft:rgba(251,191,36,.15);
  --bad:#f87171;--bad-soft:rgba(248,113,113,.15);
  --chart-stock:#64748b;--chart-ref:#f59e0b;
  --shadow-sm:0 1px 2px rgba(0,0,0,.35);
  --shadow:0 1px 2px rgba(0,0,0,.45),0 12px 30px -6px rgba(0,0,0,.48);
  --shadow-pop:0 18px 42px -6px rgba(0,0,0,.72),0 0 0 1px rgba(96,165,250,.22);
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#090d16;--bg-mesh-1:rgba(59,130,246,.13);--bg-mesh-2:rgba(16,185,129,.08);
    --panel:#111726;--panel-2:#172033;--panel-3:#1f2b44;
    --line:#243047;--line-strong:#364869;
    --text:#ecf2fc;--muted:#93a3bc;
    --accent:#60a5fa;--accent-fg:#081120;--accent-soft:rgba(96,165,250,.15);--accent-glow:rgba(96,165,250,.28);
    --cmp:#22d3ee;--cmp-soft:rgba(34,211,238,.15);
    --good:#34d399;--good-soft:rgba(52,211,153,.14);
    --warn:#fbbf24;--warn-soft:rgba(251,191,36,.15);
    --bad:#f87171;--bad-soft:rgba(248,113,113,.15);
    --chart-stock:#64748b;--chart-ref:#f59e0b;
    --shadow-sm:0 1px 2px rgba(0,0,0,.35);
    --shadow:0 1px 2px rgba(0,0,0,.45),0 12px 30px -6px rgba(0,0,0,.48);
    --shadow-pop:0 18px 42px -6px rgba(0,0,0,.72),0 0 0 1px rgba(96,165,250,.22);
  }
}
html.theme-anim,html.theme-anim *{
  transition:background-color .34s var(--ease),border-color .34s var(--ease),color .24s var(--ease),box-shadow .34s var(--ease)!important;
}
*{box-sizing:border-box}
html{font-size:14.5px;scroll-behavior:smooth}
body{
  margin:0;color:var(--text);font-family:var(--font);line-height:1.58;
  background-color:var(--bg);
  background-image:
    radial-gradient(920px 460px at 8% -6%,var(--bg-mesh-1),transparent 65%),
    radial-gradient(820px 440px at 95% 4%,var(--bg-mesh-2),transparent 65%);
  background-attachment:fixed;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;
}
::-webkit-scrollbar{width:6px;height:6px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:var(--line-strong);border-radius:99px}
::-webkit-scrollbar-thumb:hover{background:var(--muted)}

.num{font-variant-numeric:tabular-nums;font-feature-settings:"tnum"}
.pos-txt{color:var(--good);font-weight:700}
.bad-txt{color:var(--bad);font-weight:700}
.muted-txt{color:var(--muted)}
.ic{width:14px;height:14px;stroke:currentColor;stroke-width:1.95;fill:none;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}
.theme-ic{transition:transform .48s var(--ease)}
html[data-theme="light"] .theme-ic{transform:rotate(180deg)}

/* ---------- Compact Frosted Header ---------- */
header.top{
  padding:8px clamp(12px,2vw,26px);
  display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;justify-content:space-between;
  border-bottom:1px solid color-mix(in srgb,var(--line) 75%,transparent);
  background:color-mix(in srgb,var(--bg) 84%,transparent);
  backdrop-filter:saturate(1.5) blur(14px);-webkit-backdrop-filter:saturate(1.5) blur(14px);
}
.brand-wrap{display:flex;align-items:center;gap:9px;min-width:0}
.brand-mark{
  width:28px;height:28px;border-radius:8px;display:grid;place-items:center;flex-shrink:0;
  background:linear-gradient(135deg,var(--accent),color-mix(in srgb,var(--accent) 55%,var(--cmp)));
  color:#fff;font-weight:800;font-size:.8rem;box-shadow:0 4px 12px -3px var(--accent-glow);
}
header.top h1{margin:0;font-size:clamp(1rem,1.45vw,1.16rem);font-weight:800;letter-spacing:-.01em;white-space:nowrap}
header.top .sub{color:var(--muted);font-size:.73rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media (max-width:1180px){header.top .sub{display:none}}
.top-actions{display:flex;gap:6px;align-items:center;flex-wrap:wrap}

/* ---------- Buttons, Tabs & Pills ---------- */
.tabs{
  display:inline-flex;background:var(--panel-2);border:1px solid var(--line);
  border-radius:11px;padding:2.5px;gap:2px;
}
.tabs a{
  color:var(--muted);text-decoration:none;font-size:.82rem;font-weight:600;
  padding:5px 12px;border-radius:8px;transition:all .2s var(--ease);
}
.tabs a:hover{color:var(--text)}
.tabs a[aria-current="page"]{
  background:var(--panel);color:var(--text);font-weight:750;
  box-shadow:var(--shadow-sm),0 0 0 1px color-mix(in srgb,var(--line) 80%,transparent);
}
.btn{
  appearance:none;border:1px solid var(--line);background:var(--panel);color:var(--text);
  border-radius:9px;padding:5px 10px;font:inherit;font-size:.81rem;font-weight:650;
  text-decoration:none;display:inline-flex;align-items:center;gap:5px;cursor:pointer;
  box-shadow:var(--shadow-sm);
  transition:background .18s var(--ease),border-color .18s var(--ease),color .18s var(--ease),transform .15s var(--ease);
}
.btn:hover{border-color:var(--accent);background:var(--accent-soft);color:var(--accent);transform:translateY(-1px)}
.btn:active{transform:translateY(0) scale(.98)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-fg);font-weight:750}
.btn.primary:hover{background:var(--text);border-color:var(--text);color:var(--bg)}
.btn.cmp-on{background:var(--cmp-soft);border-color:var(--cmp);color:var(--cmp)}
.btn.copied{background:var(--good-soft);border-color:var(--good);color:var(--good)}
.btn-xs{padding:3px 8px;font-size:.76rem;border-radius:7px}
.btn:focus-visible,.seg button:focus-visible,input:focus-visible,select:focus-visible,.item:focus-visible,.flip-btn:focus-visible,[data-pop-t]:focus-visible{
  outline:2px solid var(--accent);outline-offset:2px;
}

/* ---------- Sticky Workspace Filter Bar ---------- */
.toolbar{
  position:sticky;top:0;z-index:15;
  backdrop-filter:saturate(1.6) blur(16px);-webkit-backdrop-filter:saturate(1.6) blur(16px);
  background:color-mix(in srgb,var(--bg) 86%,transparent);
  border-bottom:1px solid var(--line);
  padding:6px clamp(12px,2vw,26px);
  display:flex;flex-wrap:wrap;gap:6px;align-items:center;
}
.seg{
  display:inline-flex;flex-wrap:wrap;background:var(--panel-2);border:1px solid var(--line);
  border-radius:9px;padding:2px;gap:1.5px;
}
.seg button{
  border:0;background:transparent;color:var(--muted);font:inherit;font-size:.76rem;font-weight:650;
  padding:3.5px 8px;border-radius:6.5px;cursor:pointer;transition:all .18s var(--ease);white-space:nowrap;
}
.seg button:hover{color:var(--text)}
.seg button[aria-pressed="true"]{
  background:var(--accent);color:var(--accent-fg);font-weight:750;
  box-shadow:0 2px 8px -2px var(--accent-glow);
}
.toolbar select{
  font:inherit;font-size:.77rem;font-weight:650;color:var(--text);
  background:var(--panel);border:1px solid var(--line);border-radius:8px;
  padding:4px 7px;cursor:pointer;box-shadow:var(--shadow-sm);
}
.search-box{position:relative;display:flex;align-items:center;flex:1 1 135px;max-width:210px}
.search-box input{
  width:100%;font:inherit;font-size:.78rem;color:var(--text);background:var(--panel);
  border:1px solid var(--line);border-radius:8px;padding:4px 26px 4px 9px;
  box-shadow:var(--shadow-sm);transition:border-color .18s,box-shadow .18s;
}
.search-box input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft);outline:none}
.kbd-hint{
  position:absolute;right:7px;pointer-events:none;font-family:ui-monospace,Consolas,monospace;
  font-size:.7rem;padding:0 5px;border-radius:4px;background:var(--panel-2);
  border:1px solid var(--line);color:var(--muted);
}
.search-box input:focus + .kbd-hint{opacity:0}
.toolbar .grow{flex:1}
.hint-tip{font-size:.75rem;color:var(--muted);display:inline-flex;align-items:center;gap:6px}
@media (max-width:1120px){.hint-tip{display:none}}

/* ---------- Chips, Tags & Hoverable Indicators ---------- */
.chips{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.chip{
  display:inline-flex;align-items:center;gap:4px;padding:2.5px 9px;border-radius:999px;
  background:var(--panel-2);color:var(--muted);font-size:.76rem;font-weight:650;
  border:1px solid var(--line);white-space:nowrap;
}
.chip.accent{background:var(--accent-soft);color:var(--accent);border-color:color-mix(in srgb,var(--accent) 28%,transparent);font-weight:750}
.chip.good{background:var(--good-soft);color:var(--good);border-color:color-mix(in srgb,var(--good) 28%,transparent);font-weight:750}
.chip.cmp{background:var(--cmp-soft);color:var(--cmp);border-color:color-mix(in srgb,var(--cmp) 32%,transparent);font-weight:750}
.tag{display:inline-flex;align-items:center;padding:1.5px 7px;border-radius:999px;font-size:.72rem;font-weight:750;white-space:nowrap}
.tag.good{background:var(--good-soft);color:var(--good)}
.tag.warn{background:var(--warn-soft);color:var(--warn)}
.tag.bad{background:var(--bad-soft);color:var(--bad)}
.tag.muted{background:var(--panel-2);color:var(--muted);border:1px solid var(--line)}
.tag.accent{background:var(--accent-soft);color:var(--accent)}
.tag.cmp{background:var(--cmp-soft);color:var(--cmp)}

/* Visual cue for hover-dwell items */
[data-pop-t]{cursor:help}
button[data-pop-t],a[data-pop-t],.att-pill[data-pop-t],.jump-pill[data-pop-t]{cursor:pointer}
.has-pop{
  border-bottom:1px dashed color-mix(in srgb,var(--accent) 55%,var(--muted));
}

/* ---------- Single-Screen Two-Pane Workspace ---------- */
main.workspace{
  display:grid;grid-template-columns:minmax(235px,285px) minmax(0,1fr);
  gap:13px;padding:10px clamp(12px,2vw,26px) 18px;align-items:start;
}
@media (max-width:920px){
  main.workspace{grid-template-columns:minmax(0,1fr)}
  .list{position:static!important;max-height:38vh!important;border:1px solid var(--line);border-radius:var(--radius);padding:8px;background:var(--panel-2)}
  .toolbar{position:static}
  .search-box{max-width:none}
}
.grp{
  position:sticky;top:0;z-index:2;margin:6px 0 2px;padding:4px 6px;
  font-size:.73rem;font-weight:800;color:var(--muted);letter-spacing:.05em;
  background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(6px);
  display:flex;justify-content:space-between;border-radius:6px;
}
@media (max-width:920px){.grp{background:var(--panel-2)}}
.list{
  position:sticky;top:56px;max-height:calc(100vh - 70px);overflow:auto;
  padding-right:4px;display:flex;flex-direction:column;gap:5px;
}
.item{
  position:relative;display:grid;grid-template-columns:1fr auto;gap:3px 8px;
  padding:9px 11px;border-radius:11px;background:var(--panel);
  border:1px solid var(--line);cursor:pointer;box-shadow:var(--shadow-sm);
  transition:border-color .18s var(--ease),transform .18s var(--ease),background .18s var(--ease);
}
.item::before{
  content:"";position:absolute;left:0;top:8px;bottom:8px;width:3px;border-radius:0 3px 3px 0;
  background:var(--accent);opacity:0;transform:scaleY(.4);transition:opacity .18s,transform .18s var(--ease);
}
.item:hover{border-color:var(--line-strong);transform:translateX(2px)}
.item[aria-current="true"]{
  border-color:var(--accent);
  background:linear-gradient(135deg,color-mix(in srgb,var(--panel) 86%,var(--accent) 14%),var(--panel));
  box-shadow:0 0 0 2px var(--accent-soft);
}
.item[aria-current="true"]::before{opacity:1;transform:scaleY(1)}
.item.is-cmp{border-color:var(--cmp)}
.item .name-row{display:flex;align-items:center;gap:6px;min-width:0}
.item .rk{font-size:.71rem;font-weight:700;color:var(--muted);min-width:18px}
.item .name{font-weight:750;font-size:.92rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.item .meta{grid-column:1/-1;display:flex;gap:6px;align-items:center;color:var(--muted);font-size:.74rem}
.item .score{font-weight:800;text-align:right;font-size:.89rem}
.bar{grid-column:1/-1;height:4px;border-radius:99px;background:var(--panel-2);overflow:hidden}
.bar>i{
  display:block;height:100%;border-radius:99px;
  background:linear-gradient(90deg,var(--accent),color-mix(in srgb,var(--accent) 45%,var(--good)));
}
.empty{color:var(--muted);padding:24px;text-align:center;background:var(--panel);border-radius:var(--radius);border:1px dashed var(--line)}

/* ---------- Right Bento Dashboard (Fits 1 Screen!) ---------- */
.detail{display:flex;flex-direction:column;gap:10px;min-width:0}
.bento-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
@media (max-width:760px){.bento-pair{grid-template-columns:minmax(0,1fr)}}

.card{
  background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  box-shadow:var(--shadow);padding:11px 14px;min-width:0;
  animation:rise .26s var(--ease);
}
@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}
.card-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px 8px;margin-bottom:8px}
.card-head-nowrap{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:7px}
.card h2{margin:0;font-size:1.14rem;font-weight:850;letter-spacing:-.01em;display:flex;align-items:center;gap:6px;white-space:nowrap}
.card h3{margin:0;font-size:.89rem;font-weight:780;display:flex;align-items:center;gap:6px;min-width:0}
.card h3 small{color:var(--muted);font-weight:500;font-size:.73rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* ---------- Symmetric, Zero-Overlap 3D Flip Cards ---------- */
.flip-scene{perspective:1400px;animation:rise .26s var(--ease)}
.flip-card{
  display:grid;grid-template-areas:"face";
  transform-style:preserve-3d;
  transition:transform .54s var(--ease);
  transition-delay:calc(var(--stagger,0) * 30ms);
  position:relative;height:100%;
}
.flip-card.is-flipped{transform:rotateY(180deg)}
.flip-face{
  grid-area:face;
  animation:none!important;
  backface-visibility:hidden;-webkit-backface-visibility:hidden;
  min-width:0;width:100%;
  display:flex;flex-direction:column;justify-content:space-between;
  transition:opacity .2s ease,visibility .2s ease,border-color .22s var(--ease);
}
.flip-front{
  transform:rotateY(0deg);
  opacity:1;visibility:visible;z-index:2;
}
.flip-back{
  transform:rotateY(180deg);
  opacity:0;visibility:hidden;pointer-events:none;z-index:1;
  background:linear-gradient(145deg,color-mix(in srgb,var(--panel-2) 86%,var(--accent) 14%),var(--panel));
  border-color:color-mix(in srgb,var(--accent) 42%,var(--line));
}
.flip-card.is-flipped .flip-front{opacity:0;visibility:hidden;pointer-events:none;z-index:1}
.flip-card.is-flipped .flip-back{opacity:1;visibility:visible;pointer-events:auto;z-index:2}

.flip-btn{
  appearance:none;border:1px solid color-mix(in srgb,var(--accent) 32%,var(--line));
  background:var(--accent-soft);color:var(--accent);border-radius:8px;
  padding:4px 9px;font:inherit;font-size:.76rem;font-weight:750;cursor:pointer;
  display:inline-flex;align-items:center;gap:4px;white-space:nowrap;
  transition:all .18s var(--ease);
}
.flip-btn:hover{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}
.flip-btn.ghost{background:var(--panel);color:var(--text);border-color:var(--line)}
.flip-btn.ghost:hover{background:var(--text);color:var(--bg);border-color:var(--text)}

/* ---------- Hero Attachment Capsules (Hover Dwell Targets) ---------- */
.att-grid{
  display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;
}
@media (max-width:680px){.att-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.att-pill{
  position:relative;padding:6.5px 10px;border-radius:10px;
  background:var(--panel-2);border:1px solid var(--line);
  display:flex;align-items:center;justify-content:space-between;gap:6px;
  transition:border-color .18s var(--ease),transform .18s var(--ease),background .18s var(--ease),box-shadow .18s var(--ease);
}
.att-pill:hover{
  border-color:var(--accent);background:color-mix(in srgb,var(--panel-2) 82%,var(--accent) 18%);
  transform:translateY(-1px);box-shadow:0 4px 14px -4px var(--accent-glow);
}
.att-pill .slot-lbl{display:block;font-size:.71rem;color:var(--muted);font-weight:650}
.att-pill .att-name{display:block;font-size:.86rem;font-weight:780;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.att-pill .att-yield{text-align:right;flex-shrink:0}
.att-pill .att-yield b{display:block;font-size:.78rem}
.att-pill .att-yield small{display:block;font-size:.68rem;color:var(--muted)}

.card-foot-bar{
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  margin-top:8px;padding-top:6px;border-top:1px solid color-mix(in srgb,var(--line) 70%,transparent);
  font-size:.74rem;color:var(--muted);
}
.drawer-link{
  appearance:none;border:0;background:transparent;color:var(--accent);
  font:inherit;font-size:.77rem;font-weight:750;cursor:pointer;padding:0;
  display:inline-flex;align-items:center;gap:4px;
}
.drawer-link:hover{text-decoration:underline}

/* ---------- Hero Back: Compact 2x3 Stat Bars ---------- */
.stat-grid-compact{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px}
.stat-mini{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:7px 10px}
.stat-mini-head{display:flex;justify-content:space-between;font-size:.77rem;margin-bottom:4px}
.stat-track{position:relative;height:6px;border-radius:99px;background:var(--panel-2);overflow:hidden}
.stat-track .b0{position:absolute;left:0;top:0;bottom:0;background:var(--chart-stock);opacity:.38;border-radius:99px}
.stat-track .b1{position:absolute;left:0;top:0;bottom:0;background:var(--accent);border-radius:99px}

/* ---------- Compact Interactive Chart ---------- */
.chart-card{padding:12px 16px}
.chart{width:100%;height:auto;display:block;cursor:crosshair;touch-action:pan-y}
.chart .grid line{stroke:var(--line);stroke-width:1}
.chart text{fill:var(--muted);font-size:10.5px;font-family:var(--font)}
.chart .w{fill:var(--accent);opacity:.11;transition:opacity .15s}
.chart .w.hot{opacity:.26}
.chart .stock{stroke:var(--chart-stock);stroke-width:1.9;fill:none;stroke-dasharray:6 5}
.chart .ref{stroke:var(--chart-ref);stroke-width:1.5;fill:none;stroke-dasharray:2 4}
.chart .cmp-line{stroke:var(--cmp);stroke-width:2.2;fill:none;stroke-dasharray:7 4;animation:drawCurve .6s var(--ease)}
.chart .best-area{fill:url(#bestGrad);opacity:.85}
.chart .best{
  stroke:var(--accent);stroke-width:2.6;fill:none;stroke-linecap:round;stroke-linejoin:round;
  stroke-dasharray:1400;stroke-dashoffset:1400;animation:drawCurve .7s var(--ease) forwards;
}
@keyframes drawCurve{to{stroke-dashoffset:0}}
.chart .dot{fill:var(--panel);stroke:var(--accent);stroke-width:2;transition:r .14s}
.chart .dot.hot{r:5;fill:var(--accent)}
.chart .xhair{stroke:var(--text);stroke-width:1;stroke-dasharray:3 3;opacity:.45;pointer-events:none}
.chart .hit-col{fill:transparent}
.inline-legend{display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-size:.75rem;color:var(--muted)}
.inline-legend i{display:inline-block;width:14px;height:0;border-top:2.5px solid;vertical-align:middle;margin-right:4px}

/* ---------- Bottom Bento Decision Cards (Upgrade & Magazine) ---------- */
.step-mini-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
.step-mini{
  display:grid;grid-template-columns:22px 1fr auto;gap:8px;align-items:center;
  padding:6px 9px;border-radius:9px;background:var(--panel-2);border:1px solid transparent;
  font-size:.81rem;transition:border-color .16s;
}
.step-mini:hover{border-color:var(--accent)}
.step-idx{
  width:20px;height:20px;border-radius:6px;display:grid;place-items:center;
  background:var(--accent);color:var(--accent-fg);font-size:.72rem;font-weight:800;
}
.swap-groups{display:flex;flex-direction:column;gap:8px}
.swap-row-lbl{font-size:.72rem;font-weight:750;color:var(--muted);margin-bottom:3px;display:block}

.mag-verdict-grid{display:flex;flex-direction:column;gap:7px}
.mag-box{
  padding:8px 11px;border-radius:10px;background:var(--panel-2);border:1px solid var(--line);
  display:flex;justify-content:space-between;align-items:center;gap:8px;
}
.mag-box.primary{border-left:3px solid var(--accent)}
.mag-box.cqb{border-left:3px solid var(--good)}
.mag-box span{font-size:.73rem;color:var(--muted);display:block}
.mag-box b{font-size:.87rem}

.mini-tbl{width:100%;border-collapse:collapse;font-size:.78rem}
.mini-tbl th{text-align:left;color:var(--muted);font-weight:700;padding:4px 6px;border-bottom:1px solid var(--line);font-size:.72rem}
.mini-tbl td{padding:5px 6px;border-bottom:1px solid color-mix(in srgb,var(--line) 65%,transparent)}
.mini-tbl tr:last-child td{border-bottom:0}
.mini-tbl tr.on td{background:var(--accent-soft)}
.mini-tbl .r{text-align:right}
.best-cell{font-weight:800;color:var(--good)}

/* ---------- Guide Bento Page (#introView) ---------- */
.intro{max-width:1220px;margin:0 auto;padding:14px clamp(14px,2.6vw,30px) 32px;display:flex;flex-direction:column;gap:14px}
.guide-strip{
  padding:14px 18px;border-radius:var(--radius);background:var(--panel);border:1px solid var(--line);
  box-shadow:var(--shadow);display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;
}
.guide-strip h2{margin:2px 0 0;font-size:1.18rem;font-weight:850}
.guide-strip p{margin:3px 0 0;color:var(--muted);font-size:.83rem;max-width:68ch}
.eyebrow-sm{display:block;color:var(--accent);font-weight:800;font-size:.71rem;letter-spacing:.04em}

.guide-bento-4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media (max-width:840px){.guide-bento-4{grid-template-columns:minmax(0,1fr)}}

.alloc-mini{display:flex;flex-direction:column;gap:6px}
.alloc-mini-row{display:grid;grid-template-columns:76px 1fr 95px;gap:8px;align-items:center;font-size:.77rem}
.alloc-bar{display:flex;height:11px;border-radius:99px;overflow:hidden;background:var(--panel-2)}
.alloc-bar i{display:block;height:100%;transition:filter .15s;cursor:help}
.alloc-bar i:hover{filter:brightness(1.2)}

.stance-4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.stance-tile{padding:7px 10px;border-radius:10px;background:var(--panel-2);border:1px solid var(--line)}
.stance-tile-top{display:flex;justify-content:space-between;font-size:.73rem;color:var(--muted)}
.stance-tile b{font-size:1.02rem;font-weight:800}
.spread-meter{height:4px;border-radius:99px;background:var(--panel-3);overflow:hidden;margin-top:3px}
.spread-meter i{display:block;height:100%;border-radius:99px;background:var(--accent)}
.stance-tile.warn .spread-meter i{background:var(--warn)}
.stance-tile.bad .spread-meter i{background:var(--bad)}
.stance-tile.good .spread-meter i{background:var(--good)}

.cls-flip-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:11px}
.cls-flip-item .flip-face{padding:12px 14px;border-radius:14px;border:1px solid var(--line);background:var(--panel);box-shadow:var(--shadow-sm);gap:9px}
.cls-flip-item .flip-back{background:linear-gradient(155deg,color-mix(in srgb,var(--panel-2) 84%,var(--accent) 16%),var(--panel));border-color:color-mix(in srgb,var(--accent) 42%,var(--line))}
.cls-card-top{display:flex;justify-content:space-between;align-items:center;gap:6px}
.cls-card-top h4{margin:0;font-size:.96rem;font-weight:800}
.jump-pills{display:flex;flex-wrap:wrap;gap:5px}
.jump-pill{
  appearance:none;border:1px solid var(--line);background:var(--panel-2);color:var(--text);
  border-radius:7px;padding:2.5px 8px;font:inherit;font-size:.75rem;font-weight:700;
  text-decoration:none;cursor:pointer;transition:all .16s var(--ease);
}
.jump-pill:hover{border-color:var(--accent);background:var(--accent-soft);color:var(--accent);transform:translateY(-1px)}
.cls-line{font-size:.77rem;color:var(--muted);line-height:1.48}
.cls-line b{color:var(--text)}
.compact-rules{margin:0;padding-left:1.15em;font-size:.81rem;color:var(--text);display:flex;flex-direction:column;gap:5px}
.compact-rules span{color:var(--muted)}

/* ---------- Global 180ms Hover Dwell Popover ---------- */
.popover{
  position:fixed;left:0;top:0;z-index:9999;pointer-events:none;
  max-width:320px;min-width:210px;padding:10px 12px;border-radius:12px;
  background:color-mix(in srgb,var(--panel) 95%,var(--panel-2));
  backdrop-filter:saturate(1.6) blur(14px);-webkit-backdrop-filter:saturate(1.6) blur(14px);
  border:1px solid color-mix(in srgb,var(--accent) 38%,var(--line-strong));
  box-shadow:var(--shadow-pop);color:var(--text);font-size:.78rem;line-height:1.5;
  opacity:0;transform:translateY(4px) scale(.98);
  transition:opacity .16s var(--ease),transform .16s var(--ease);
}
.popover.is-vis{opacity:1;transform:translateY(0) scale(1)}
.pop-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:4px;padding-bottom:4px;border-bottom:1px solid var(--line)}
.pop-head b{font-size:.82rem;font-weight:800}
.pop-body{display:flex;flex-direction:column;gap:3px;color:var(--muted)}
.pop-body div{color:var(--text)}

/* ---------- Right Slide-Over Detail Drawer ---------- */
.drawer-backdrop{
  position:fixed;inset:0;z-index:80;background:rgba(4,8,16,.55);
  backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px);
  opacity:0;visibility:hidden;pointer-events:none;
  transition:opacity .24s var(--ease),visibility .24s;
}
.drawer-backdrop.is-open{opacity:1;visibility:visible;pointer-events:auto}
.drawer{
  position:fixed;top:0;right:0;bottom:0;z-index:81;
  width:min(680px,94vw);background:var(--panel);border-left:1px solid var(--line-strong);
  box-shadow:-16px 0 44px rgba(0,0,0,.45);
  display:flex;flex-direction:column;
  transform:translateX(102%);transition:transform .3s var(--ease);
}
.drawer-backdrop.is-open .drawer{transform:translateX(0)}
.drawer-head{
  padding:14px 18px;border-bottom:1px solid var(--line);
  display:flex;align-items:center;justify-content:space-between;gap:10px;
}
.drawer-head h3{margin:0;font-size:1.05rem;font-weight:800}
.drawer-body{padding:16px 18px 28px;overflow-y:auto;display:flex;flex-direction:column;gap:16px}

.tbl{width:100%;border-collapse:separate;border-spacing:0;font-size:.83rem}
.tbl th{position:sticky;top:0;text-align:left;font-weight:700;color:var(--muted);font-size:.74rem;padding:7px 9px;border-bottom:1px solid var(--line);background:var(--panel)}
.tbl td{padding:7px 9px;border-bottom:1px solid color-mix(in srgb,var(--line) 70%,transparent);vertical-align:middle}
.tbl tr:last-child td{border-bottom:0}
.tbl td.r,.tbl th.r{text-align:right}
.tbl tr.on td{background:var(--accent-soft)}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}

footer{color:var(--muted);font-size:.76rem;text-align:center;padding:4px 16px 22px}
[hidden]{display:none!important}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{animation:none!important;transition:none!important}
}
"""

JS = r"""
const D = __DATA__;
const M = D.meta;
const CLS_ORDER = __CLS__;
const EXTRA_DRAWERS = __DRAWERS__;
const $ = s => document.querySelector(s);
const $$ = s => document.querySelectorAll(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (v, n = 0) => (v == null || !Number.isFinite(Number(v))) ? '—' : Number(v).toFixed(n);
const st = { cls: 'all', band: 'weighted', q: '', sort: 'score', key: null, role: -1, cmpKey: null, heroFlip: false, upgFlip: false, magFlip: false };

const IC_COPY = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';
const IC_CMP = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>';
const IC_FLIP = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/></svg>';

const store = {
  get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (_) {} }
};

(function initTheme() {
  const saved = store.get('bf6_hall_theme');
  if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved;
})();

/* ---------- Global 180ms Hover-Dwell Popover Engine ---------- */
const popEl = $('#pop');
let popTimer = null, popWarmUntil = 0, popTarget = null;

function hidePop() {
  clearTimeout(popTimer);
  popTimer = null;
  if (popEl && !popEl.hidden) {
    popEl.classList.remove('is-vis');
    popWarmUntil = Date.now() + 260;
    setTimeout(() => { if (!popTarget && popEl) popEl.hidden = true; }, 160);
  }
  popTarget = null;
}

function showPopFor(el, anchorRect) {
  if (!popEl || !el) return;
  const title = el.getAttribute('data-pop-t') || '';
  const body = el.getAttribute('data-pop-b') || '';
  const badge = el.getAttribute('data-pop-m') || '';
  if (!title && !body) return;
  popTarget = el;
  const rows = body.split('\n').filter(Boolean).map(line => `<div>${esc(line)}</div>`).join('');
  popEl.innerHTML = (title ? `<div class="pop-head"><b>${esc(title)}</b>${badge ? `<span class="tag accent num">${esc(badge)}</span>` : ''}</div>` : '') +
    `<div class="pop-body num">${rows}</div>`;
  popEl.hidden = false;
  const r = anchorRect || el.getBoundingClientRect();
  const pr = popEl.getBoundingClientRect();
  let top = r.top - pr.height - 9;
  if (top < 10) top = r.bottom + 9;
  let left = r.left + (r.width - pr.width) / 2;
  left = Math.max(10, Math.min(innerWidth - pr.width - 10, left));
  popEl.style.left = `${Math.round(left)}px`;
  popEl.style.top = `${Math.round(top)}px`;
  requestAnimationFrame(() => popEl.classList.add('is-vis'));
}

document.addEventListener('mouseover', e => {
  const t = e.target.closest('[data-pop-t]');
  if (t === popTarget) return;
  clearTimeout(popTimer);
  if (!t) { hidePop(); return; }
  const delay = Date.now() < popWarmUntil ? 65 : 180;
  popTimer = setTimeout(() => showPopFor(t), delay);
});
document.addEventListener('focusin', e => {
  const t = e.target.closest('[data-pop-t]');
  if (t) showPopFor(t);
});
document.addEventListener('focusout', hidePop);
window.addEventListener('scroll', hidePop, { passive: true });

/* ---------- Core Weapon Metrics & Filtering ---------- */
function bandMs(curve, band) {
  let s = 0, q = 0;
  M.d.forEach((d, i) => { if (d >= band[1] && d < band[2]) { s += curve[i] * M.prior[i]; q += M.prior[i]; } });
  return q ? s / q : Infinity;
}
function metric(w) {
  if (!w) return Infinity;
  if (st.band === 'weighted') return w.s1;
  const b = M.bands.find(b => b[0] === st.band);
  return b ? bandMs(w.c1, b) : w.s1;
}
function filtered() {
  const q = st.q.trim().toLowerCase();
  let L = D.w.filter(w => (st.cls === 'all' || w.c === st.cls) && (!q || (w.n + ' ' + w.k + ' ' + w.cn).toLowerCase().includes(q)));
  const key = { score: metric, gain: w => -w.g, name: w => w.n }[st.sort];
  const ci = c => (CLS_ORDER.indexOf(c) + 99) % 99;
  const grouped = st.cls === 'all' && st.sort !== 'name';
  L.sort((a, b) => {
    if (grouped && a.c !== b.c) return ci(a.c) - ci(b.c);
    const x = key(a), y = key(b);
    return typeof x === 'string' ? x.localeCompare(y) : x - y;
  });
  return L;
}

function renderControls() {
  const classes = [...new Set(D.w.map(w => w.c))].sort((a, b) => (CLS_ORDER.indexOf(a) + 99) % 99 - (CLS_ORDER.indexOf(b) + 99) % 99);
  const name = c => (D.w.find(w => w.c === c) || {}).cn || c;
  $('#cls').innerHTML = [['all', '全部']].concat(classes.map(c => [c, name(c)])).map(([c, t]) =>
    `<button type="button" data-c="${c}" aria-pressed="${st.cls === c}">${esc(t)}</button>`).join('');
  $('#cls').querySelectorAll('button').forEach(b => b.onclick = () => { st.cls = b.dataset.c; render(); });
  $('#band').innerHTML = [['weighted', '优势距离加权']].concat(M.bands.slice(0, 4).map(b => [b[0], `${b[0]}（${b[1]}–${b[2] >= 1000 ? '∞' : b[2]}m）`]))
    .map(([v, t]) => `<option value="${v}" ${st.band === v ? 'selected' : ''}>${esc(t)}</option>`).join('');
}

function itemHtml(w, lo, hi, rank) {
  const v = metric(w);
  const pct = Number.isFinite(v) && hi > lo ? 100 - 84 * (v - lo) / (hi - lo) : 100;
  const isCmp = st.cmpKey === w.k;
  return `<div class="item ${isCmp ? 'is-cmp' : ''}" role="button" tabindex="0" data-k="${w.k}" aria-current="${w.k === st.key}">
    <div class="name-row"><span class="rk num">#${rank}</span><span class="name">${esc(w.n)}</span>${isCmp ? '<span class="tag cmp">基准</span>' : ''}</div>
    <span class="score num">${fmt(v)}<small class="muted-txt"> ms</small></span>
    <div class="meta"><span>${esc(w.cn)}</span><span class="tag accent">${esc(w.pf.best_band)}</span><span class="num">-${fmt(w.g, 1)}%</span></div>
    <div class="bar"><i style="width:${pct.toFixed(1)}%"></i></div></div>`;
}
function range(L) {
  const vals = L.map(metric).filter(Number.isFinite);
  return vals.length ? [Math.min(...vals), Math.max(...vals)] : [0, 1];
}
function renderList(L) {
  const el = $('#list');
  if (!L.length) { el.innerHTML = '<div class="empty">无匹配武器，可清空搜索词或切换枪种</div>'; return; }
  if (st.cls === 'all' && st.sort !== 'name') {
    const groups = {};
    L.forEach(w => (groups[w.c] = groups[w.c] || []).push(w));
    const order = Object.keys(groups).sort((a, b) => (CLS_ORDER.indexOf(a) + 99) % 99 - (CLS_ORDER.indexOf(b) + 99) % 99);
    el.innerHTML = order.map(c => {
      const g = groups[c], [lo, hi] = range(g);
      return `<div class="grp"><span>${esc(g[0].cn)}</span><span class="num">${g.length}</span></div>` +
        g.map((w, i) => itemHtml(w, lo, hi, i + 1)).join('');
    }).join('');
  } else {
    const [lo, hi] = range(L);
    el.innerHTML = L.map((w, i) => itemHtml(w, lo, hi, i + 1)).join('');
  }
  el.querySelectorAll('.item').forEach(it => {
    const go = () => {
      if (st.key !== it.dataset.k) {
        st.key = it.dataset.k;
        st.heroFlip = false; st.upgFlip = false; st.magFlip = false;
      }
      hidePop();
      render();
      if (innerWidth < 920) $('#detail').scrollIntoView({behavior: 'smooth'});
    };
    it.onclick = go;
    it.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
  });
}

/* ---------- Compact SVG Curve with Adaptive Combat-Range Y-Axis ---------- */
function chart(w, cmpW) {
  const W = 760, H = 166, pl = 42, pr = 14, pt = 8, pb = 23;
  const ds = M.d, cap = 3000;
  const x = d => pl + (W - pl - pr) * Math.log(d / ds[0]) / Math.log(ds[ds.length - 1] / ds[0]);
  const ref = D.ref[w.c] || [];
  const cmpCurve = (cmpW && cmpW.k !== w.k) ? cmpW.c1 : [];
  // Scale Y-axis around meaningful combat distances (weight >= 1.5% or <= 75m) so 150m 3000ms caps don't flatten 3-60m curves
  const coreIdx = ds.map((d, i) => (w.wt[i] >= 0.015 || d <= 60) ? i : -1).filter(i => i >= 0);
  const coreVals = coreIdx.flatMap(i => [w.c0[i], w.c1[i], ref[i] || 0, cmpCurve[i] || 0]).filter(v => v > 0 && v < cap);
  const rawMax = coreVals.length ? Math.max(...coreVals) * 1.25 : Math.max(...w.c0, ...w.c1);
  const ymax = Math.min(cap, Math.max(400, Math.ceil(rawMax / 200) * 200));
  const y = v => pt + (H - pt - pb) * (1 - Math.min(v, ymax) / Math.max(1, ymax));
  const path = c => c.map((v, i) => `${i ? 'L' : 'M'}${x(ds[i]).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const areaPath = `${path(w.c1)} L${x(ds[ds.length - 1]).toFixed(1)},${(H - pb).toFixed(1)} L${x(ds[0]).toFixed(1)},${(H - pb).toFixed(1)} Z`;
  const wmax = Math.max(...w.wt, 0.001);
  const bars = w.wt.map((v, i) => {
    const x0 = i ? (x(ds[i - 1]) + x(ds[i])) / 2 : pl, x1 = i < ds.length - 1 ? (x(ds[i]) + x(ds[i + 1])) / 2 : W - pr;
    const h = (H - pt - pb) * 0.86 * v / wmax;
    return `<rect class="w" data-wi="${i}" x="${x0.toFixed(1)}" y="${(H - pb - h).toFixed(1)}" width="${(x1 - x0).toFixed(1)}" height="${h.toFixed(1)}"/>`;
  }).join('');
  const hitCols = ds.map((d, i) => {
    const x0 = i ? (x(ds[i - 1]) + x(d)) / 2 : pl, x1 = i < ds.length - 1 ? (x(d) + x(ds[i + 1])) / 2 : W - pr;
    const diff = w.c1[i] - w.c0[i];
    const lines = [
      `推荐配置：${w.c1[i]} ms（较原厂 ${diff <= 0 ? diff : '+' + diff} ms）`,
      `原厂素体：${w.c0[i]} ms` + (ref[i] != null ? ` · 同类中位：${ref[i]} ms` : ''),
    ];
    if (cmpCurve.length) {
      const cd = w.c1[i] - cmpCurve[i];
      lines.push(`对比 ${cmpW.n}：${cmpCurve[i]} ms（差 ${cd <= 0 ? cd : '+' + cd} ms）`);
    }
    return `<rect class="hit-col" data-idx="${i}" data-pop-t="距离 ${d} m 期望耗时" data-pop-m="权重 ${(w.wt[i] * 100).toFixed(1)}%" data-pop-b="${esc(lines.join('\n'))}" x="${x0.toFixed(1)}" y="${pt}" width="${(x1 - x0).toFixed(1)}" height="${H - pt - pb}"/>`;
  }).join('');
  const clipped = Math.max(...w.c0, ...w.c1) > ymax;
  const ticks = [0, .5, 1].map(f => Math.round(ymax * f / 100) * 100);
  const grid = ticks.map((t, ti) => `<line x1="${pl}" x2="${W - pr}" y1="${y(t).toFixed(1)}" y2="${y(t).toFixed(1)}"/><text x="${pl - 5}" y="${(y(t) + 3.5).toFixed(1)}" text-anchor="end">${ti === 2 && clipped ? t + '+' : t}</text>`).join('');
  const xt = ds.filter(d => [3, 10, 20, 30, 50, 75, 110, 150].includes(d)).map(d => `<text x="${x(d).toFixed(1)}" y="${H - 7}" text-anchor="middle">${d}m</text>`).join('');
  const dots = w.c1.map((v, i) => `<circle class="dot" data-di="${i}" cx="${x(ds[i]).toFixed(1)}" cy="${y(v).toFixed(1)}" r="2.9"/>`).join('');

  return `<svg class="chart" id="ettkSvg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(w.n)} 各距离 eTTK 曲线">
    <defs>
      <linearGradient id="bestGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.22"/>
        <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.0"/>
      </linearGradient>
    </defs>
    <g class="grid">${grid}</g>
    ${bars}${xt}
    <path class="best-area" d="${areaPath}"/>
    ${ref.length ? `<path class="ref" d="${path(ref)}"/>` : ''}
    <path class="stock" d="${path(w.c0)}"/>
    ${cmpCurve.length ? `<path class="cmp-line" d="${path(cmpCurve)}"/>` : ''}
    <path class="best" d="${path(w.c1)}"/>
    <line class="xhair" id="xhairLine" x1="0" x2="0" y1="${pt}" y2="${H - pb}" hidden/>
    ${dots}${hitCols}
  </svg>`;
}

function bindChartHover() {
  const svg = $('#ettkSvg');
  const xline = $('#xhairLine');
  if (!svg || !xline) return;
  svg.querySelectorAll('.hit-col').forEach(col => {
    const idx = +col.dataset.idx;
    col.addEventListener('mouseenter', () => {
      svg.querySelectorAll('.dot.hot,.w.hot').forEach(n => n.classList.remove('hot'));
      const dot = svg.querySelector(`[data-di="${idx}"]`);
      if (dot) {
        dot.classList.add('hot');
        const cx = dot.getAttribute('cx');
        xline.setAttribute('x1', cx); xline.setAttribute('x2', cx);
        xline.removeAttribute('hidden');
      }
      const wb = svg.querySelector(`[data-wi="${idx}"]`);
      if (wb) wb.classList.add('hot');
    });
  });
  svg.addEventListener('mouseleave', () => {
    svg.querySelectorAll('.dot.hot,.w.hot').forEach(n => n.classList.remove('hot'));
    xline.setAttribute('hidden', '');
  });
}

function statBarMini(label, v0, v1, maxVal, unit, lowerBetter) {
  if (v0 == null && v1 == null) return '';
  const a = v0 != null ? Number(v0) : Number(v1);
  const b = v1 != null ? Number(v1) : a;
  const d = b - a;
  const good = lowerBetter ? d < -1e-4 : d > 1e-4;
  const bad = lowerBetter ? d > 1e-4 : d < -1e-4;
  const digits = (unit === 's' || unit === '°') ? 2 : 0;
  const dCls = good ? 'pos-txt' : (bad ? 'bad-txt' : 'muted-txt');
  const dTxt = Math.abs(d) > 1e-3 ? ` <span class="${dCls}">(${d > 0 ? '+' : ''}${d.toFixed(digits)}${unit})</span>` : '';
  const p0 = Math.min(100, Math.max(4, (a / maxVal) * 100));
  const p1 = Math.min(100, Math.max(4, (b / maxVal) * 100));
  return `<div class="stat-mini">
    <div class="stat-mini-head"><span>${esc(label)}</span><span class="num">${a.toFixed(digits)} → <b>${b.toFixed(digits)}${unit}</b>${dTxt}</span></div>
    <div class="stat-track"><i class="b0" style="width:${p0.toFixed(1)}%"></i><i class="b1" style="width:${p1.toFixed(1)}%"></i></div>
  </div>`;
}

function buildCopyText(w, role) {
  const list = role ? role[5] : w.it;
  const title = role ? `${role[0]}预设` : `优势距离推荐（${w.pf.best_band} · 核心 ${w.pf.core[0]}–${w.pf.core[1]}m）`;
  const s0 = role ? role[2] : w.s0, s1 = role ? role[1] : w.s1, g = role ? role[3] : w.g;
  const lines = [
    `【${w.n} · ${title}】参考 eTTK ${fmt(s0)} → ${fmt(s1)} ms（缩短 ${fmt(g, 1)}%）`,
    `推荐配件：${list.map(x => `${x[0]}-${x[1]}(${fmt(x[2])}点)`).join(' / ') || '保留原厂'}`,
  ];
  if (!role && w.path.length) lines.push(`优先解锁：${w.path.slice(0, 4).map((p, i) => `#${i + 1} ${p[0]}→${p[1]}`).join('，')}`);
  return lines.join('\n');
}

/* ---------- Slide-Over Full Detail Drawer ---------- */
function openDrawer(title, bodyHtml) {
  $('#drawerTitle').textContent = title;
  $('#drawerBody').innerHTML = bodyHtml;
  const bd = $('#drawerBackdrop');
  bd.classList.add('is-open');
  bd.setAttribute('aria-hidden', 'false');
}
function closeDrawer() {
  const bd = $('#drawerBackdrop');
  if (!bd) return;
  bd.classList.remove('is-open');
  bd.setAttribute('aria-hidden', 'true');
}

function openWeaponDrawer(w, role) {
  const tag = it => it[3] ? '<span class="tag muted">原厂保留</span>' : (it[4] ? '<span class="tag good">稳 · 通用</span>' : '<span class="tag warn">随手感微调</span>');
  const rows = (role ? role[5] : w.it).map(it => {
    const c = !role ? w.ct[it[5]] : null;
    return `<tr><td>${esc(it[0])}</td><td><b>${esc(it[1])}</b></td><td class="r num">${fmt(it[2])}</td>
      <td class="r num">${c ? fmt(c[0]) : '—'}</td><td class="r num pos-txt">${c && c[1] != null ? fmt(c[1], 1) : '—'}</td>
      <td>${role ? (it[3] ? '<span class="tag muted">原厂保留</span>' : '<span class="tag accent">预设入选</span>') : tag(it)}</td></tr>`;
  }).join('');
  const pathRows = w.path.map((p, i) =>
    `<tr><td class="num">#${i + 1}</td><td>${esc(p[0])} → <b>${esc(p[1])}</b></td><td class="r num">${p[2] > 0 ? '+' : ''}${fmt(p[2])}（累 ${fmt(p[5])}）</td><td class="r num pos-txt">-${fmt(p[3])} ms</td><td class="r num">${p[4] == null ? '同点平替' : fmt(p[4], 1)}</td></tr>`
  ).join('');
  const bands = M.bands.slice(0, 4).map(b => b[0]).filter(b => w.mg.some(m => b in m[4]));
  const bestB = Object.fromEntries(bands.map(b => [b, Math.min(...w.mg.map(m => m[4][b] ?? 1e9))]));
  const magRows = w.mg.map(m => `<tr class="${m[5] ? 'on' : ''}"><td><b>${esc(m[0])}</b></td><td class="r num">${m[1]}</td>
    <td class="r num">${fmt(m[2], 2)}s</td><td class="r num">${fmt(m[3], 2)}s</td>
    ${bands.map(b => `<td class="r num ${m[4][b] === bestB[b] ? 'best-cell' : ''}">${m[4][b] ?? '—'}</td>`).join('')}
    <td>${[m[5] ? '<span class="tag accent">默认推荐</span>' : '', m[6] ? '<span class="tag muted">原厂</span>' : '', m[7] ? '<span class="tag bad">负面偏大</span>' : '', !m[8] ? '<span class="tag warn">超余点</span>' : ''].join(' ')}</td></tr>`).join('');

  let html = `<div><h4>完整推荐配件与单件贡献明细</h4><div class="scroll"><table class="tbl"><thead><tr><th>槽位</th><th>配件</th><th class="r">点数</th><th class="r">拆回变慢 ms</th><th class="r">ms/点</th><th>适用性</th></tr></thead><tbody>${rows}</tbody></table></div></div>`;
  if (pathRows) html += `<div><h4>完整解锁过渡路线（共 ${w.path.length} 步）</h4><div class="scroll"><table class="tbl"><thead><tr><th>步骤</th><th>替换方案</th><th class="r">点数变化</th><th class="r">缩短耗时</th><th class="r">ms/点</th></tr></thead><tbody>${pathRows}</tbody></table></div></div>`;
  if (w.mg.length > 1) html += `<div><h4>全部弹匣距离段耗时对照（共 ${w.mg.length} 款）</h4><div class="scroll"><table class="tbl"><thead><tr><th>弹匣</th><th class="r">容量</th><th class="r">开镜</th><th class="r">换弹</th>${bands.map(b => `<th class="r">${esc(b)}</th>`).join('')}<th>标签</th></tr></thead><tbody>${magRows}</tbody></table></div></div>`;
  openDrawer(`${w.n} · 完整数据明细表`, html);
}

/* ---------- Render Single-Screen Bento Weapon Detail ---------- */
function renderDetail(w) {
  const el = $('#detail');
  if (!w) { el.innerHTML = ''; return; }
  const pf = w.pf;
  const cmpW = st.cmpKey ? D.w.find(x => x.k === st.cmpKey) : null;
  const role = st.role >= 0 && w.ro[st.role] ? w.ro[st.role] : null;
  const s0 = w.st0 || w.st || {}, s1 = w.st || {};

  // Hover popovers for top badges
  const shareLines = Object.entries(pf.band_share).filter(([, v]) => v >= .03)
    .map(([k, v]) => `${k}距离段权重：${Math.round(v * 100)}%`).join('\n');
  const fxTxt = w.fx.map(f => `${f[0]}(${fmt(f[1])}点)`).join('、') || '无';
  const scorePop = [
    `原厂加权 eTTK：${fmt(role ? role[2] : w.s0)} ms`,
    `推荐配置 eTTK：${fmt(role ? role[1] : w.s1)} ms（缩短 ${fmt(role ? (role[2] - role[1]) : (w.s0 - w.s1))} ms）`,
    `预算占用：${fmt(role ? role[4] : w.cost)} / ${fmt(w.bud)} 点（预留瞄具：${fxTxt}）`,
    `基础面板：射速 ${fmt(s1.rpm)} RPM · 弹匣 ${s1.mag} 发 · 开镜 ${fmt(s1.ads, 2)}s · 初速 ${fmt(s1.v0)} m/s`,
  ].join('\n');

  const roleBtns = w.ro.length ? `<div class="seg" role="group" aria-label="预设切换">
    <button type="button" data-r="-1" aria-pressed="${!role}">优势默认</button>
    ${w.ro.map((r, i) => `<button type="button" data-r="${i}" aria-pressed="${st.role === i}" data-pop-t="${esc(r[0])}预设" data-pop-m="-${fmt(r[3], 1)}%" data-pop-b="聚焦距离：${esc(r[6].join('、'))}\n该段耗时：${fmt(r[2])} → ${fmt(r[1])} ms\n预算占用：${fmt(r[4])}/${fmt(w.bud)} 点">${esc(r[0].slice(0, 2))}</button>`).join('')}
  </div>` : '';

  // Attachment Capsules with rich 180ms hover popovers
  const activeItems = role ? role[5] : w.it;
  const attCapsules = activeItems.map(it => {
    const c = !role ? w.ct[it[5]] : null;
    const freeSame = w.free.find(f => f[0] === it[0]);
    const badSame = w.bad.find(b => b[0] === it[0]);
    const yBadge = it[3] ? '原厂保留' : (c && c[1] != null ? `${fmt(c[1], 1)} ms/点` : (c ? `-${fmt(c[0])} ms` : `${fmt(it[2])} 点`));
    const stabTxt = it[3] ? '原厂自带实用件，无需额外花费预算拆换' : (it[4] ? '三档压枪（35% / 60% / 85%）假设下均稳居最优' : '中等压枪推荐，可根据个人控枪手感微调');
    const popLines = [
      `槽位与点数：${it[0]} · 占用 ${fmt(it[2])} 点`,
      it[3]
        ? '原厂默认配件：不占用新增改装预算，综合表现已优于或持平同价位替换件'
        : (c ? `单件收益：拆回原厂会变慢 ${fmt(c[0])} ms${c[1] != null ? `（单点效率 ${fmt(c[1], 1)} ms/点）` : '（同点数平替）'}` : `距离预设配件：针对${role ? role[0] : '优势射程'}优化入选`),
      `适用性：${stabTxt}`,
    ];
    if (freeSame && freeSame[1] !== it[1]) popLines.push(`同槽位 0 成本备选：${freeSame[1]}（${fmt(freeSame[3])} ms）`);
    if (badSame) popLines.push(`同槽位高代价提醒：${badSame[1]}（+${fmt(badSame[3])} ms）`);
    return `<div class="att-pill" tabindex="0" data-pop-t="${esc(it[0])} · ${esc(it[1])}" data-pop-m="${esc(yBadge)}" data-pop-b="${esc(popLines.join('\n'))}">
      <div style="min-width:0"><span class="slot-lbl">${esc(it[0])} · ${fmt(it[2])}点</span><span class="att-name">${esc(it[1])}</span></div>
      <div class="att-yield num"><b class="${it[3] ? 'muted-txt' : 'pos-txt'}">${esc(yBadge)}</b><small>${it[3] ? '保留' : (it[4] ? '稳·通用' : '可微调')}</small></div>
    </div>`;
  }).join('');

  // Back of Hero Card: Compact 2x3 Stat Bars
  const statBars = [
    s1.control != null ? statBarMini('后坐控制', s0.control, s1.control, 100, '', false) : '',
    s1.precision != null ? statBarMini('连射精准', s0.precision, s1.precision, 100, '', false) : '',
    s1.hipfire != null ? statBarMini('腰射表现', s0.hipfire, s1.hipfire, 100, '', false) : '',
    s1.mobility != null ? statBarMini('机动响应', s0.mobility, s1.mobility, 100, '', false) : '',
    s1.ads != null ? statBarMini('开镜耗时', s0.ads, s1.ads, 0.55, 's', true) : '',
    s1.kick != null ? statBarMini('单发上跳', s0.kick, s1.kick, 1.4, '°', true) : (s1.v0 != null ? statBarMini('子弹初速', s0.v0, s1.v0, 1100, 'm/s', false) : ''),
  ].filter(Boolean).slice(0, 6).join('');

  // Bottom-Left Card: Top 3 Upgrade Steps (Front) <-> Free & Negative Swaps (Back)
  const top3Path = w.path.slice(0, 3).map((p, i) => {
    const yStr = p[4] == null ? '同点平替' : `${fmt(p[4], 1)} ms/点`;
    const popB = `点数变化：${p[2] > 0 ? '+' : ''}${fmt(p[2])} 点（累计 ${fmt(p[5])}/${fmt(w.bud)} 点）\n单步收益：缩短 ${fmt(p[3])} ms（${yStr}）`;
    return `<li class="step-mini" tabindex="0" data-pop-t="第 ${i + 1} 步优先解锁" data-pop-m="-${fmt(p[3])} ms" data-pop-b="${esc(popB)}">
      <span class="step-idx num">${i + 1}</span>
      <span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis"><b>${esc(p[0])}</b> → ${esc(p[1])}</span>
      <span class="num pos-txt">-${fmt(p[3])}ms <small class="muted-txt">(${esc(yStr)})</small></span>
    </li>`;
  }).join('') || '<li class="step-mini"><span class="step-idx num">0</span><span>原厂配件已达优势区间最优，无需额外替换</span><span></span></li>';

  const freeChips = w.free.slice(0, 3).map(s =>
    `<span class="chip good" tabindex="0" data-pop-t="0 点同价提速：${esc(s[1])}" data-pop-m="${fmt(s[3])} ms" data-pop-b="替换槽位：${esc(s[0])}\n净增点数：0 点（与原厂件同价平替）">${esc(s[0])}→${esc(s[1])} ${fmt(s[3])}ms</span>`
  ).join('') || '<span class="muted-txt" style="font-size:.77rem">当前素体无同点数平替件</span>';
  const badChips = w.bad.slice(0, 4).map(s =>
    `<span class="chip" tabindex="0" data-pop-t="高代价提醒：${esc(s[1])}" data-pop-m="+${fmt(s[3])} ms" data-pop-b="所在槽位：${esc(s[0])}（额外 +${fmt(s[2])} 点）\n正面交火综合耗时变慢 ${fmt(s[3])} ms，仅在刚需隐蔽等功能时选用">${esc(s[1])} <b class="bad-txt">+${fmt(s[3])}ms</b></span>`
  ).join('') || '<span class="muted-txt" style="font-size:.77rem">无明显正点数负收益陷阱</span>';

  // Bottom-Right Card: Magazine Verdict (Front) <-> Mini Matrix (Back)
  const bands = M.bands.slice(0, 4).map(b => b[0]).filter(b => w.mg.some(m => b in m[4]));
  const bestB = Object.fromEntries(bands.map(b => [b, Math.min(...w.mg.map(m => m[4][b] ?? 1e9))]));
  const chosenMag = w.mg.find(m => m[5]) || w.mg[0];
  const closeFastMag = w.mg.length ? w.mg.reduce((a, b) => ((b[4]['近'] ?? 1e9) < (a[4]['近'] ?? 1e9) ? b : a), w.mg[0]) : null;
  let magFrontHtml = '';
  if (w.mg.length > 1 && chosenMag) {
    const diffClose = closeFastMag && closeFastMag[0] !== chosenMag[0];
    magFrontHtml = `<div class="mag-verdict-grid">
      <div class="mag-box primary" tabindex="0" data-pop-t="中远持续交战默认推荐" data-pop-m="${chosenMag[1]} 发" data-pop-b="开镜耗时：${fmt(chosenMag[2], 2)}s · 战术换弹：${fmt(chosenMag[3], 2)}s\n中远距离单匣常需应对多名对手，分摊换弹后综合耗时最低">
        <div><span>优势射程 / 持续交战推荐</span><b>${esc(chosenMag[0])}（${chosenMag[1]} 发）</b></div>
        <span class="tag accent num">开镜 ${fmt(chosenMag[2], 2)}s</span>
      </div>
      <div class="mag-box cqb" tabindex="0" data-pop-t="0–15m 紧凑近战取舍" data-pop-m="${closeFastMag[4]['近'] ?? '—'} ms" data-pop-b="${diffClose ? `近战图高频绕后时换用 ${closeFastMag[0]} 可省去扩容开镜代价，近距比默认弹匣快 ${(chosenMag[4]['近'] || 0) - (closeFastMag[4]['近'] || 0)} ms` : '当前默认弹匣在 0–15m 近距离同样是耗时最短选择，无需来回切换'}">
        <div><span>0–15m 室内冲点优选</span><b>${esc(closeFastMag[0])}（${diffClose ? '近距更快' : '全距兼顾'}）</b></div>
        <span class="tag good num">近 ${closeFastMag[4]['近'] ?? '—'} ms</span>
      </div>
    </div>`;
  } else {
    magFrontHtml = `<div class="mag-box primary"><div><span>供弹规格</span><b>固定弹仓（${s1.mag} 发 · 开镜 ${fmt(s1.ads, 2)}s）</b></div><span class="tag muted">无弹匣分支</span></div>`;
  }

  const magMiniRows = w.mg.slice(0, 4).map(m => {
    const status = [m[5] ? '默认推荐' : '', m[6] ? '原厂' : '', m[7] ? '开镜/换弹偏慢' : '', !m[8] ? '超出余点' : ''].filter(Boolean).join(' · ') || '可选';
    return `<tr class="${m[5] ? 'on' : ''}" tabindex="0" data-pop-t="${esc(m[0])}（${m[1]} 发）" data-pop-m="${esc(status)}" data-pop-b="开镜耗时：${fmt(m[2], 2)}s · 战术换弹：${fmt(m[3], 2)}s">
      <td><b>${esc(m[0])}</b></td>
      ${bands.map(b => `<td class="r num ${m[4][b] === bestB[b] ? 'best-cell' : ''}">${m[4][b] ?? '—'}</td>`).join('')}
    </tr>`;
  }).join('');

  // Dual-weapon compare inline controls
  const isPinnedSelf = cmpW && cmpW.k === w.k;
  let cmpInline = '';
  if (cmpW && !isPinnedSelf) {
    const dv = Math.round(metric(w) - metric(cmpW));
    cmpInline = `<span class="chip cmp" data-pop-t="双枪同屏对比中" data-pop-b="当前武器：${esc(w.n)}（${fmt(metric(w))} ms）\n基准武器：${esc(cmpW.n)}（${fmt(metric(cmpW))} ms）">
      对比 ${esc(cmpW.n)}：<b class="${dv <= 0 ? 'pos-txt' : 'bad-txt'}">${dv <= 0 ? dv : '+' + dv} ms</b>
    </span>
    <button type="button" class="btn btn-xs" id="swapCmpBtn" title="互换主武器与基准武器视角">${IC_FLIP} 互换</button>
    <button type="button" class="btn btn-xs" id="clearCmpBtn">清除</button>`;
  }

  el.innerHTML = `
  <!-- Row 1: Core Loadout Capsules <-> Ballistic Parameter Bars -->
  <div class="flip-scene">
    <div class="flip-card ${st.heroFlip ? 'is-flipped' : ''}" id="heroFlipCard">
      <section class="card flip-face flip-front">
        <div class="card-head">
          <div class="chips">
            <h2>${esc(w.n)}</h2>
            <span class="chip">${esc(w.cn)}</span>
            <span class="chip accent has-pop" tabindex="0" data-pop-t="素体优势射程与权重" data-pop-m="${esc(pf.best_band)}" data-pop-b="${esc(shareLines || '全距离均衡')}">优：${esc(pf.best_band)}${pf.core[0] != null ? ` · ${pf.core[0]}–${pf.core[1]}m` : ''}</span>
            <span class="chip good num has-pop" tabindex="0" data-pop-t="期望击杀耗时与面板基准" data-pop-m="-${fmt(role ? role[3] : w.g, 1)}%" data-pop-b="${esc(scorePop)}">${fmt(role ? role[1] : w.s1)} ms · 缩短 ${fmt(role ? role[3] : w.g, 1)}%</span>
          </div>
          <div class="chips">
            ${roleBtns}
            <button type="button" class="btn btn-xs" id="copyBuildBtn">${IC_COPY} 复制</button>
            <button type="button" class="btn btn-xs ${isPinnedSelf ? 'cmp-on' : ''}" id="peerCmpBtn" data-pop-t="同射程竞品叠线对比" data-pop-b="将当前武器设为基准，并自动筛选该枪优势射程（${esc(pf.best_band)}）的靠前武器同屏叠线对比">${IC_CMP} ${isPinnedSelf ? '已设基准' : '同射程对比'}</button>
            <button type="button" class="flip-btn" data-card-flip="hero">${IC_FLIP} 参数面</button>
          </div>
        </div>
        <div class="att-grid">${attCapsules}</div>
        <div class="card-foot-bar">
          <span>停留任意配件胶囊查看单件缩短毫秒与平替说明 · 占用 <b class="num">${fmt(role ? role[4] : w.cost)}/${fmt(w.bud)}</b> 点${w.fx.length ? `（另预留 ${esc(w.fx[0][0])} ${fmt(w.fx[0][1])}点）` : ''}</span>
          <button type="button" class="drawer-link" id="openFullDrawerBtn">展开完整明细抽屉 →</button>
        </div>
      </section>

      <section class="card flip-face flip-back">
        <div class="card-head">
          <div class="chips">
            <h2>${esc(w.n)}</h2>
            <span class="tag accent">原厂 vs 推荐配置参数变化</span>
            <span class="muted-txt" style="font-size:.76rem">浅灰为原厂基准，高亮条为推荐配置</span>
          </div>
          <div class="chips">
            <button type="button" class="btn btn-xs" id="copyBuildBackBtn">${IC_COPY} 复制配装</button>
            <button type="button" class="flip-btn ghost" data-card-flip="hero">${IC_FLIP} 返回配件面</button>
          </div>
        </div>
        <div class="stat-grid-compact">${statBars}</div>
        <div class="card-foot-bar">
          <span>射速 <b class="num">${fmt(s1.rpm)} RPM</b> · 弹匣 <b class="num">${s1.mag} 发</b> · 初速 <b class="num">${fmt(s1.v0)} m/s</b>${w.q.length ? ` · 可选机制件：${esc(w.q.join('、'))}` : ''}</span>
          <button type="button" class="drawer-link" id="openFullDrawerBackBtn">查看完整数据表 →</button>
        </div>
      </section>
    </div>
  </div>

  <!-- Row 2: Compact Interactive eTTK Curve -->
  <section class="card chart-card">
    <div class="card-head" style="margin-bottom:6px">
      <div class="chips">
        <h3>各距离击杀耗时曲线 <small>停留节点看差值</small></h3>
        ${cmpInline}
      </div>
      <div class="inline-legend">
        <span class="has-pop" tabindex="0" data-pop-t="推荐配置 eTTK 曲线" data-pop-b="综合计入开镜、飞行延迟、60%压枪残差、散布脱靶、远距短点射与持续交战换弹；纵轴越低击杀越快"><i style="border-color:var(--accent)"></i>推荐</span>
        <span><i style="border-color:var(--chart-stock);border-top-style:dashed"></i>原厂</span>
        <span class="has-pop" tabindex="0" data-pop-t="同类素体中位数参考线" data-pop-b="同枪种原厂素体在各距离的中位水平；蓝色阴影越高的区间代表本枪相比同类优势越大"><i style="border-color:var(--chart-ref);border-top-style:dotted"></i>同类中位</span>
        ${cmpW && !isPinnedSelf ? `<span style="color:var(--cmp)"><i style="border-color:var(--cmp);border-top-style:dashed"></i>${esc(cmpW.n)}</span>` : ''}
      </div>
    </div>
    ${chart(w, cmpW)}
  </section>

  <!-- Row 3: Two Symmetric Flip Decision Cards -->
  <div class="bento-pair">
    <div class="flip-scene">
      <div class="flip-card ${st.upgFlip ? 'is-flipped' : ''}" id="upgFlipCard">
        <section class="card flip-face flip-front">
          <div class="card-head-nowrap">
            <h3>优先解锁过渡 <small>前 3 步</small></h3>
            <button type="button" class="flip-btn" data-card-flip="upg">${IC_FLIP} 平替与提醒</button>
          </div>
          <ol class="step-mini-list">${top3Path}</ol>
          <div class="card-foot-bar">
            <span>按单点收益排序</span>
            ${w.path.length > 3 ? `<button type="button" class="drawer-link" data-open-wdrawer>全部 ${w.path.length} 步 →</button>` : '<span>已含全部步骤</span>'}
          </div>
        </section>
        <section class="card flip-face flip-back">
          <div class="card-head-nowrap">
            <h3>同点平替与高代价提醒</h3>
            <button type="button" class="flip-btn ghost" data-card-flip="upg">${IC_FLIP} 返回过渡</button>
          </div>
          <div class="swap-groups">
            <div><span class="swap-row-lbl">0 点净成本提速（优先免费换）</span><div class="chips">${freeChips}</div></div>
            <div><span class="swap-row-lbl">高代价功能件（加点但耗时增加）</span><div class="chips">${badChips}</div></div>
          </div>
          <div class="card-foot-bar"><span>停留标签查看具体毫秒变化</span></div>
        </section>
      </div>
    </div>

    <div class="flip-scene">
      <div class="flip-card ${st.magFlip ? 'is-flipped' : ''}" id="magFlipCard">
        <section class="card flip-face flip-front">
          <div class="card-head-nowrap">
            <h3>弹匣选型结论 <small>按节奏二选一</small></h3>
            ${w.mg.length > 1 ? `<button type="button" class="flip-btn" data-card-flip="mag">${IC_FLIP} 各距离小表</button>` : ''}
          </div>
          ${magFrontHtml}
          <div class="card-foot-bar">
            <span>中远分摊换弹 · 近战优先开镜</span>
          </div>
        </section>
        <section class="card flip-face flip-back">
          <div class="card-head-nowrap">
            <h3>弹匣距离段耗时 (ms) <small>绿字最快</small></h3>
            <button type="button" class="flip-btn ghost" data-card-flip="mag">${IC_FLIP} 返回结论</button>
          </div>
          <div class="scroll"><table class="mini-tbl"><thead><tr><th>弹匣</th>${bands.map(b => `<th class="r">${esc(b)}</th>`).join('')}</tr></thead><tbody>${magMiniRows}</tbody></table></div>
          <div class="card-foot-bar">
            <span>停留行查看开镜与换弹秒数</span>
            ${w.mg.length > 4 ? `<button type="button" class="drawer-link" data-open-wdrawer>全部 ${w.mg.length} 款 →</button>` : ''}
          </div>
        </section>
      </div>
    </div>
  </div>`;

  el.querySelectorAll('[data-r]').forEach(b => b.onclick = () => { st.role = +b.dataset.r; hidePop(); renderDetail(w); });
  el.querySelectorAll('[data-card-flip]').forEach(b => b.onclick = () => {
    hidePop();
    const kind = b.getAttribute('data-card-flip');
    if (kind === 'hero') { st.heroFlip = !st.heroFlip; $('#heroFlipCard').classList.toggle('is-flipped', st.heroFlip); }
    if (kind === 'upg') { st.upgFlip = !st.upgFlip; $('#upgFlipCard').classList.toggle('is-flipped', st.upgFlip); }
    if (kind === 'mag') { st.magFlip = !st.magFlip; $('#magFlipCard').classList.toggle('is-flipped', st.magFlip); }
  });

  const bindCopy = btn => {
    if (!btn) return;
    btn.onclick = () => {
      const txt = buildCopyText(w, role);
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(() => {
          const old = btn.innerHTML;
          btn.classList.add('copied');
          btn.textContent = '已复制';
          setTimeout(() => { btn.classList.remove('copied'); btn.innerHTML = old; }, 1400);
        });
      }
    };
  };
  bindCopy($('#copyBuildBtn'));
  bindCopy($('#copyBuildBackBtn'));

  // Contextual Jump: Compare with #1 same-range peer!
  const peerBtn = $('#peerCmpBtn');
  if (peerBtn) {
    peerBtn.onclick = () => {
      hidePop();
      if (st.cmpKey === w.k) { st.cmpKey = null; render(); return; }
      st.cmpKey = w.k;
      const targetBand = pf.best_band;
      if (M.bands.some(b => b[0] === targetBand)) st.band = targetBand;
      const peers = filtered().filter(x => x.k !== w.k && x.c === w.c);
      if (peers.length) st.key = peers[0].k;
      render();
    };
  }
  const swapBtn = $('#swapCmpBtn');
  if (swapBtn && cmpW) {
    swapBtn.onclick = () => { hidePop(); const prev = w.k; st.key = cmpW.k; st.cmpKey = prev; render(); };
  }
  const clearBtn = $('#clearCmpBtn');
  if (clearBtn) clearBtn.onclick = () => { hidePop(); st.cmpKey = null; render(); };

  const openWD = () => { hidePop(); openWeaponDrawer(w, role); };
  if ($('#openFullDrawerBtn')) $('#openFullDrawerBtn').onclick = openWD;
  if ($('#openFullDrawerBackBtn')) $('#openFullDrawerBackBtn').onclick = openWD;
  el.querySelectorAll('[data-open-wdrawer]').forEach(b => b.onclick = openWD);

  bindChartHover();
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
  const r = document.documentElement;
  const isDark = r.dataset.theme ? r.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  const next = isDark ? 'light' : 'dark';
  r.classList.add('theme-anim');
  r.dataset.theme = next;
  store.set('bf6_hall_theme', next);
  setTimeout(() => r.classList.remove('theme-anim'), 360);
};

$('#drawerClose').onclick = closeDrawer;
$('#drawerBackdrop').onclick = e => { if (e.target.id === 'drawerBackdrop') closeDrawer(); };

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { hidePop(); closeDrawer(); return; }
  if (e.key === '/' && document.activeElement !== $('#q') && !$('#hallView').hidden) {
    e.preventDefault(); $('#q').focus(); $('#q').select();
  }
});

/* ---------- Unified Delegation: Card Flips, Contextual Jumps & Guide Drawers ---------- */
document.addEventListener('click', e => {
  // Touch fallback for data-pop-t on non-navigation elements
  const popHit = e.target.closest('[data-pop-t]');
  if (popHit && matchMedia('(pointer: coarse)').matches && !popHit.hasAttribute('data-go-w') && !popHit.hasAttribute('data-cls')) {
    showPopFor(popHit);
  }

  const gDrawer = e.target.closest('[data-gdrawer]');
  if (gDrawer) {
    hidePop();
    const k = gDrawer.getAttribute('data-gdrawer');
    if (EXTRA_DRAWERS[k]) openDrawer(EXTRA_DRAWERS[k].title, EXTRA_DRAWERS[k].html);
    return;
  }

  const jumpW = e.target.closest('[data-go-w]');
  if (jumpW) {
    e.preventDefault();
    hidePop(); closeDrawer();
    const wk = jumpW.getAttribute('data-go-w');
    const target = D.w.find(x => x.k === wk || x.n === wk);
    if (target) {
      st.cls = 'all'; st.q = ''; $('#q').value = '';
      st.key = target.k; st.heroFlip = false;
      history.replaceState(null, '', '#hall');
      show('hall');
    }
    return;
  }

  const trig = e.target.closest('[data-flip-trigger]');
  if (trig) {
    hidePop();
    const card = trig.closest('[data-flip-card]');
    if (card) card.classList.toggle('is-flipped');
    return;
  }

  const a = e.target.closest('a[href^="#"]');
  if (!a) return;
  const id = a.getAttribute('href').slice(1);
  e.preventDefault();
  hidePop(); closeDrawer();
  if (a.dataset.cls) { st.cls = a.dataset.cls; st.q = ''; $('#q').value = ''; st.key = null; }
  if (id === 'hall' || a.dataset.go === 'hall') {
    history.replaceState(null, '', '#hall');
    show('hall');
  } else {
    history.replaceState(null, '', '#' + id);
    show('intro', id === 'intro' ? null : id, true);
  }
});

const flipAllBtn = $('#flipAllGuideBtn');
if (flipAllBtn) {
  let allFlipped = false;
  flipAllBtn.onclick = () => {
    hidePop();
    allFlipped = !allFlipped;
    $$('#introView [data-flip-card]').forEach(c => c.classList.toggle('is-flipped', allFlipped));
    flipAllBtn.innerHTML = `${IC_FLIP} ${allFlipped ? '全部恢复正面' : '全部卡片翻面'}`;
  };
}

function show(view, anchor, smooth) {
  const hall = view === 'hall';
  $('#introView').hidden = hall;
  $('#hallView').hidden = !hall;
  $('#tabHall').setAttribute('aria-current', hall ? 'page' : 'false');
  $('#tabIntro').setAttribute('aria-current', hall ? 'false' : 'page');
  if (hall) render();
  const target = anchor && document.getElementById(anchor);
  if (target) target.scrollIntoView({behavior: smooth ? 'smooth' : 'auto'});
  else window.scrollTo(0, 0);
}

const initHash = location.hash.slice(1);
const startInIntro = ['intro', 'logic', 'tactics'].includes(initHash);
show(startInIntro ? 'intro' : 'hall', ['logic', 'tactics'].includes(initHash) ? initHash : null);
"""

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<title>__TITLE__ · 武器配装与数据参考</title>
<style>__CSS__</style>
</head>
<body>
<header class="top">
  <div class="brand-wrap">
    <div class="brand-mark" aria-hidden="true">BF</div>
    <div>
      <h1>__TITLE__ · 武器配装与数据参考</h1>
      <div class="sub">版本 __DATE__（__BUILD__） · __SKILL__% 压枪基准 / 上胸 __RADIUS__m · 重点直览 · 停留看拆解 · 翻面切视角</div>
    </div>
  </div>
  <div class="top-actions">
    <nav class="tabs" aria-label="视图切换">
      <a href="#hall" data-go="hall" id="tabHall">配装工作台</a>
      <a href="#intro" data-go="intro" id="tabIntro">配装思路与实战数据</a>
    </nav>
    __EXTRA_LINKS__
    <button class="btn" id="theme" type="button" aria-label="反转深浅主题">__ICON_THEME__ 主题反转</button>
  </div>
</header>

<div id="hallView">
  <div class="toolbar" role="toolbar" aria-label="武器筛选">
    <div class="seg" id="cls" aria-label="枪种筛选"></div>
    <select id="band" aria-label="排序距离"></select>
    <select id="sort" aria-label="排序指标">
      <option value="score">按 eTTK 从快到慢</option>
      <option value="gain">按改装提速幅度</option>
      <option value="name">按武器名称</option>
    </select>
    <div class="search-box">
      <input id="q" type="search" placeholder="搜索武器名称或代号…" aria-label="搜索武器">
      <span class="kbd-hint">/</span>
    </div>
    <span class="grow"></span>
    <span class="hint-tip">停留胶囊看单件收益 · 点右上角翻面看参数</span>
    <span class="chip num" id="count"></span>
  </div>
  <main class="workspace">
    <nav class="list" id="list" aria-label="武器列表"></nav>
    <div class="detail" id="detail" aria-live="polite"></div>
  </main>
</div>

<div id="introView" hidden>__INTRO__</div>

<footer>数据参考来源：__SOURCE__ · 非官方开源数据计算工具，计算结果用于横向对比参考</footer>

<!-- Global Hover-Dwell Popover & Slide-Over Detail Drawer -->
<div id="pop" class="popover" role="tooltip" hidden></div>
<div id="drawerBackdrop" class="drawer-backdrop" aria-hidden="true">
  <aside class="drawer" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
    <div class="drawer-head">
      <h3 id="drawerTitle">详细数据</h3>
      <button type="button" class="btn btn-xs" id="drawerClose">关闭</button>
    </div>
    <div id="drawerBody" class="drawer-body"></div>
  </aside>
</div>
<script>__JS__</script>
</body>
</html>
"""


def render(res: Dict, cfg: Dict, patch: Dict = None) -> str:
    from . import guide_html, insights
    data = _slim(res)
    m = data["meta"]
    built_insights = insights.build(res)
    intro, drawers = guide_html.render_bento(built_insights, res["meta"], cfg, patch=patch)
    js = (
        JS.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
          .replace("__CLS__", json.dumps(CLS_ORDER))
          .replace("__DRAWERS__", json.dumps(drawers, ensure_ascii=False, separators=(",", ":")))
    )
    title = cfg.get("title", res["meta"]["game"])
    pages = (cfg.get("pages_url") or "").rstrip("/")
    repo = (cfg.get("repo_url") or "").rstrip("/")
    extra = []
    if pages:
        extra.append(f'<a class="btn" href="{pages}/" title="打开移动端与平板响应式速查页">{ICON_PHONE} 手机速查版</a>')
    if repo:
        extra.append(f'<a class="btn" href="{repo}/releases/latest" title="下载离线单文件 Windows EXE 与零权限 Android APK">{ICON_DOWNLOAD} 离线客户端</a>')
    rep = {
        "__TITLE__": title,
        "__DATE__": m["date"],
        "__BUILD__": m["build"],
        "__SKILL__": str(int(round(m["skill"] * 100))),
        "__RADIUS__": str(m["radius"]),
        "__SOURCE__": m["source"],
        "__CSS__": CSS,
        "__EXTRA_LINKS__": "".join(extra),
        "__ICON_THEME__": ICON_THEME,
    }
    out = HTML
    for k in ("__CSS__", "__TITLE__", "__DATE__", "__BUILD__", "__SKILL__", "__RADIUS__", "__SOURCE__", "__EXTRA_LINKS__", "__ICON_THEME__"):
        out = out.replace(k, rep[k])
    return out.replace("__INTRO__", intro).replace("__JS__", js)
