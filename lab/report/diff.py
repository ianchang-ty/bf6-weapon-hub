"""Patch diff: what changed between two data snapshots, and what that does to the results."""
from __future__ import annotations

import json
import os
from typing import Dict, List

BASE_FIELDS = {"rpm": "射速", "mag": "弹匣", "v0": "初速", "dmg": "伤害曲线", "mult": "部位倍率",
               "reloadTac": "战术换弹", "reloadEmpty": "空仓换弹", "pellets": "弹丸数", "name": "名称"}


def _load(snap: str):
    idx = json.load(open(os.path.join(snap, "index.json"), encoding="utf-8"))
    return idx, {w["key"]: w for w in idx["weapons"]}


def _raw(snap: str, key: str):
    p = os.path.join(snap, "w", f"{key}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def data_diff(old_snap: str, new_snap: str) -> Dict:
    oi, ow = _load(old_snap)
    ni, nw = _load(new_snap)
    out = {"old": {"date": oi["date"], "build": oi["build"]}, "new": {"date": ni["date"], "build": ni["build"]},
           "added": [nw[k]["name"] for k in nw if k not in ow], "removed": [ow[k]["name"] for k in ow if k not in nw],
           "weapons": {}}
    for k in nw:
        if k not in ow:
            continue
        ch = []
        for f, cn in BASE_FIELDS.items():
            if ow[k].get(f) != nw[k].get(f):
                ch.append({"what": cn, "old": ow[k].get(f), "new": nw[k].get(f)})
        ro, rn = _raw(old_snap, k), _raw(new_snap, k)
        tchg = []
        att = []
        if ro and rn:
            for t in sorted(set(ro["t"]) | set(rn["t"])):
                if ro["t"].get(t) != rn["t"].get(t):
                    tchg.append({"key": t, "old": ro["t"].get(t), "new": rn["t"].get(t)})
            oo = {o["id"]: o for s in ro["slots"] for o in s["opts"]}
            no = {o["id"]: o for s in rn["slots"] for o in s["opts"]}
            for i in no:
                cn = (no[i].get("cn") or i).strip()
                if i not in oo:
                    att.append({"name": cn, "change": "新增", "cost": no[i]["cost"]})
                    continue
                if oo[i]["cost"] != no[i]["cost"]:
                    att.append({"name": cn, "change": "点数", "old": oo[i]["cost"], "new": no[i]["cost"]})
                mo, mn = ro["mods"].get(i), rn["mods"].get(i)
                if mo != mn:
                    att.append({"name": cn, "change": "效果", "old": mo, "new": mn})
            for i in oo:
                if i not in no:
                    att.append({"name": (oo[i].get("cn") or i).strip(), "change": "移除"})
            if ro.get("default_build") != rn.get("default_build"):
                att.append({"name": "原厂配置", "change": "调整"})
        if ch or tchg or att:
            out["weapons"][k] = {"name": nw[k]["name"], "cls": nw[k].get("cls"), "base": ch, "raw": tchg, "attachments": att}
    return out


def result_diff(old_res: Dict, new_res: Dict) -> List[Dict]:
    o = {w["key"]: w for w in old_res["weapons"]}
    rows = []
    for w in new_res["weapons"]:
        p = o.get(w["key"])
        if not p:
            continue
        oi = {i["slot"]: i["name"] for i in p["best"]["items"]}
        ni = {i["slot"]: i["name"] for i in w["best"]["items"]}
        swaps = []
        names = {i["slot"]: i["slot_name"] for i in p["best"]["items"] + w["best"]["items"]}
        for s in sorted(set(oi) | set(ni)):
            if oi.get(s) != ni.get(s):
                swaps.append(f"{names.get(s, s)}：{oi.get(s, '空')} → {ni.get(s, '空')}")
        rows.append({
            "key": w["key"], "name": w["name"], "cls_name": w["cls_name"],
            "stock_old": p["stock"]["score"], "stock_new": w["stock"]["score"],
            "best_old": p["best"]["score"], "best_new": w["best"]["score"],
            "d_best_pct": round(100 * (w["best"]["score"] - p["best"]["score"]) / p["best"]["score"], 1),
            "band_old": p["profile"]["best_band"], "band_new": w["profile"]["best_band"],
            "build_changes": swaps,
        })
    return rows


def _short(v, n=90):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 1] + "…"


MOD_CN = {
    "Recoil.Zoomed.RecoilAmountMultiplierExponent": "开镜后坐量档",
    "Recoil.Unzoomed.RecoilAmountMultiplierExponent": "腰射后坐量档",
    "Recoil.Zoomed.RecoilDirectionVariationMultiplierExponent": "开镜后坐随机档",
    "Recoil.Unzoomed.RecoilDirectionVariationMultiplierExponent": "腰射后坐随机档",
    "DispersionBehavior.Zoomed.Stationary.IncreasePerShot": "开镜散布增长",
    "DispersionBehavior.Unzoomed.Stationary.IncreasePerShot": "腰射散布增长",
    "WeaponZoomTransitionIndex": "开镜速度档",
    "MovingZoomedMinAnglesArrayIndex": "移动开镜散布档",
    "UnzoomedMinAnglesArrayIndex": "腰射散布档",
    "WeaponZoomedMoveSpeedMultiplierIndex": "开镜移速档",
    "SprintSettingsIndex": "冲刺后开火档",
    "WeaponDeployTimeIndex": "切枪速度档",
    "Shot.InitialSpeed.z": "初速",
    "Ammo.MagazineCapacity": "弹匣容量",
    "sway": "晃动",
    "Shot.DamageProtectionMultiplierIndex": "爆头倍率档",
    "Shot.DamagePenetrationMultiplierIndex": "穿透档",
    "ReloadInfoArray[0].ReloadTimeBulletsLeft": "战术换弹",
    "ReloadInfoArray[1].ReloadTime": "空仓换弹",
    "CanFireWhileSprinting": "冲刺射击",
}


def _mod_items(mods):
    out, seen = [], set()
    for key, op, val, cond in mods or []:
        if key == "sway":
            if ("sway", cond) in seen:
                continue
            seen.add(("sway", cond))
        name = MOD_CN.get(key)
        if isinstance(val, float):
            val = round(val, 3)
        if op == "+档" and isinstance(val, (int, float)):
            t = f"{name or key}{val:+}"
        else:
            t = f"{name or key}{op if op != '=' else '='}{val}"
        out.append((name is not None, t + (f"（{cond}）" if cond else "")))
    return out


def _mods_delta(old, new) -> str:
    o, n = _mod_items(old), _mod_items(new)
    os_, ns = {t for _, t in o}, {t for _, t in n}

    def fmt(items):
        known = [t for k, t in items if k]
        other = [t for k, t in items if not k]
        s = "、".join(known)
        if other:
            s += ("、" if s else "") + f"另 {len(other)} 项底层细节"
        return s

    add = [(k, t) for k, t in n if t not in os_]
    rem = [(k, t) for k, t in o if t not in ns]
    parts = []
    if add:
        parts.append("新增 " + fmt(add))
    if rem:
        parts.append("去掉 " + fmt(rem))
    return "；".join(parts) or "细节顺序调整"


def _mods_text(mods) -> str:
    if not mods:
        return "无"
    parts, seen = [], set()
    for key, op, val, cond in mods:
        name = MOD_CN.get(key, key)
        if key == "sway":
            if "sway" in seen:
                continue
            seen.add("sway")
        if isinstance(val, float):
            val = round(val, 3)
        if op == "+档":
            t = f"{name}{val:+}" if isinstance(val, (int, float)) else f"{name}{val}"
        elif op in ("×", "÷"):
            t = f"{name}{op}{val}"
        elif op == "=":
            t = f"{name}={val}"
        else:
            t = f"{name}{op}{val}"
        parts.append(t + (f"（{cond}）" if cond else ""))
    return "、".join(parts)


def render(dd: Dict, rd: List[Dict], title: str, cfg: Dict = None) -> str:
    pages = ((cfg or {}).get("pages_url") or "").rstrip("/")
    L = [f"# {title} · 版本差异报告（{dd['old']['date']} → {dd['new']['date']}）", ""]
    if pages:
        L.append(f"> 🌐 **快速跳转**：**[打开最新在线宽屏配装大厅]({pages}/hall.html)** ｜ "
                 f"**[打开手机端速查版]({pages}/)** ｜ [本期完整收益率报告](./YIELD_REPORT.md) ｜ "
                 f"[历史版本归档](../README.md) ｜ [返回仓库首页](../../../../README.md)")
        L.append(">")
    L.append(f"> 构建 `{dd['old']['build']}` → `{dd['new']['build']}`。eTTK 越小越快；**Δ 为负代表增强，Δ 为正代表变慢/削弱**。")
    L.append("")
    moved = [r for r in rd if abs(r["d_best_pct"]) >= 0.5 or r["band_old"] != r["band_new"]]
    L.append("## 一、实战影响：谁变强、谁变弱、毕业配装变没变")
    L.append("")
    L.append("仅列出满配加权 eTTK 变化超过 `0.5%` 或优势距离改变的武器（分数不变的同效配件平替不计入）。")
    L.append("")
    if not moved:
        L.append("本次更新没有让任何武器的满配 eTTK 变化超过 1%，毕业配装和优势距离也都没变。")
    else:
        L.append("| 武器 | 枪种 | 满配加权 eTTK | Δ | 优势距离 | 毕业配装变化 |")
        L.append("|---|---|---|---|---|---|")
        for r in sorted(moved, key=lambda r: r["d_best_pct"]):
            band = r["band_new"] if r["band_old"] == r["band_new"] else f"{r['band_old']} → {r['band_new']}"
            L.append(f"| {r['name']} | {r['cls_name']} | {r['best_old']:.0f} → {r['best_new']:.0f} | "
                     f"{r['d_best_pct']:+.1f}% | {band} | {'；'.join(r['build_changes']) or '—'} |")
    L.append("")
    L.append("## 二、数据层：解包数值变动")
    L.append("")
    if dd["added"] or dd["removed"]:
        L.append(f"- 新增武器：{'、'.join(dd['added']) or '无'}；移除：{'、'.join(dd['removed']) or '无'}")
        L.append("")
    if not dd["weapons"]:
        L.append("没有检测到数值变动。")
    # changes shared by many weapons (e.g. a new optic for everyone) are summarised once
    from collections import Counter
    cnt = Counter((a["name"], a["change"]) for w in dd["weapons"].values() for a in w["attachments"]
                  if a["change"] in ("新增", "移除"))
    common = {k for k, n in cnt.items() if n >= 5}
    if common:
        L.append("- **全局共性变动**：" + "；".join(f"{c}配件「{n}」（覆盖 {cnt[(n, c)]} 把枪）" for n, c in sorted(common)))
        L.append("")
    detail_lines: List[str] = []
    changed_count = 0
    for k, w in dd["weapons"].items():
        atts = [a for a in w["attachments"] if (a["name"], a["change"]) not in common]
        if not (w["base"] or w["raw"] or atts):
            continue
        changed_count += 1
        w = dict(w, attachments=atts)
        detail_lines.append(f"### {w['name']}")
        detail_lines.append("")
        for c in w["base"]:
            detail_lines.append(f"- 素体·{c['what']}：`{_short(c['old'])}` → `{_short(c['new'])}`")
        if w["raw"]:
            shown = w["raw"][:8]
            for t in shown:
                detail_lines.append(f"- 底层参数 `{MOD_CN.get(t['key'], t['key'])}`：`{_short(t['old'], 40)}` → `{_short(t['new'], 40)}`")
            if len(w["raw"]) > len(shown):
                detail_lines.append(f"- ……另有 {len(w['raw']) - len(shown)} 项底层参数变动")
        for a in w["attachments"][:12]:
            if a["change"] in ("点数",):
                detail_lines.append(f"- 配件·{a['name']}：点数 {a['old']} → {a['new']}")
            elif a["change"] == "效果":
                detail_lines.append(f"- 配件·{a['name']}：{_mods_delta(a['old'], a['new'])}")
            else:
                detail_lines.append(f"- 配件·{a['name']}：{a['change']}")
        if len(w["attachments"]) > 12:
            detail_lines.append(f"- ……另有 {len(w['attachments']) - 12} 项配件变动")
        detail_lines.append("")
    if detail_lines:
        L.append("<details>")
        L.append(f"<summary>🔍 <b>展开查看逐把武器的底层解包参数与配件词条变动明细（共 {changed_count} 把武器）</b></summary>")
        L.append("")
        L.extend(detail_lines)
        L.append("</details>")
        L.append("")
    return "\n".join(L) + "\n"
