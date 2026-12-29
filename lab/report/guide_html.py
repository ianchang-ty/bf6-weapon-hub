"""Progressive-disclosure Bento guide view for the web hall (Chinese).

Presents core data conclusions on a compact single-screen Bento grid; details are
accessed via 180ms hover popovers, symmetric 3D card flips, weapon/class jump pills,
and right slide-over detail drawers.
"""
from __future__ import annotations

import html
from typing import Dict, List, Tuple

PALETTE = {
    "下挂": "#3b82f6",
    "弹匣": "#10b981",
    "枪管": "#f59e0b",
    "枪口": "#8b5cf6",
    "弹药": "#06b6d4",
    "上导轨": "#ec4899",
    "右导轨": "#f43f5e",
    "左导轨": "#a855f7",
    "人体工学": "#84cc16",
    "副瞄具": "#14b8a6",
    "瞄具（预留）": "#64748b",
}

TERRAIN = {
    "ar": ("街区掩体带、据点外围中距通道", "依托掩体在核心区间接敌，打完换位", "室内贴脸拼冲锋/霰弹，或开阔地对狙"),
    "carbine": ("建筑边缘、楼梯走廊、巷战推进线", "机动衔接轻快，跟队推进抢近中距先手", "长视野开阔地持续对枪"),
    "smg": ("室内房区、地下通道、窄巷据点内", "绕侧翼抢先手，10m 内腰射横移速撤", "40m 以上长直道正面拼步枪与机枪"),
    "lmg": ("长走廊尽头、防守据点、二楼高台", "提前占点架枪，靠大弹容压制对手换弹空档", "无预瞄冲点或在窄转角被贴身"),
    "dmr": ("中远距高点、二线掩体后、开阔侧翼", "控速单点留回正间隔，压制步枪衰减区外", "近身遭遇战（腰射容错低）"),
    "sniper": ("远端制高点、侧翼观察位、长封锁线", "卡胸口致死甜区选位，开几枪主动换位", "同点久留或中近距拼全自动"),
    "shotgun": ("室内门框、楼梯拐角、必经窄口", "卡近身盲区一击脱离，掩体遮挡拉栓间隙", "缺乏掩体过渡的开阔区域"),
    "sidearm": ("主武器打空救急、转角补残血", "来不及换弹时切出收尾，得手退回掩体", "满血正面抗线或中远距对枪"),
}

ICON_FLIP = (
    '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M17 2l4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/>'
    '<path d="M7 22l-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/></svg>'
)
ICON_ARROW = (
    '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/></svg>'
)


def _e(s) -> str:
    return html.escape(str(s))


def _pct(a, b) -> str:
    return f"{100 * a / b:.0f}%" if b else "—"


def _alloc_mini_rows(alloc: List[Dict]) -> str:
    rows = []
    for a in alloc[:6]:
        bud = a["budget"] or 100
        segs = [("瞄具（预留）", a["reserved"])] + list(a["parts"])
        bar = "".join(
            f'<i style="width:{100 * v / bud:.2f}%;background:{PALETTE.get(k, "#64748b")}" '
            f'data-pop-t="{_e(a["cls_name"])} · {_e(k)}" data-pop-m="{v:.1f} 点" '
            f'data-pop-b="平均占用预算：{v:.1f} / {bud:.0f} 点（占 {100 * v / bud:.0f}%）\n样本数量：{a["n"]} 把{_e(a["cls_name"])}"></i>'
            for k, v in segs
            if v > 0.4
        )
        top2 = "·".join(f"{_e(k)}{v:.0f}" for k, v in a["parts"][:2])
        rows.append(
            f'<div class="alloc-mini-row">'
            f'<b>{_e(a["cls_name"])}</b>'
            f'<div class="alloc-bar">{bar}</div>'
            f'<span class="muted-txt num" style="text-align:right">{top2}</span>'
            f"</div>"
        )
    return f'<div class="alloc-mini">{"".join(rows)}</div>'


def _build_drawers(I: Dict, patch: Dict = None) -> Dict:
    drawers = {}
    T = I["types"]
    top_rows = "".join(
        f'<tr><td>{_e(k[0])}</td><td><b>{_e(k[1])}</b></td><td class="r num pos-txt">{v:.1f}</td><td class="r num">{n}</td></tr>'
        for k, v, n in T["top"]
    )
    drawers["top-att"] = {
        "title": "全自动武器 · 单件配件交换收益完整排行",
        "html": (
            "<p class='muted-txt'>统计口径：全自动武器在原厂基础上仅替换该单件付费配件后，每投入 1 点预算缩短的优势距离加权毫秒数。</p>"
            f"<div class='scroll'><table class='tbl'><thead><tr><th>槽位</th><th>配件类型</th><th class='r'>平均 ms/点</th><th class='r'>覆盖枪数</th></tr></thead>"
            f"<tbody>{top_rows}</tbody></table></div>"
        ),
    }
    if patch and patch.get("moved"):
        moved = patch["moved"]
        p_rows = "".join(
            f'<tr><td><button type="button" class="jump-pill" data-go-w="{_e(r["key"])}">{_e(r["name"])}</button></td>'
            f'<td>{_e(r["cls_name"])}</td>'
            f'<td class="r num">{r["best_old"]:.0f} → {r["best_new"]:.0f} ms</td>'
            f'<td class="r num {"pos-txt" if r["d_best_pct"] < 0 else "bad-txt"}">{r["d_best_pct"]:+.1f}%</td>'
            f'<td>{_e("；".join(r["build_changes"]) or "推荐组合不变")}</td></tr>'
            for r in sorted(moved, key=lambda x: x["d_best_pct"])
        )
        common = "；".join(_e(x) for x in patch.get("common", []))
        common_html = f"<p class='muted-txt'>通用配件变动：{common}</p>" if common else ""
        drawers["patch"] = {
            "title": f"版本平衡变动完整明细（{patch['old_date']} → {patch['new_date']}）",
            "html": (
                f"<p class='muted-txt'>点击任意武器名称可直接跳回配装工作台查看该枪曲线（共 {len(moved)} 把武器满配耗时变动 ≥ 0.5%）：</p>"
                f"{common_html}"
                f"<div class='scroll'><table class='tbl'><thead><tr><th>武器（点击跳转）</th><th>枪种</th><th class='r'>推荐 eTTK</th><th class='r'>变化</th><th>推荐配件变化</th></tr></thead>"
                f"<tbody>{p_rows}</tbody></table></div>"
            ),
        }
    return drawers


def _class_flip_cards(rules_data: List[Dict], fire_map: Dict) -> str:
    cards = []
    for idx, r in enumerate(rules_data):
        tr = TERRAIN.get(r["cls"], ("—", "—", "—"))
        f = fire_map.get(r["cls"], {})
        style = []
        if f.get("hip_share"):
            style.append(f"{f['hip_max']}m 内腰射")
        if f.get("tap_from") and (r["core"][1] is None or f["tap_from"] <= r["core"][1]):
            style.append(f"{f['tap_from']}m 起点射({f['tap_iv']:.2f}s)")
        if not style:
            style.append("开镜单发控速")
        core = f"{r['core'][0]}–{r['core'][1]}m" if r["core"][0] is not None else "视甜区而定"
        common = " · ".join(f"{_e(sn)}:{_e(t)}" for sn, t, _ in r["common"][:2]) or "保留原厂核心件"
        top_pills = "".join(
            f'<button type="button" class="jump-pill" data-go-w="{_e(wname)}" '
            f'data-pop-t="点击直达：{_e(wname)}" data-pop-b="切回工作台并直接定位到 {_e(wname)} 查看曲线与配件">{_e(wname)}</button>'
            for wname in r["top"]
        )
        cards.append(f"""
      <div class="flip-scene cls-flip-item" style="--stagger:{idx}">
        <div class="flip-card" data-flip-card>
          <div class="flip-face flip-front">
            <div class="cls-card-top">
              <h4><a href="#hall" data-cls="{_e(r['cls'])}" style="color:inherit;text-decoration:none">{_e(r['cls_name'])}</a> <small class="muted-txt num">({r['n']})</small></h4>
              <span class="tag accent num">{core}</span>
            </div>
            <div>
              <span class="swap-row-lbl">靠前代表（点击直跳工作台）</span>
              <div class="jump-pills">{top_pills}</div>
            </div>
            <div class="cls-line"><b>高频核心件</b>：{common}<br><b>射击节奏</b>：{'；'.join(style)}</div>
            <div class="card-foot-bar" style="margin-top:2px;padding-top:6px">
              <a href="#hall" data-cls="{_e(r['cls'])}" class="drawer-link">筛选全部 {r['n']} 把 →</a>
              <button type="button" class="flip-btn" data-flip-trigger>{ICON_FLIP} 地形建议</button>
            </div>
          </div>
          <div class="flip-face flip-back">
            <div class="cls-card-top">
              <h4>{_e(r['cls_name'])} · 站位参考</h4>
              <button type="button" class="flip-btn ghost" data-flip-trigger>{ICON_FLIP} 返回</button>
            </div>
            <div class="cls-line">
              <b>适宜地形</b>：{_e(tr[0])}<br>
              <b>推进打法</b>：{_e(tr[1])}<br>
              <b>不利场景</b>：<span>{_e(tr[2])}</span>
            </div>
            <div class="card-foot-bar" style="margin-top:2px;padding-top:6px">
              <a href="#hall" data-cls="{_e(r['cls'])}" class="drawer-link">进入该枪种列表 {ICON_ARROW}</a>
            </div>
          </div>
        </div>
      </div>""")
    return "".join(cards)


def render_bento(I: Dict, meta: Dict, cfg: Dict, patch: Dict = None) -> Tuple[str, Dict]:
    T = I["types"]
    dim = I["dim"]
    mg = I["mags"]
    F = I["facts"]
    fire = {f["cls"]: f for f in I["fire"]}
    title = cfg.get("title", meta.get("game", ""))
    auto_fire = [f for f in I["fire"] if f["cls"] in ("ar", "carbine", "smg", "lmg")]
    hip_m = max((f["hip_max"] for f in auto_fire), default=10)
    tap_from = sorted({f["tap_from"] for f in auto_fire if f["tap_from"]})
    tap_iv = sorted({f["tap_iv"] for f in auto_fire if f["tap_iv"]})
    drawers = _build_drawers(I, patch=patch)

    def ratio(a, b):
        return f"{F[a] / F[b]:.0f}×" if F.get(a) and F.get(b) else "—"

    def chg(a, b):
        return f"{100 * (F[a] / F[b] - 1):+.0f}%" if F.get(a) and F.get(b) else "—"

    # Card 1 Back bullets (Budget Allocation Rules)
    A = {a["cls"]: a for a in I["alloc"]}
    pts = lambda a, slot: dict(a["parts"]).get(slot, 0.0)
    autos = [A[c] for c in ("ar", "carbine", "smg", "lmg") if c in A]
    lo_ub = min((pts(a, "下挂") for a in autos), default=30)
    hi_ub = max((pts(a, "下挂") for a in autos), default=34)
    sn_unused = A.get("sniper", {}).get("unused", 14)

    # Card 2 Pills (Top Yield Attachments & Free / Penalty Swaps)
    top_pills = "".join(
        f'<span class="chip good num has-pop" tabindex="0" data-pop-t="{_e(k[0])} · {_e(k[1])}" '
        f'data-pop-m="{v:.1f} ms/点" data-pop-b="覆盖全自动武器：{n} 把\n在原厂基础上单换此件，每点预算平均缩短 {v:.1f} ms">'
        f'{_e(k[1])} <b>{v:.1f}</b></span>'
        for k, v, n in T["top"][:6]
    )
    free_pills = "".join(
        f'<span class="chip good" tabindex="0" data-pop-t="0 点平替：{_e(k[1])}" data-pop-m="{n} 把可用" '
        f'data-pop-b="所在槽位：{_e(k[0])}\n与原厂配件点数相同，不增加预算即可缩短耗时">{_e(k[0])}·{_e(k[1])}({n})</span>'
        for k, n in T["free"][:4]
    )
    worst_pills = "".join(
        f'<span class="chip" tabindex="0" data-pop-t="高代价功能件：{_e(k[1])}" data-pop-m="+{v:.0f} ms" '
        f'data-pop-b="所在槽位：{_e(k[0])}（覆盖 {n} 把）\n正面交火耗时平均增加 {v:.0f} ms，按隐蔽等特定需求取舍">'
        f'{_e(k[1])} <b class="bad-txt">+{v:.0f}ms</b></span>'
        for k, v, n in T["worst"][:4]
    )

    # Card 3 Stance Meters
    max_ads = max(F.get("ads_jump", 0.6), 0.01)
    max_hip = max(F.get("hip_jump", 4.0), 0.01)
    pbar = lambda val, mx: min(100, max(7, round(100 * (val or 0) / mx)))
    stance_pop = (
        f"开镜散布：静止 {F.get('ads_stand', 0):.2f}° / 移动 {F.get('ads_move', 0):.2f}° / 跳跃 {F.get('ads_jump', 0):.2f}°\n"
        f"腰射散布：站定 {F.get('hip_stand', 0):.2f}° / 下蹲 {F.get('hip_crouch', 0):.2f}° / 卧倒 {F.get('hip_prone', 0):.2f}° / 跳跃 {F.get('hip_jump', 0):.2f}°"
    ) if F else "暂无解包姿态参数"

    # Card 4 Patch Jump Pills
    patch_pills = ""
    patch_drawer_btn = ""
    if patch and patch.get("moved"):
        moved = patch["moved"]
        buffs = [r for r in moved if r["d_best_pct"] <= -0.5][:3]
        nerfs = [r for r in sorted(moved, key=lambda x: -x["d_best_pct"]) if r["d_best_pct"] >= 0.5][:4]
        for r in buffs + nerfs:
            cls_tag = "pos-txt" if r["d_best_pct"] < 0 else "bad-txt"
            b_chg = "；".join(r["build_changes"]) or "推荐配装不变"
            patch_pills += (
                f'<button type="button" class="jump-pill num" data-go-w="{_e(r["key"])}" '
                f'data-pop-t="{_e(r["name"])}（{patch["old_date"]} → {patch["new_date"]}）" '
                f'data-pop-m="{r["d_best_pct"]:+.1f}%" '
                f'data-pop-b="推荐配置耗时：{r["best_old"]:.0f} → {r["best_new"]:.0f} ms\n配装变化：{b_chg}\n点击直跳该枪工作台">'
                f'{_e(r["name"])} <span class="{cls_tag}">{r["d_best_pct"]:+.1f}%</span></button>'
            )
        patch_drawer_btn = f'<button type="button" class="drawer-link" data-gdrawer="patch">完整 {len(moved)} 把补丁变动表 →</button>'

    gains = sorted(g for g in I.get("gains", []))
    gain_txt = f"{gains[len(gains) // 4]:.0f}%–{gains[3 * len(gains) // 4]:.0f}%" if len(gains) >= 4 else "12%–18%"

    html_out = f"""
<section class="intro" id="intro" aria-label="配装思路与实战数据参考">
  <div class="guide-strip">
    <div>
      <span class="eyebrow-sm">{_e(title)} · 数据口径与核心结论速览 · {_e(meta['date'])}</span>
      <h2>按素体射程选枪，按每点毫秒收益做取舍</h2>
      <p>本页仅保留核心统计结论；<b>停留</b>在进度条或标签上可看样本明细，<b>翻面</b>切换实战建议，<b>点击枪名</b>直跳工作台对应武器。</p>
    </div>
    <div class="chips">
      {"<button type='button' class='btn' data-gdrawer='patch'>补丁变动明细</button>" if patch_drawer_btn else ""}
      <button type="button" class="btn" data-gdrawer="top-att">配件收益总榜</button>
      <button type="button" class="btn" id="flipAllGuideBtn">{ICON_FLIP} 全部卡片翻面</button>
      <a class="btn primary" href="#hall" data-go="hall">返回工作台 {ICON_ARROW}</a>
    </div>
  </div>

  <!-- 2x2 Core Conclusions Bento Flip Grid -->
  <div class="guide-bento-4" id="logic">
    <!-- Bento 1: Budget Allocation -->
    <div class="flip-scene">
      <div class="flip-card" data-flip-card>
        <section class="card flip-face flip-front">
          <div class="card-head">
            <h3>1. 100 点预算主要花在哪 <small>停留色段看点数</small></h3>
            <button type="button" class="flip-btn" data-flip-trigger>{ICON_FLIP} 分配要点</button>
          </div>
          {_alloc_mini_rows(I['alloc'])}
          <div class="card-foot-bar">
            <span>灰色为预留瞄具点数 · 蓝:下挂 绿:弹匣 橙:枪管 紫:枪口</span>
            <span>全样本均值</span>
          </div>
        </section>
        <section class="card flip-face flip-back">
          <div class="card-head">
            <h3>1. 预算分配四条参考</h3>
            <button type="button" class="flip-btn ghost" data-flip-trigger>{ICON_FLIP} 返回分布条</button>
          </div>
          <ul class="compact-rules">
            <li><b>下挂占比最高（均 {lo_ub:.0f}–{hi_ub:.0f} 点）</b>：<span>握把同时影响连射后坐与开镜，是中近距稳住耗时的核心。</span></li>
            <li><b>弹匣随距离切换</b>：<span>{mg['n']} 把全自动中 {mg['bigger']} 把默认扩容保连战，0–15m 近战图 {mg['compact_close']} 把小匣更快。</span></li>
            <li><b>机枪补激光、栓狙留余点</b>：<span>栓狙换出直拉枪栓后均余 {sn_unused:.0f} 点，无需硬塞高负面枪口。</span></li>
          </ul>
          <div class="card-foot-bar"><span>瞄具按个人视野习惯选用（35m 内 1–2×，60m+ 3× 以上）</span></div>
        </section>
      </div>
    </div>

    <!-- Bento 2: High-Yield Attachments & Diminishing Returns -->
    <div class="flip-scene">
      <div class="flip-card" data-flip-card>
        <section class="card flip-face flip-front">
          <div class="card-head">
            <h3>2. 高性价比配件与前段收益 <small>ms/点</small></h3>
            <button type="button" class="flip-btn" data-flip-trigger>{ICON_FLIP} 平替与提醒</button>
          </div>
          <div class="chips">{top_pills}</div>
          <div class="mag-box primary" style="margin-top:6px" tabindex="0" data-pop-t="预算边际递减规律" data-pop-b="仅做 0 点同价平替：平均拿到总提速的 {dim.get('0', 0)}%\n花掉 25% 新增点数：达到 {dim.get('25', 0)}%\n花掉 50% 新增点数：达到 {dim.get('50', 0)}%\n花掉 75% 新增点数：达到 {dim.get('75', 0)}%">
            <div><span>前段预算集中效应（低等级先换核心件即可）</span><b>0 点平替拿 {dim.get('0', 0)}% · 半数预算拿 {dim.get('50', 0)}% 提升</b></div>
            <span class="tag good">{I['stab']['stable_pct']}% 通用稳件</span>
          </div>
          <div class="card-foot-bar">
            <span>停留配件胶囊看覆盖枪数</span>
            <button type="button" class="drawer-link" data-gdrawer="top-att">完整收益排行 →</button>
          </div>
        </section>
        <section class="card flip-face flip-back">
          <div class="card-head">
            <h3>2. 零成本平替与高代价功能件</h3>
            <button type="button" class="flip-btn ghost" data-flip-trigger>{ICON_FLIP} 返回收益榜</button>
          </div>
          <div class="swap-groups">
            <div><span class="swap-row-lbl">{T['n_auto']} 把全自动中有 {T['has_free']} 把（{_pct(T['has_free'], T['n_auto'])}）存在 0 点提速</span><div class="chips">{free_pills or '—'}</div></div>
            <div><span class="swap-row-lbl">正面交火耗时增加的功能件（按隐蔽需求取舍）</span><div class="chips">{worst_pills or '—'}</div></div>
          </div>
          <div class="card-foot-bar"><span>压枪吃力优先选标“稳·通用”配件，熟练后可换机动件</span></div>
        </section>
      </div>
    </div>

    <!-- Bento 3: Stance & Spread Multipliers -->
    <div class="flip-scene" id="tactics">
      <div class="flip-card" data-flip-card>
        <section class="card flip-face flip-front">
          <div class="card-head">
            <h3>3. 开火姿态与散布放大倍数 <small>解包中位数</small></h3>
            <button type="button" class="flip-btn" data-flip-trigger>{ICON_FLIP} 姿态建议</button>
          </div>
          <div class="stance-4">
            <div class="stance-tile" tabindex="0" data-pop-t="静止站立开镜基准" data-pop-b="{_e(stance_pop)}">
              <div class="stance-tile-top"><span>开镜 · 站定</span><span>精准基准</span></div>
              <b class="num">{F.get('ads_stand', 0):.2f}°</b>
              <div class="spread-meter"><i style="width:{pbar(F.get('ads_stand', 0), max_ads)}%"></i></div>
            </div>
            <div class="stance-tile warn" tabindex="0" data-pop-t="移动开镜散布放大" data-pop-b="{_e(stance_pop)}">
              <div class="stance-tile-top"><span>开镜 · 移动</span><span style="color:var(--warn)">放大 {ratio('ads_move', 'ads_stand')}</span></div>
              <b class="num">{F.get('ads_move', 0):.2f}°</b>
              <div class="spread-meter"><i style="width:{pbar(F.get('ads_move', 0), max_ads)}%"></i></div>
            </div>
            <div class="stance-tile bad" tabindex="0" data-pop-t="跳跃/冲刺散布恶化" data-pop-b="{_e(stance_pop)}">
              <div class="stance-tile-top"><span>开镜 · 跳跃</span><span class="bad-txt">放大 {ratio('ads_jump', 'ads_stand')}</span></div>
              <b class="num">{F.get('ads_jump', 0):.2f}°</b>
              <div class="spread-meter"><i style="width:{pbar(F.get('ads_jump', 0), max_ads)}%"></i></div>
            </div>
            <div class="stance-tile good" tabindex="0" data-pop-t="下蹲与卧倒腰射收紧" data-pop-b="{_e(stance_pop)}">
              <div class="stance-tile-top"><span>腰射 · 蹲/趴</span><span class="pos-txt">{chg('hip_crouch', 'hip_stand')} / {chg('hip_prone', 'hip_stand')}</span></div>
              <b class="num">{F.get('hip_crouch', 0):.2f}° / {F.get('hip_prone', 0):.2f}°</b>
              <div class="spread-meter"><i style="width:{pbar(F.get('hip_crouch', 0), max_hip)}%"></i></div>
            </div>
          </div>
          <div class="card-foot-bar"><span>停留任意方块查看全部 8 种姿态精确角度</span></div>
        </section>
        <section class="card flip-face flip-back">
          <div class="card-head">
            <h3>3. 各距离开火姿态参考</h3>
            <button type="button" class="flip-btn ghost" data-flip-trigger>{ICON_FLIP} 返回角度</button>
          </div>
          <ul class="compact-rules">
            <li><b>0–{hip_m}m 直接腰射 + 横移/滑蹲</b>：<span>省去 200ms+ 举枪耗时，全自动近身腰射均快于开镜；下蹲再缩 25% 散布。</span></li>
            <li><b>10–40m 松方向键停步或秒蹲开镜</b>：<span>规避移动开镜 {ratio('ads_move', 'ads_stand')} 首发散布放大。</span></li>
            <li><b>跳拉过拐角落地再开火</b>：<span>起跳用于脱离敌方预瞄线，落地站稳瞬间开火命中率更高。</span></li>
          </ul>
          <div class="card-foot-bar"><span>客户端解包参数实测</span></div>
        </section>
      </div>
    </div>

    <!-- Bento 4: Tap-Fire Threshold & Patch Jump Links -->
    <div class="flip-scene">
      <div class="flip-card" data-flip-card>
        <section class="card flip-face flip-front">
          <div class="card-head">
            <h3>4. 点射分界与版本焦点变动</h3>
            <button type="button" class="flip-btn" data-flip-trigger>{ICON_FLIP} 交战细节</button>
          </div>
          <div class="mag-box cqb" tabindex="0" data-pop-t="全自动连射 vs 短点射切换点" data-pop-b="模型自动对比全速连射与多档控速点射：超过分界距离后留出回正间隔，综合命中耗时反而短于按死左键">
            <div><span>全自动远距改短点射分界线</span><b>{' / '.join(f'{x}m' for x in tap_from) or '40–50m'} 起 · 间隔 {'–'.join(f'{x:.2f}s' for x in tap_iv) or '0.18–0.22s'}/发</b></div>
            <span class="tag good">约 4–6 发/秒</span>
          </div>
          <div>
            <span class="swap-row-lbl">{'近期补丁焦点武器（停留看差值 · 点击直跳该枪）' if patch_pills else '口径说明'}</span>
            <div class="jump-pills">{patch_pills or '<span class="muted-txt" style="font-size:.77rem">当前为首版基线快照，默认按满血上胸命中建模</span>'}</div>
          </div>
          <div class="card-foot-bar">
            <span>被大幅下调素体的武器，换同定位顺手枪往往比调配件更有效</span>
            {patch_drawer_btn}
          </div>
        </section>
        <section class="card flip-face flip-back">
          <div class="card-head">
            <h3>4. 交战节奏与模型边界</h3>
            <button type="button" class="flip-btn ghost" data-flip-trigger>{ICON_FLIP} 返回分界线</button>
          </div>
          <ul class="compact-rules">
            <li><b>预瞄先手重于配件微差</b>：<span>满配通常缩短 {gain_txt} 耗时，晚开火 200ms 足以抵消整套配件优势。</span></li>
            <li><b>连战掩体换弹</b>：<span>中远距按单匣应对 2–3 人估算，拿下一名目标后优先退回掩体补弹防第三方。</span></li>
            <li><b>统计边界</b>：<span>按上胸命中比较相对强弱，未计爆头波动、穿透及测距仪/防眩光等定性机制件。</span></li>
          </ul>
          <div class="card-foot-bar"><span>本地自定义压枪重算：python -m lab analyze bf6 --skill 0.85</span></div>
        </section>
      </div>
    </div>
  </div>

  <!-- Compact 8-Class Flip Grid with Direct Weapon Jump Pills -->
  <div>
    <div class="card-head" style="margin-bottom:8px;padding:0 2px">
      <h3>八大枪种定位速览 <small>点击代表武器直达工作台 · 点右上角翻面看适宜地形</small></h3>
    </div>
    <div class="cls-flip-grid">
      {_class_flip_cards(I['rules'], fire)}
    </div>
  </div>
</section>
"""
    return html_out, drawers


def render(I: Dict, meta: Dict, cfg: Dict, patch: Dict = None) -> str:
    html_out, _ = render_bento(I, meta, cfg, patch=patch)
    return html_out
