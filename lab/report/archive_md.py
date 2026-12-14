"""Iterative version archive index: docs/reports/<game>/README.md.

Newest snapshot is expanded at the top with key changes and direct links to the
live Web Hall, Markdown report, and patch diff.  Every older snapshot is
automatically folded inside <details> so the archive stays clean across updates.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List

from . import diff as diff_mod


def render(game: str, yield_dir: str, reports_root: str, cfg: Dict) -> str:
    files = sorted(
        f for f in os.listdir(yield_dir)
        if f.endswith(".json") and "_skill" not in f and "_lv" not in f
    ) if os.path.isdir(yield_dir) else []
    builds = [f[:-5] for f in files]
    builds.reverse()  # newest first

    title = cfg.get("title", game)
    pages = (cfg.get("pages_url") or "").rstrip("/")
    repo = (cfg.get("repo_url") or "").rstrip("/")

    L: List[str] = [f"# {title} · 版本迭代记录与历史归档", ""]
    if pages:
        L.append(f"> 🌐 **在线直达**：**[打开最新宽屏配装与策略大厅]({pages}/hall.html)** ｜ "
                 f"**[打开手机端单手速查 PWA]({pages}/)**"
                 + (f" ｜ **[下载离线客户端（Releases）]({repo}/releases/latest)**" if repo else "")
                 + " ｜ [返回仓库首页](../../../README.md)")
        L.append("")
    L.append("本目录采用**迭代式归档**：最新版本在上方完整展开，历史版本自动折叠收纳（每次运行 `python -m lab update` 自动刷新）。")
    L.append("")

    loaded: Dict[str, Dict] = {}
    for b in builds:
        with open(os.path.join(yield_dir, f"{b}.json"), encoding="utf-8") as f:
            loaded[b] = json.load(f)

    for idx, b in enumerate(builds):
        res = loaded[b]
        meta = res["meta"]
        is_latest = idx == 0
        prev_b = builds[idx + 1] if idx + 1 < len(builds) else None
        has_diff = os.path.exists(os.path.join(reports_root, b, "PATCH_DIFF.md"))

        links = []
        if pages:
            hall_url = f"{pages}/hall.html" if is_latest else f"{pages}/archive/{b}/hall.html"
            links.append(f"🌐 **[在线打开该版网页大厅]({hall_url})**")
        links.append(f"📊 [配件交换收益率报告](./{b}/YIELD_REPORT.md)")
        if has_diff:
            links.append(f"🔄 [与上一版差异报告](./{b}/PATCH_DIFF.md)")

        moved_summary = []
        if prev_b and prev_b in loaded:
            rd = diff_mod.result_diff(loaded[prev_b], res)
            buffs = [r for r in sorted(rd, key=lambda x: x["d_best_pct"]) if r["d_best_pct"] <= -1.0]
            nerfs = [r for r in sorted(rd, key=lambda x: -x["d_best_pct"]) if r["d_best_pct"] >= 1.0]
            if buffs:
                moved_summary.append(("增强", "、".join(f"**{r['name']}**（`{r['d_best_pct']:+.1f}%`）" for r in buffs[:5])))
            if nerfs:
                moved_summary.append(("变慢/削弱", "、".join(f"**{r['name']}**（`{r['d_best_pct']:+.1f}%`）" for r in nerfs[:6])))

        if is_latest:
            L.append(f"## 🟢 当前最新版本：`{meta['date']}`（构建 `{b}`）")
            L.append("")
            L.append("- **入口**：" + " ｜ ".join(links))
            L.append(f"- **覆盖范围**：共 **{len(res['weapons'])} 把**可改装武器，全端（网页大厅 / 手机 PWA & APK / Windows `.exe`）均已同步至此版本。")
            for label, body in moved_summary:
                L.append(f"- **{label}**：{body}")
            L.append("")
        else:
            if idx == 1:
                L.append("## 📦 历史版本归档（点击展开）")
                L.append("")
            L.append("<details>")
            L.append(f"<summary><b>历史版本：{meta['date']}</b>（构建 <code>{b}</code> · {len(res['weapons'])} 把武器）— 点击展开入口与摘要</summary>")
            L.append("")
            L.append("- **归档入口**：" + " ｜ ".join(links))
            for label, body in moved_summary:
                L.append(f"- **{label}**：{body}")
            L.append("")
            L.append("</details>")
            L.append("")

    return "\n".join(L) + "\n"
