"""Markdown report for one analysed snapshot (Chinese)."""
from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Dict, List

CLS_ORDER = ["ar", "carbine", "smg", "lmg", "dmr", "sniper", "shotgun", "sidearm"]
AUTO = ("ar", "carbine", "smg", "lmg")


def _band_ms(w: Dict, meta: Dict, band, which="best") -> float:
    _, a, b = band
    pts = [(c, p) for d, c, p in zip(meta["distances"], w[which]["curve"], meta["prior"]) if a <= d < b]
    if not pts:
        return float("inf")
    s = sum(p for _, p in pts)
    return sum(c * p for c, p in pts) / s


def _f(v, n=0):
    if v is None:
        return "—"
    return f"{v:.{n}f}"


def _yield(r):
    if r.get("yield") is None:
        return "免费" if r.get("d_cost", 0) <= 0 else "—"
    return f"{r['yield']:.1f}"


def render(res: Dict, cfg: Dict) -> str:
    meta = res["meta"]
    W = res["weapons"]
    P = meta["combat"]
    bands = meta["bands"]
    L: List[str] = []
    L.append(f"# {cfg.get('title', meta['game'])} · 配件交换收益率报告")
    L.append("")
    L.append(f"> 数据版本 `{meta['date']}`（构建 `{meta['build']}`），来源：{meta['source']}。共 {len(W)} 把可改装武器。")
    L.append(f"> 模型假设：中等压枪（补偿 {int(P['skill'] * 100)}% 竖直后坐），目标为上胸、半径 {P['target_radius_m']} m，"
             f"不计爆头。瞄具不参与优化（保留原厂并预留点数）。")
    if cfg.get("player_level") is not None:
        L.append(f"> 等级限制：只使用 {cfg['player_level']} 级及以下已解锁的配件。")
    L.append("")
    L.append("## 怎么读这份报告")
    L.append("")
    L.append("- **eTTK（有效击杀时间，毫秒）**：从开始交战到击杀一个满血目标的期望用时。算法把开镜、子弹飞行、"
             "后坐和散布导致的脱靶、换弹都算进去了。数值**越小越好**。")
    L.append("- **优势距离**：只看素体（原厂配置），把这把枪在每个距离上的 eTTK 跟同类枪的中位数比，"
             "比同类快的距离权重就高。下面所有收益都按这个权重加权，所以近战枪不会被拿去堆远距离属性。")
    L.append("- **交换收益率（ms/点）**：换上某个配件后，优势距离上的加权 eTTK 每多花 1 点预算能缩短多少毫秒。"
             "“免费”指不增加点数也能变快（同价或更便宜的替换）。")
    L.append("- **稳**：压枪水平取弱（35%）、中（60%）、强（85%）三档时都会入选的配件。没有标“稳”的配件，"
             "取不取决于你的压枪水平。")
    L.append("- 模型细节与参数校准见 [ENGINE.md](../../../ENGINE.md)。")
    L.append("")

    # ---------------------------------------------------------------- tier tables
    L.append("## 一、各距离段满配 eTTK 天梯（全自动武器）")
    L.append("")
    autos = [w for w in W if w["cls"] in AUTO]
    hdr = "| 排名 | " + " | ".join(f"{b[0]}（{b[1]}–{b[2] if b[2] < 1000 else '∞'}m）" for b in bands[:4]) + " |"
    L.append(hdr)
    L.append("|" + "---|" * 5)
    cols = []
    for b in bands[:4]:
        ranked = sorted(autos, key=lambda w: _band_ms(w, meta, b))
        cols.append([f"{w['name']} `{_band_ms(w, meta, b):.0f}`" for w in ranked[:12]])
    for i in range(12):
        L.append(f"| {i + 1} | " + " | ".join(c[i] if i < len(c) else "" for c in cols) + " |")
    L.append("")

    # ---------------------------------------------------------------- attachment class value
    L.append("## 二、哪类配件最值：按配件类型汇总的平均收益率")
    L.append("")
    L.append("统计所有枪“从原厂单换一件”的结果，只计入能缩短 eTTK 且需要额外点数的配件。")
    L.append("")
    agg = defaultdict(list)
    for w in autos:
        for s in w["swaps"]:
            if s["kind"] == "buy" and s["yield"]:
                agg[(s["slot_name"], s["type"] or s["name"])].append(s["yield"])
    rows = sorted(((k, mean(v), len(v)) for k, v in agg.items() if len(v) >= 3), key=lambda t: -t[1])
    L.append("| 槽位 | 配件类型 | 平均 ms/点 | 覆盖枪数 |")
    L.append("|---|---|---|---|")
    for (slot, typ), m, n in rows[:25]:
        L.append(f"| {slot} | {typ} | {m:.1f} | {n} |")
    L.append("")

    # ---------------------------------------------------------------- per weapon
    L.append("## 三、单枪：优势距离 · 毕业配装 · 升级顺序")
    L.append("")
    by_cls = defaultdict(list)
    for w in W:
        by_cls[w["cls"]].append(w)
    for c in CLS_ORDER + sorted(set(by_cls) - set(CLS_ORDER)):
        ws = by_cls.get(c)
        if not ws:
            continue
        L.append(f"### {ws[0]['cls_name']}（{len(ws)} 把）")
        L.append("")
        L.append("| 武器 | 优势距离（核心区间） | 原厂 → 满配加权 eTTK | 提升 | 满配点数 |")
        L.append("|---|---|---|---|---|")
        for w in sorted(ws, key=lambda w: w["best"]["score"]):
            pr = w["profile"]
            L.append(f"| [{w['name']}](#{w['key']}) | {pr['best_band']} · {pr['core'][0]}–{pr['core'][1]}m | "
                     f"{w['stock']['score']:.0f} → **{w['best']['score']:.0f}** ms | {w['best']['gain_pct']}% | "
                     f"{w['best']['cost']:.0f}/{w['budget'] - w['reserved']:.0f} |")
        L.append("")
        for w in sorted(ws, key=lambda w: w["best"]["score"]):
            L.extend(_card(w, meta))
    return "\n".join(L) + "\n"


def _card(w: Dict, meta: Dict) -> List[str]:
    pr = w["profile"]
    L = [f'<a id="{w["key"]}"></a>', f"#### {w['name']}", ""]
    share = " · ".join(f"{k} {int(v * 100)}%" for k, v in pr["band_share"].items() if v >= 0.05)
    L.append(f"- **优势距离**：{pr['best_band']}（核心 {pr['core'][0]}–{pr['core'][1]}m，权重分布：{share}）")
    d = meta["distances"]
    pick = [i for i, x in enumerate(d) if x in (10, 20, 30, 50, 75)]
    L.append("- **eTTK 原厂 → 满配**：" + "，".join(
        f"{d[i]}m {w['stock']['curve'][i]}→{w['best']['curve'][i]}ms" for i in pick))
    fx = "、".join(f"{f['name']}（{f['cost']:.0f}点）" for f in w["fixed"])
    if fx:
        L.append(f"- 预留：{fx}")
    L.append("")
    contrib = {c["slot"]: c for c in w["contribution"]}
    L.append("| 槽位 | 满配选择 | 点数 | 贡献（ms） | ms/点 | 稳定性 |")
    L.append("|---|---|---|---|---|---|")
    for it in w["best"]["items"]:
        c = contrib.get(it["slot"])
        tag = "原厂" if it["stock"] else ("稳" if it["stable"] else "看打法")
        L.append(f"| {it['slot_name']} | {it['name']} | {it['cost']:.0f} | {_f(c['ms'], 0) if c else '—'} | "
                 f"{_f(c['per_pt'], 1) if c else '—'} | {tag} |")
    L.append("")
    if w["path"]:
        L.extend(_path_lines(w))
    if len(w.get("mags", [])) > 1:
        L.extend(_mag_lines(w, meta))
    bad = [s for s in w["swaps"] if s["kind"] == "bad" and s["d_cost"] > 0]
    bad.sort(key=lambda s: -s["d_ms"])
    if bad:
        L.append("避坑（加点反而变慢）：" + "、".join(f"{s['name']}（+{s['d_ms']:.0f}ms）" for s in bad[:4]))
        L.append("")
    if w.get("qualitative"):
        L.append("定性配件（模型没有计入，按需取舍）：" + "、".join(w["qualitative"]))
        L.append("")
    return L


def _path_lines(w: Dict) -> List[str]:
    L = ["**未满级升级顺序**（从原厂开始，按收益率从高到低；解锁到哪一步就装到哪一步）：", ""]
    for i, p in enumerate(w["path"], 1):
        y = "免费替换" if p["yield"] is None else f"{p['yield']:.1f} ms/点"
        L.append(f"{i}. {p['slot_name']} → **{p['name']}**（{p['d_cost']:+.0f} 点，快 {p['gain_ms']:.0f} ms，{y}；累计 {p['total_cost']:.0f} 点）")
    L.append("")
    return L


def _mag_lines(w: Dict, meta: Dict) -> List[str]:
    bands = [b[0] for b in meta["bands"] if any(b[0] in m["band_ms"] for m in w["mags"])][:4]
    L = ["**弹匣取舍**（其余配件按满配不变，只换弹匣；各距离段 eTTK，单位 ms）：", "",
         "| 弹匣 | 容量 | 开镜 | 换弹 | " + " | ".join(bands) + " | 说明 |",
         "|---|---|---|---|" + "---|" * len(bands) + "---|"]
    best_by_band = {b: min(m["band_ms"].get(b, 9e9) for m in w["mags"]) for b in bands}
    for m in w["mags"]:
        cells = []
        for b in bands:
            v = m["band_ms"].get(b)
            cells.append("—" if v is None else (f"**{v}**" if v == best_by_band[b] else str(v)))
        note = []
        if m["chosen"]:
            note.append("满配选择")
        if m["stock"]:
            note.append("原厂")
        if m["heavy"]:
            note.append("负面偏大")
        if not m["fits"]:
            note.append("超预算")
        L.append(f"| {m['name']} | {m['mag']} | {m['ads']:.2f}s | {m['reload']:.2f}s | " + " | ".join(cells) +
                 f" | {'、'.join(note) or ''} |")
    L.append("")
    return L
