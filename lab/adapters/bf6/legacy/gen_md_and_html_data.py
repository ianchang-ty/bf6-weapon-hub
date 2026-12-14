import json, os, sys
sys.stdout.reconfigure(encoding='utf-8')

BASE = os.environ.get('BF6_SNAPSHOT') or os.path.dirname(os.path.abspath(__file__))
BAND_KEYS = ['近', '中近', '中', '远']
BAND_RANGE = {'近': '0–15m', '中近': '15–35m', '中': '35–60m', '远': '60m+'}
CLS_ORDER = ['ar', 'carbine', 'smg', 'lmg', 'dmr', 'sniper', 'shotgun', 'sidearm']
CLS_CN = {
    'ar': '突击步枪', 'carbine': '卡宾枪', 'smg': '冲锋枪', 'lmg': '机枪',
    'dmr': '射手步枪', 'sniper': '狙击步枪', 'shotgun': '霰弹枪', 'sidearm': '副武器'
}

def r0(x):
    return '—' if x is None else str(int(round(x)))

def bp_text(bp):
    parts = []
    for b in bp[:4]:
        if b['from'] == 0 and b['to'] is None:
            rng = '全距离'
        else:
            rng = f"{b['from']}–{b['to']}m" if b['to'] is not None else f"{b['from']}m+"
        parts.append(f"{rng} {b['btk']}枪/{b['ttk']}ms")
    return ' · '.join(parts)

def stat_change(base, st):
    out = []
    for k, cn in (('control', '控制'), ('precision_est', '精准'), ('hipfire', '腰射'), ('mobility', '机动'), ('v0', '弹速'), ('mag', '弹匣')):
        a, b = base.get(k), st.get(k)
        if a is None or b is None:
            continue
        if k == 'v0' and abs(a - b) >= 1:
            out.append(f"{cn} {r0(a)}→{r0(b)}m/s")
        elif k != 'v0' and round(a) != round(b):
            out.append(f"{cn} {r0(a)}→{r0(b)}")
    if base.get('adsTime') and st.get('adsTime') and abs(base['adsTime'] - st['adsTime']) > 0.008:
        out.append(f"开镜 {base['adsTime']:.2f}s→{st['adsTime']:.2f}s")
    if base.get('sway') and st.get('sway') and abs(base['sway'] - st['sway']) > 0.05:
        out.append(f"晃动 ×{base['sway']:.2f}→×{st['sway']:.2f}")
    if st.get('ttk_0m'):
        out.append(f"近战TTK 267ms→{st['ttk_0m']}ms")
    return '，'.join(out) if out else '维持原厂均衡手感'

def format_build(bd):
    return '；'.join(f"{it['slot_cn']}：{it['cn']}（{it['cost']}{'·原厂' if it.get('default') else ''}）" for it in bd['items'])

def format_prio(bd, limit=4):
    lines = []
    if bd.get('factory_kept'):
        fk = '、'.join(f"{x['slot_cn']}·{x['cn']}({x['cost']}点)" for x in bd['factory_kept'])
        lines.append(f"- *原厂自带高阶件（前期无需更换）*：{fk}")
    idx = 0
    tail = []
    for p in bd['prio']:
        if p['loss'] < 1.2 or idx >= limit:
            tail.append(f"{p['slot_cn']}·{p['cn']}({p['cost']})")
            continue
        idx += 1
        line = f"{idx}. **{p['slot_cn']}** → `{p['cn']}`（{p['cost']}点，提升权重 +{p['loss']}）"
        if p['steps']:
            st = ' → '.join(f"{s['cn']}({s['cost']}点, ~{s['kept']}%)" for s in p['steps'])
            line += f"；*早期过渡阶梯*：{st}"
        lines.append(line)
    if bd.get('downgrades'):
        lines.append(f"- *点数调配*：{'；'.join(bd['downgrades'])}")
    if tail:
        lines.append(f"- *后期补齐*：{'、'.join(tail[:4])}")
    if not lines:
        lines.append("- 原厂默认配件已非常契合该距离定位，优先解锁顺手瞄具即可。")
    return lines

def build_markdown():
    D = json.load(open(os.path.join(BASE, 'full_data.json'), encoding='utf-8'))
    A = D['weapons']
    meta = D['meta']
    L = []
    L.append('# 战地风云6（BF6）全武器素体分类 · 最佳距离 · 配装与未满级开荒指南（第一代面板四维归档）')
    L.append('')
    L.append('> 💡 **迭代说明（建议优先阅读新一代交互大厅）**：本文档为**第一代「游戏面板四维（控制/精准/腰射/机动）经验分类法」**参考归档（数据已同步至 `' + meta['date'] + '`）。')
    L.append('> 本项目现已升级至**第二代「实战 eTTK 毫秒交换收益率（ms/点）· 中远距持续交战弹匣取舍 · 实战地形与姿态策略」**模型：')
    L.append('> - 🌐 **[打开在线宽屏收益率与实战策略大厅（免安装直开）](https://ianchang-ty.github.io/bf6-weapon-hub/hall.html)**')
    L.append('> - 📱 **[打开手机端单手速查 PWA](https://ianchang-ty.github.io/bf6-weapon-hub/)**')
    L.append('> - 📊 **[查阅最新配件交换收益率报告](./reports/bf6/README.md)** ｜ [返回仓库首页](../README.md)')
    L.append('')
    L.append(f"> 数据基准：[BF6 Tracker 武器解包数据库](https://battlefield6tracker.com/zh/weapons)（数据版本 `{meta['date']}`，客户端构建 `{meta['build']}`），完整覆盖全部 **{meta['count']} 把可改装武器**（不含 3 把战场拾取武器）。")
    L.append('')
    L.append('## 核心结论：如何看「素体」判断最佳距离与配枪方向？')
    L.append('')
    L.append('> [!IMPORTANT]')
    L.append('> **战地6配枪第一定律：常规枪管/枪口配件不改变伤害衰减距离（BTK 分段）！**')
    L.append('> 一把枪适合打多远，**80% 由素体决定**；配件的作用是在 100 点预算内把素体优势放大、把控制/机动短板补齐。')
    L.append('')
    L.append('1. **先看素体「伤害衰减断点」定主战场**：')
    L.append('   - **0–9m 三枪/四枪高爆发，9m 后迅速掉档**（如 `SCW-10`、`KV9`、`SG 553R`、`M4A1`、`VSSM`）→ 纯正**近战/中近突击素体**，强堆远距是扬短避长，应堆「机动 + 腰射激光 + 阻手器」。')
    L.append('   - **0–21m 黄金一段射程 + 75m 二段衰减**（大部分突击步枪与机枪，如 `Z84M`、`M433`、`VCR-2`、`KORD 6P67`）→ 再看射速与素体控制/精准：高射速低控制（如 `TR-7`、`Z84M`）打 **0–35m 中近压制**；中等射速高控制/高初速（如 `KORD 6P67`、`L110`、`B36A4`）通吃 **15–60m 中远主力**。')
    L.append('   - **超远/无衰减异类**（如机枪 `M250` 全距离 4 枪 267ms 无衰减、卡宾 `M277` 0–76m 恒定 4 枪 250ms、突击步枪 `Mk 24` 0–75m 恒定 4 枪 283ms、低后坐激光 `KTS100 MK8` / `RPK-74M` / `AK-205`）→ 天生**中远距离架点统治者**。')
    L.append('   - **栓动狙击看「胸口一枪死甜区（Sweet Spot）」**：`SV-98`（54–76m）偏中距推进，`M2010 ESR`（75–100m）/`PSR`（90–120m）/`L115`（100–134m）是百米主力，`Interdictor`（120m+）/`ELR-40`（150m+）打超远反狙，`Mini Scout` 无甜区但开镜拉栓最快打中近爆头。')
    L.append('2. **未满级前（Lv.1 → 满级）通用开荒顺序**：')
    L.append('   - **第 1 步（瞄具，10点）**：所有非热成像低中倍镜属性完全无负面且同为 10 点，解锁任意顺手的 1x–2.5x 镜即刻换上。')
    L.append('   - **第 2 步（检查原厂自带神件）**：许多武器 1 级原厂蓝图自带高费核心件（例如 `M433` 自带 35 点「经典垂直握把」、`Z84M` 自带「603mm 原厂重枪管」、`M2010 ESR` 自带「测距仪 + 凹槽快瞄管」），前期千万别乱拆！')
    L.append('   - **第 3 步（核心单件突破）**：中远距枪**第一顺位永远是下挂垂直/宽型握把**（10/15点折叠握把 → 20点条纹/合金垂直 → 25点 6H64 → 35/45点经典垂直/矮型宽型）；近战枪**第一顺位是激光（绿/蓝激光）+ 阻手器**；栓狙**第一顺位直奔 `DLC 枪栓`（30点，开镜直拉栓）**。')
    L.append('   - **第 4 步（枪口与续航）**：前期 5/10 点「单孔/双孔制退器」就能拿到满级「补偿制退器（20点，约39级解锁）」80%~95% 的控枪收益，性价比极高！')
    L.append('')
    L.append('> [!NOTE]')
    L.append('> BF6 Tracker 数据库未收录每把枪每个配件的精确解锁等级（游戏内因枪而异），下方单枪指南按**单槽位实战贡献度降序**排列，并给出了**低点数早期过渡阶梯**——游戏里解锁到阶梯上的任一配件即可平滑替换。')
    L.append('')

    autos = [k for k in A if A[k]['clsId'] in ('ar', 'carbine', 'smg', 'lmg')]
    L.append('## 一、全自动武器 · 四距离段 Tier 天梯榜')
    L.append('')
    L.append('| 交战距离 | T0（版本答案） | T1（主力强势） |')
    L.append('|---|---|---|')
    for b in BAND_KEYS:
        order = sorted(autos, key=lambda k: A[k]['cls_meta']['rank'][b])
        t0 = '、'.join(f"**{A[k]['name']}**" for k in order if A[k]['cls_meta']['tier'][b] == 'T0')
        t1 = '、'.join(A[k]['name'] for k in order if A[k]['cls_meta']['tier'][b] == 'T1')
        L.append(f"| **{b}（{BAND_RANGE[b]}）** | {t0} | {t1} |")
    L.append('')

    L.append('### 素体纯 TTK Top 10（含子弹飞行时间，100血上胸）')
    L.append('')
    L.append('| 排名 | 近战 0–15m | 中近 15–35m | 中距 35–60m | 远距 60m+ |')
    L.append('|---|---|---|---|---|')
    cols = {b: sorted(autos, key=lambda k: A[k]['bands'][b])[:10] for b in BAND_KEYS}
    for i in range(10):
        L.append(f"| {i+1} | " + ' | '.join(f"{A[cols[b][i]]['name']} `{A[cols[b][i]]['bands'][b]:.0f}ms`" for b in BAND_KEYS) + ' |')
    L.append('')

    L.append('## 二、八大枪种素体分类总表')
    L.append('')
    for cls in ('ar', 'carbine', 'smg', 'lmg'):
        ks = sorted([k for k in autos if A[k]['clsId'] == cls], key=lambda k: A[k]['cls_meta']['rank'][A[k]['cls_meta']['best']])
        L.append(f"### {CLS_CN[cls]}（{len(ks)} 把）")
        L.append('')
        L.append('| 武器 | 素体定位 | 最佳距离 & Tier | 近/中近/中/远 排名 | 素体 控制/精准/腰射/机动 | 一段射程 BTK/TTK |')
        L.append('|---|---|---|---|---|---|')
        for k in ks:
            a = A[k]; cm = a['cls_meta']; b = a['base']; bp0 = a['bp'][0]
            rng0 = '全距离无衰减' if bp0['to'] is None else f"0–{bp0['to']}m"
            L.append(f"| **{a['name']}** | {cm['arch']} | {cm['best']} {BAND_RANGE[cm['best']]} **{cm['tier'][cm['best']]}** | " +
                     '/'.join(str(cm['rank'][x]) for x in BAND_KEYS) +
                     f" | {r0(b['control'])}/{r0(b['precision_est'])}/{r0(b['hipfire'])}/{r0(b['mobility'])} | {bp0['btk']}枪/{bp0['ttk']}ms（{rng0}） |")
        L.append('')

    dmrs = sorted([k for k in A if A[k]['clsId'] == 'dmr'], key=lambda k: min(A[k]['cls_meta']['rank'].values()))
    L.append(f"### 射手步枪（{len(dmrs)} 把）")
    L.append('')
    L.append('| 武器 | 素体定位 | 中距/远距排名 | 控制/精准/机动 | 初速 | 伤害衰减段 |')
    L.append('|---|---|---|---|---|---|')
    for k in dmrs:
        a = A[k]; cm = a['cls_meta']; b = a['base']
        L.append(f"| **{a['name']}**{' (Labs)' if a['labs'] else ''} | {cm['arch']} | {cm['rank']['中']}({cm['tier']['中']}) / {cm['rank']['远']}({cm['tier']['远']}) | {r0(b['control'])}/{r0(b['precision_est'])}/{r0(b['mobility'])} | {r0(b['v0'])}m/s | {bp_text(a['bp'])} |")
    L.append('')

    snipers = sorted([k for k in A if A[k]['clsId'] == 'sniper'], key=lambda k: (-(A[k]['hs_max'] or 0), -A[k]['base']['v0']))
    L.append(f"### 狙击步枪（{len(snipers)} 把）")
    L.append('')
    L.append('| 武器 | 素体定位 | 一枪爆头 | 胸口一枪死甜区 | 初速 | 拉栓间隔 | 开镜 |')
    L.append('|---|---|---|---|---|---|---|')
    for k in snipers:
        a = A[k]; hs = a['hs_max']
        hs_t = '全距离' if hs and hs >= 400 else f"0–{hs}m"
        L.append(f"| **{a['name']}** | {a['cls_meta']['arch']} | {hs_t} | **{a['sweet_spot']}** | {r0(a['base']['v0'])}m/s | {a['cycle_s']:.2f}s | {a['base']['adsTime']:.2f}s |")
    L.append('')

    L.append('## 三、全 69 把武器单枪详解（点击武器名称展开毕业配装与未满级过渡）')
    L.append('')

    for cls in CLS_ORDER:
        L.append(f"### {CLS_CN[cls]}")
        L.append('')
        ks = [k for k in A if A[k]['clsId'] == cls]
        if cls in ('ar', 'carbine', 'smg', 'lmg'):
            ks.sort(key=lambda k: A[k]['cls_meta']['rank'][A[k]['cls_meta']['best']])
        elif cls == 'dmr':
            ks.sort(key=lambda k: min(A[k]['cls_meta']['rank'].values()))
        elif cls == 'sniper':
            ks.sort(key=lambda k: (-(A[k]['hs_max'] or 0), -A[k]['base']['v0']))
        elif cls == 'sidearm':
            ks.sort(key=lambda k: A[k]['bands']['近'])

        for k in ks:
            a = A[k]; cm = a['cls_meta']; b = a['base']
            best = cm['best']
            p_role = cm['primary_role']
            bd = a['builds'][p_role]
            tier_badge = cm['tier'].get(best, '')
            labs_tag = ' `Labs预览`' if a['labs'] else ''
            L.append('<details>')
            L.append(f"<summary><b>{a['name']}</b> · {cm['arch']} · 最佳：{best}（{BAND_RANGE[best]}）<b>{tier_badge}</b>{labs_tag} ｜ 满级：{format_build(bd)}</summary>")
            L.append('')
            if cls in ('ar', 'carbine', 'smg', 'lmg'):
                tiers_str = ' / '.join(f"{x}{cm['tier'][x]}(#{cm['rank'][x]})" for x in BAND_KEYS)
                L.append(f"- **素体定位**：{cm['arch']}　|　全自动44把各段表现：{tiers_str}")
                fm = a['fire'] + (f"（{a['burst']}连发）" if a['fire'] == '连发' and a.get('burst') else '')
                L.append(f"- **基础参数**：{fm} {r0(b['rpm'])}RPM · 弹匣 {b['mag']} · 初速 {r0(b['v0'])}m/s · 开镜 {b['adsTime']:.2f}s · 衰减：{bp_text(a['bp'])}")
                pros_s = f"优势：{'、'.join(cm['pros'])}。" if cm['pros'] else ''
                cons_s = f"短板：{'、'.join(cm['cons'])}。" if cm['cons'] else ''
                L.append(f"- **素体四维**：控制 `{r0(b['control'])}` / 精准 `{r0(b['precision_est'])}` / 腰射 `{r0(b['hipfire'])}` / 机动 `{r0(b['mobility'])}`。{pros_s}{cons_s}")
            elif cls == 'dmr':
                L.append(f"- **素体定位**：{cm['arch']}　|　连狙排名：中距 #{cm['rank']['中']} / 远距 #{cm['rank']['远']}")
                L.append(f"- **基础参数**：{a['fire']} {r0(b['rpm'])}RPM · 弹匣 {b['mag']} · 初速 {r0(b['v0'])}m/s · 开镜 {b['adsTime']:.2f}s · 衰减：{bp_text(a['bp'])}")
                L.append(f"- **素体四维**：控制 `{r0(b['control'])}` / 精准 `{r0(b['precision_est'])}` / 腰射 `{r0(b['hipfire'])}` / 机动 `{r0(b['mobility'])}`")
            elif cls == 'sniper':
                hs = a['hs_max']; hs_t = '全距离' if hs and hs >= 400 else f"0–{hs}m"
                L.append(f"- **素体定位**：{cm['arch']}　|　一枪爆头：**{hs_t}** · 胸口一枪死甜区：**{a['sweet_spot']}**")
                L.append(f"- **基础参数**：拉栓间隔 {a['cycle_s']:.2f}s（{r0(b['rpm'])}RPM）· 弹匣 {b['mag']} · 初速 {r0(b['v0'])}m/s · 开镜 {b['adsTime']:.2f}s · 机动 `{r0(b['mobility'])}`")
            elif cls == 'shotgun':
                sp = a['shot_pts']
                pts_s = ' · '.join(f"{d}m {sp[d][0]}发/{int(sp[d][1])}ms" for d in ('5', '10', '20', '30'))
                L.append(f"- **素体定位**：{cm['arch']}　|　原厂鹿弹全命中：{pts_s}")
                L.append(f"- **基础参数**：{a['fire']} {r0(b['rpm'])}RPM · 弹匣 {b['mag']} · 腰射 `{r0(b['hipfire'])}` · 机动 `{r0(b['mobility'])}` · 开镜 {b['adsTime']:.2f}s")
                if a.get('ammo_cmp'):
                    ac_s = '；'.join(f"{x['cn']}({x['cost']}点)：10m {x['k10']}发 / 20m {x['k20']}发 / 40m {x['k40']}发" for x in a['ammo_cmp'])
                    L.append(f"- **弹种特性**：{ac_s}")
            else:
                L.append(f"- **素体定位**：{cm['arch']}（副武器近战排名 #{cm['rank']['近']}）")
                L.append(f"- **基础参数**：{a['fire']} {r0(b['rpm'])}RPM · 弹匣 {b['mag']} · 开镜 {b['adsTime']:.2f}s · 衰减：{bp_text(a['bp'])}")

            L.append(f"- **满级推荐配装（{bd['role_cn']}，{bd['cost']}/{a['budget']}点）**：{format_build(bd)}")
            L.append(f"  - *改装收益*：{stat_change(b, bd['stats'])}")

            # Secondary build if meaningful
            alt_roles = [r for r in a['builds'] if r != p_role]
            if cls in ('ar', 'carbine', 'smg', 'lmg'):
                good_roles = [ {'近':'cqb','中近':'mid','中':'mid','远':'long'}[g] for g in cm['good'] if {'近':'cqb','中近':'mid','中':'mid','远':'long'}[g] != p_role ]
                alt_pick = good_roles[0] if good_roles else ('cqb' if p_role != 'cqb' else 'mid')
            elif alt_roles:
                alt_pick = alt_roles[0]
            else:
                alt_pick = None

            if alt_pick and alt_pick in a['builds']:
                bd2 = a['builds'][alt_pick]
                if format_build(bd2) != format_build(bd):
                    L.append(f"- **备选流派（{bd2['role_cn']}，{bd2['cost']}/{a['budget']}点）**：{format_build(bd2)}")

            L.append('- **未满级前配枪方向（按收益优先级解锁替换）**：')
            for pl in format_prio(bd):
                L.append(f"  {pl}")
            if a.get('notes'):
                L.append(f"- **质变/特殊机制配件**：{'；'.join(a['notes'])}")
            L.append('')
            L.append('</details>')
            L.append('')

    md_text = '\n'.join(L)
    out_md = os.path.join(BASE, 'final_guide.md')
    open(out_md, 'w', encoding='utf-8').write(md_text)
    print('Wrote final_guide.md, chars:', len(md_text), 'bytes:', os.path.getsize(out_md), 'lines:', len(L))

if __name__ == '__main__':
    build_markdown()
