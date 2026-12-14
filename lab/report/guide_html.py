"""Landing / guide page for the hall: build logic + how to use it (Chinese).

Everything marked 数据 is computed from the analysed snapshot, so the page stays
correct after every game update.  Items marked 经验 are general shooter tactics.
"""
from __future__ import annotations

import html
from typing import Dict, List

PALETTE = {
    "下挂": "#2563eb", "弹匣": "#16a34a", "枪管": "#d97706", "枪口": "#7c3aed", "弹药": "#0891b2",
    "上导轨": "#db2777", "右导轨": "#e11d48", "左导轨": "#9333ea", "人体工学": "#65a30d",
    "副瞄具": "#0d9488", "瞄具（预留）": "#94a3b8",
}

TERRAIN = {
    "ar": ("街区、半开阔地、据点外围与掩体之间的中距离通道", "进退都能打：先占掩体，在核心区间内开火，打完就换位置",
           "在室内和冲锋枪、霰弹枪贴脸硬拼；隔着开阔地和狙击手对枪"),
    "carbine": ("建筑群边缘、楼梯口、巷战推进路线", "比步枪更灵活：跟着队伍推进，抢先手，近中距离都能接",
                "长视野的开阔地"),
    "smg": ("室内、隧道、窄巷、据点内部", "绕侧翼、抢先手，用移动换角度；交火后立刻换位",
            "超过 40 m 的开阔地；在长直道上和步枪、机枪对枪"),
    "lmg": ("走廊或长街的尽头、防守据点、窗口和高台", "提前架好两脚架压住通道，把交战拉长到对方弹匣打空",
            "频繁转移和冲点；被侧翼贴近"),
    "dmr": ("中远距离的高点、二线侧翼", "稳定点射，在对方的有效射程外压制",
            "近距离硬拼：射手步枪没有腰射优势"),
    "sniper": ("制高点、远距离观察位、侧翼远端", "按甜区距离选位置（见单枪的 eTTK 曲线），每打几枪就换位",
               "长时间趴在同一个点；中近距离和全自动武器对枪"),
    "shotgun": ("室内、门口、拐角、楼梯", "伏击和贴脸：守住对方必经的门口", "任何开阔地带"),
    "sidearm": ("主武器换弹的空档、近身补枪", "主武器打空、来不及换弹时切出来补枪", "当成主武器用"),
}


def _e(s) -> str:
    return html.escape(str(s))


def _pct(a, b) -> str:
    return f"{100 * a / b:.0f}%" if b else "—"


def _alloc_rows(alloc: List[Dict]) -> str:
    rows = []
    for a in alloc:
        bud = a["budget"] or 100
        segs = [("瞄具（预留）", a["reserved"])] + list(a["parts"])
        bar = "".join(
            f'<i style="width:{100 * v / bud:.2f}%;background:{PALETTE.get(k, "#64748b")}" title="{_e(k)} {v:.0f} 点"></i>'
            for k, v in segs if v > 0.4)
        top = "、".join(f"{_e(k)} {v:.0f}" for k, v in a["parts"][:3])
        rows.append(f'<div class="alloc-row"><div class="alloc-name">{_e(a["cls_name"])}<small>{a["n"]} 把 · 预算 {bud:.0f}</small></div>'
                    f'<div class="alloc-bar">{bar}</div><div class="alloc-top num">{top}'
                    + (f'<small>平均剩 {a["unused"]:.0f} 点</small>' if a["unused"] >= 3 else "") + "</div></div>")
    legend = "".join(f'<span><i style="background:{c}"></i>{_e(k)}</span>' for k, c in PALETTE.items())
    return f'<div class="alloc">{"".join(rows)}</div><div class="alloc-legend">{legend}</div>'


def _patch_card(patch: Dict) -> str:
    if not patch:
        return ""
    moved = patch.get("moved", [])
    buffs = [r for r in moved if r["d_best_pct"] <= -0.5]
    nerfs = [r for r in sorted(moved, key=lambda x: -x["d_best_pct"]) if r["d_best_pct"] >= 0.5]
    chips = []
    for r in buffs[:4]:
        chips.append(f'<span class="tag good">▲ {_e(r["name"])} {r["d_best_pct"]:+.1f}%</span>')
    for r in nerfs[:5]:
        chips.append(f'<span class="tag bad">▼ {_e(r["name"])} {r["d_best_pct"]:+.1f}%</span>')
    rows = "".join(
        f'<tr><td><b>{_e(r["name"])}</b></td><td>{_e(r["cls_name"])}</td>'
        f'<td class="r num">{r["best_old"]:.0f} → {r["best_new"]:.0f} ms</td>'
        f'<td class="r num" style="color:var({"--good" if r["d_best_pct"] < 0 else "--bad"})">{r["d_best_pct"]:+.1f}%</td>'
        f'<td>{_e("；".join(r["build_changes"]) or "配装不变")}</td></tr>'
        for r in sorted(moved, key=lambda x: x["d_best_pct"])
    )
    table_part = (
        f'<details class="fold"><summary>展开查看本次平衡变动完整明细表（共 {len(moved)} 把武器受影响）</summary>'
        f'<div class="scroll"><table class="tbl"><thead><tr><th>武器</th><th>枪种</th><th class="r">满配 eTTK</th><th class="r">变化</th><th>毕业配装变化</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div></details>'
    ) if moved else '<p class="note">本次更新未引起任何武器满配 eTTK 超过 0.5% 的波动。</p>'
    common = "；".join(_e(x) for x in patch.get("common", []))
    common_html = f'<p class="note">全局配件变动：{common}</p>' if common else ""
    return f"""
  <div class="card">
    <h3>🔄 本次版本迭代重点（{_e(patch['old_date'])} → {_e(patch['new_date'])}） <span class="tag accent">自动对比</span></h3>
    <p>对比上一版解包数据（<code>{_e(patch['old_build'])}</code> → <code>{_e(patch['new_build'])}</code>，eTTK 负值代表变快/增强，正值代表变慢/削弱）：</p>
    <div class="chips" style="margin-bottom:8px">{''.join(chips) or '<span class="chip">主力梯队数值平稳</span>'}</div>
    {common_html}
    {table_part}
  </div>"""


def render(I: Dict, meta: Dict, cfg: Dict, patch: Dict = None) -> str:
    T = I["types"]
    dim = I["dim"]
    mg = I["mags"]
    F = I["facts"]
    fire = {f["cls"]: f for f in I["fire"]}
    title = cfg.get("title", meta.get("game", ""))
    auto_fire = [f for f in I["fire"] if f["cls"] in ("ar", "carbine", "smg", "lmg")]
    hip_m = max((f["hip_max"] for f in auto_fire), default=0)
    tap_from = sorted({f["tap_from"] for f in auto_fire if f["tap_from"]})
    tap_iv = sorted({f["tap_iv"] for f in auto_fire if f["tap_iv"]})

    top_rows = "".join(
        f'<tr><td>{_e(k[0])}</td><td><b>{_e(k[1])}</b></td><td class="r num">{v:.1f}</td><td class="r num">{n}</td></tr>'
        for k, v, n in T["top"])
    worst = "、".join(f"{_e(k[1])}（{_e(k[0])}，平均 +{v:.0f} ms）" for k, v, n in T["worst"][:4])
    free = "、".join(f"{_e(k[1])}（{_e(k[0])}，{n} 次）" for k, n in T["free"][:4])

    rules = []
    for r in I["rules"]:
        tr = TERRAIN.get(r["cls"], ("—", "—", "—"))
        f = fire.get(r["cls"], {})
        style = []
        if f.get("hip_share"):
            style.append(f"{f['hip_max']} m 内腰射")
        if f.get("tap_from") and (r["core"][1] is None or f["tap_from"] <= r["core"][1]):
            style.append(f"{f['tap_from']} m 起点射（间隔约 {f['tap_iv']:.2f}s）")
        if not style:
            style.append("开镜单发")
        core = f"{r['core'][0]}–{r['core'][1]} m" if r["core"][0] is not None else "—"
        common = "、".join(f"{_e(sn)}·{_e(t)}" for sn, t, k in r["common"][:3]) or "—"
        rules.append(
            f'<tr><td><a href="#hall" data-cls="{r["cls"]}" class="lnk"><b>{_e(r["cls_name"])}</b></a><small class="note">{"、".join(map(_e, r["top"]))}</small></td>'
            f'<td class="num">{core}</td><td>{_e(tr[0])}</td><td>{_e(tr[1])}<small class="note">数据：{"；".join(style)}</small></td>'
            f'<td>{common}</td><td class="muted">{_e(tr[2])}</td></tr>')

    def ratio(a, b):
        return f"{F[a] / F[b]:.0f}×" if F.get(a) and F.get(b) else "—"

    def chg(a, b):
        return f"{100 * (F[a] / F[b] - 1):+.0f}%" if F.get(a) and F.get(b) else "—"

    facts_block = ""
    if F:
        facts_block = f"""
      <div class="facts">
        <div class="fact"><span>开镜 · 站定</span><b class="num">{F.get('ads_stand', 0):.2f}°</b><em>基准</em></div>
        <div class="fact warn"><span>开镜 · 移动</span><b class="num">{F.get('ads_move', 0):.2f}°</b><em>{ratio('ads_move', 'ads_stand')}</em></div>
        <div class="fact bad"><span>开镜 · 跳跃/冲刺</span><b class="num">{F.get('ads_jump', 0):.2f}°</b><em>{ratio('ads_jump', 'ads_stand')}</em></div>
        <div class="fact"><span>腰射 · 站定</span><b class="num">{F.get('hip_stand', 0):.2f}°</b><em>基准</em></div>
        <div class="fact warn"><span>腰射 · 移动</span><b class="num">{F.get('hip_move', 0):.2f}°</b><em>{chg('hip_move', 'hip_stand')}</em></div>
        <div class="fact bad"><span>腰射 · 跳跃</span><b class="num">{F.get('hip_jump', 0):.2f}°</b><em>{chg('hip_jump', 'hip_stand')}</em></div>
        <div class="fact good"><span>腰射 · 蹲</span><b class="num">{F.get('hip_crouch', 0):.2f}°</b><em>{chg('hip_crouch', 'hip_stand')}</em></div>
        <div class="fact good"><span>腰射 · 趴</span><b class="num">{F.get('hip_prone', 0):.2f}°</b><em>{chg('hip_prone', 'hip_stand')}</em></div>
      </div>
      <p class="note">全自动武器最小散布角的中位数，取自游戏解包数据。角度越小越准；倍数和百分比是相对“站定”的变化。</p>"""

    dim_txt = (f"只做免费替换就能拿到全部提升的 <b>{dim.get('0', 0)}%</b>；多花的点数用掉 1/4 时达到 <b>{dim.get('25', 0)}%</b>，"
               f"用掉一半时 <b>{dim.get('50', 0)}%</b>，用掉 3/4 时 <b>{dim.get('75', 0)}%</b>。") if dim else ""

    # data-driven allocation sentences (so the page stays right for other games / patches)
    A = {a["cls"]: a for a in I["alloc"]}
    pts = lambda a, slot: dict(a["parts"]).get(slot, 0.0)
    autos = [A[c] for c in ("ar", "carbine", "smg", "lmg") if c in A]
    alloc_lines = []
    if autos:
        lo = min(pts(a, "下挂") for a in autos)
        hi = max(pts(a, "下挂") for a in autos)
        if hi > 0:
            alloc_lines.append(f"<li><b>下挂是第一大头</b>：全自动武器平均会在下挂上花 {lo:.0f}–{hi:.0f} 点。握把直接决定后坐和开镜手感，是中距离击杀快慢的关键。</li>")
    mag_rank = sorted(I["alloc"], key=lambda a: -pts(a, "弹匣"))
    if mag_rank and pts(mag_rank[0], "弹匣") > 0:
        top2 = "和".join(_e(a["cls_name"]) for a in mag_rank[:2])
        alloc_lines.append(f"<li><b>弹匣是第二大头</b>：中远距离按持续交战算（一个弹匣要打不止一个人），所以大弹匣通常值得。{top2}在弹匣上花得最多。</li>")
    if T["top"]:
        k, v, n = T["top"][0]
        alloc_lines.append(f"<li><b>单价收益最高的是{_e(k[0])}·{_e(k[1])}</b>（平均 {v:.1f} ms/点）；制退器大多可以同价替换原厂件。</li>")
    if "lmg" in A and pts(A["lmg"], "右导轨") + pts(A["lmg"], "上导轨") >= 10:
        alloc_lines.append("<li><b>机枪多花在激光上</b>：机枪原厂腰射差，激光能把近距离腰射拉回来。</li>")
    sn = A.get("sniper")
    if sn and sn["unused"] >= 8:
        alloc_lines.append(f"<li><b>狙击枪用不完点数</b>（平均剩 {sn['unused']:.0f} 点）：最该买的是开镜状态下拉栓、不掉镜的枪栓；剩下的点数花了也基本不提速。</li>")
    gains = sorted(g for g in I.get("gains", []))
    gain_txt = f"{gains[len(gains) // 4]:.0f}–{gains[3 * len(gains) // 4]:.0f}%" if len(gains) >= 4 else "一两成"

    return f"""
<section class="intro" id="intro" aria-label="配枪逻辑与使用指南">
  <div class="hero">
    <div>
      <p class="eyebrow">{_e(title)} · 数据 {_e(meta['date'])}</p>
      <h1>先懂逻辑，再抄配装</h1>
      <p class="lead">这里的每一条配装都按同一个标准算出来：<b>在这把枪最擅长的距离上，击杀一个人能快多少毫秒</b>。先花两分钟看完配枪逻辑和使用策略，再进大厅按枪查询。</p>
      <div class="hero-actions">
        <a class="btn primary" href="#hall" data-go="hall">进入配装大厅 →</a>
        <a class="btn" href="#logic">配枪逻辑</a><a class="btn" href="#tactics">使用方法与策略</a>
        <label class="skip"><input type="checkbox" id="skipIntro"> 下次直接进入大厅</label>
      </div>
    </div>
    <ol class="flow">
      <li><b>素体定距离</b><span>伤害衰减和后坐的底子决定一把枪适合打多远，大部分配件改变不了这一点</span></li>
      <li><b>按距离算毫秒</b><span>开镜、弹道、脱靶、换弹都折算成击杀时间，只在优势距离上加权</span></li>
      <li><b>预算里求最优</b><span>满预算求最快组合；没满级时，按“每点快多少毫秒”排出升级顺序</span></li>
    </ol>
  </div>
{_patch_card(patch)}
  <h2 class="sec" id="logic">一、配枪逻辑</h2>

  <div class="card">
    <h3>1. 点数怎么分配 <span class="tag accent">数据</span></h3>
    <p>下面是各枪种满配方案的平均点数分布。灰色是预留给瞄具的点数（瞄具按个人习惯选，不参与计算）。</p>
    {_alloc_rows(I['alloc'])}
    <ul class="rules">
      {''.join(alloc_lines)}
    </ul>
  </div>

  <div class="card">
    <h3>2. 哪些配件交换收益最好 <span class="tag accent">数据</span></h3>
    <div class="grid2">
      <div class="scroll"><table class="tbl"><thead><tr><th>槽位</th><th>配件类型</th><th class="r">平均 ms/点</th><th class="r">覆盖枪数</th></tr></thead><tbody>{top_rows}</tbody></table>
      <p class="note">统计全部全自动武器“从原厂只换这一件”的结果，只计入能变快、且要额外花点数的配件。</p></div>
      <div class="stack">
        <div class="callout good"><b>先拿免费的</b>：{T['n_auto']} 把全自动武器里，有 {T['has_free']} 把（{_pct(T['has_free'], T['n_auto'])}）不加点就能变快。最常见的是：{free or '—'}。</div>
        <div class="callout bad"><b>常见的坑</b>：{worst or '—'}。这些配件会拖慢开镜、降低初速或增加后坐。消音器只在需要隐藏开火标记时才值得考虑。</div>
        <div class="callout"><b>边际递减</b>：{dim_txt} 也就是说，前一半点数最值钱，没满级时不用急着凑满。</div>
      </div>
    </div>
  </div>

  <div class="card">
    <h3>3. 你可能还没考虑到的 <span class="tag warn">潜在需求</span></h3>
    <div class="grid3">
      <div class="mini-card"><b>弹匣看打法</b><p>{mg['n']} 把全自动武器里，{mg['bigger']} 把的满配选了比原厂更大的弹匣；但在 0–15 m，{mg['compact_close']} 把都是最小的弹匣最快。打近战图、喜欢快速转点，就在大厅的“弹匣取舍”表里选小弹匣。</p></div>
      <div class="mini-card"><b>压枪水平会改变答案</b><p>满配里只有 {I['stab']['stable_pct']}% 的非原厂配件标“稳”（压枪弱、中、强都会选）。压枪弱优先选“稳”的握把；压枪强可以把点数换成机动类配件。</p></div>
      <div class="mini-card"><b>按地图切换配装</b><p>每把枪都提供“近战机动 / 中距控枪 / 远距架点”三套配装。大地图选中距或远距方案，城镇和室内图选近战方案，不要一套配装打所有图。</p></div>
      <div class="mini-card"><b>瞄具单独选</b><p>经验上，35 m 以内用 1–2 倍镜，60 m 以上用 3 倍以上。倍率越高晃动越大，远距离会更明显。</p></div>
      <div class="mini-card"><b>版本更新先看差异</b><p>每次更新后先看版本差异报告，里面会列出哪些枪变强、哪些变弱。被削的枪，换枪往往比换配件更有效。</p></div>
      <div class="mini-card"><b>模型的边界</b><p>只算上胸、不算爆头和穿透；测距仪、防眩光这类定性配件不计分。结果适合用来比较相对强弱，不是逐毫秒的实测值。</p></div>
    </div>
  </div>

  <h2 class="sec" id="tactics">二、理想使用方法与策略</h2>

  <div class="card">
    <h3>1. 这个大厅怎么用</h3>
    <ol class="howto">
      <li><b>选枪种</b>，先看列表里的排名和每把枪的优势距离。距离要和你常玩的地图、打法对得上。</li>
      <li><b>看 eTTK 曲线</b>：阴影最高的位置就是这把枪该交火的距离，曲线明显高于同类中位数的距离要尽量避开。</li>
      <li><b>抄毕业配装</b>：满级直接照抄；没满级就按“升级顺序”一步步来，先做免费替换。</li>
      <li><b>按打法微调</b>：用“近战机动 / 中距控枪 / 远距架点”切换配装，再看“弹匣取舍”表决定要不要换大弹匣。</li>
      <li><b>每次更新后重看</b>：数据和配装会跟着版本变。</li>
    </ol>
  </div>

  <div class="card">
    <h3>2. 按枪种选地形与站位 <span class="tag accent">数据</span> <span class="tag muted">经验</span></h3>
    <div class="scroll"><table class="tbl terrain"><thead><tr><th>枪种 · 代表枪</th><th>核心距离</th><th>优先地形</th><th>打法</th><th>常见满配</th><th>避免</th></tr></thead><tbody>{''.join(rules)}</tbody></table></div>
    <p class="note">核心距离、射击方式和常见满配来自模型数据；地形和打法建议是通用经验。点击枪种名会跳到大厅并筛选。</p>
  </div>

  <div class="card">
    <h3>3. 纯腰射、跳着打，还是开镜？ <span class="tag accent">数据</span></h3>
    {facts_block}
    <div class="grid3">
      <div class="mini-card good"><b>0–{hip_m or 10} m：腰射 + 横移</b><p>模型里，所有全自动武器在 {hip_m or 10} m 以内都是腰射比开镜更快（省掉开镜时间，配激光更明显）。模型只在 {_e(int(meta.get('combat', {}).get('hip_max_m', 12)))} m 内考虑腰射。蹲下能让腰射散布缩小约 1/4。</p></div>
      <div class="mini-card warn"><b>10–40 m：站定或蹲下开镜</b><p>开镜时移动会让散布扩大到站定时的约 {ratio('ads_move', 'ads_stand')}。要开火就先停步，或者只在掩体之间小步横移。</p></div>
      <div class="mini-card bad"><b>不要跳着打</b><p>跳跃时开镜散布约为站定的 {ratio('ads_jump', 'ads_stand')}，腰射散布也会增加 {chg('hip_jump', 'hip_stand')}。跳只用来翻越障碍、脱离对方准星，落地站稳后再开火。</p></div>
    </div>
  </div>

  <div class="card">
    <h3>4. 射击节奏：什么时候连射，什么时候点射 <span class="tag accent">数据</span></h3>
    <p>模型会在全速连射和几档控速点射之间取最快的那种。结果是：全自动武器在 <b>{'、'.join(f'{x} m' for x in tap_from) or '—'}</b> 起改用点射更快，每发间隔约 <b>{'、'.join(f'{x:.2f}s' for x in tap_iv) or '—'}</b>（也就是每秒 4–6 发）。近距离则一直连射。</p>
    <ul class="rules">
      <li>远距离点射是在用射速换命中：后坐有时间回正，散布也会恢复。</li>
      <li>射手步枪不要按满射速连点，留出回正时间反而更快打死人。</li>
      <li>机枪架起两脚架后可以多连射几发再停（经验）。</li>
    </ul>
  </div>

  <div class="card">
    <h3>5. 交战决策 <span class="tag muted">经验</span> <span class="tag accent">数据</span></h3>
    <div class="grid2">
      <ul class="rules">
        <li><b>只在核心距离里开第一枪</b>：太远就绕近，太近就拉开，把交火拖回自己的优势距离。</li>
        <li><b>先手比配件更值钱</b>：满配一般只比原厂快 {gain_txt}，而晚开火 200 ms 足以抵消掉这部分优势。提前瞄好对方会出现的位置。</li>
        <li><b>打完一个先找掩体再换弹</b>：模型按中远距离一个弹匣打 2–3 个人来算，交火间隙及时换弹，不要等打空。</li>
      </ul>
      <ul class="rules">
        <li><b>注意第三方</b>：刚赢下一场交火时血量和弹药都不满，先撤到掩体后面。</li>
        <li><b>压枪弱就多点射、选“稳”的配件</b>；压枪强可以多连射，把点数换成机动。</li>
        <li><b>手柄玩家</b>：近距离有辅助瞄准时相当于压枪更强，可以用 <code>--skill 0.85</code> 重新算一份配装来对比（命令见 ENGINE.md）。</li>
      </ul>
    </div>
  </div>
</section>
"""
