import json, math, os, sys, concurrent.futures as cf
sys.stdout.reconfigure(encoding='utf-8')
import engine
import build_all as B

BASE = engine.BASE
AUTO = ('ar', 'carbine', 'smg', 'lmg')
BANDS = [('近', 0, 15), ('中近', 15, 35), ('中', 35, 60), ('远', 60, 100)]
BAND_KEYS = ['近', '中近', '中', '远']
BAND_RANGE = B.BAND_RANGE
BAND_ROLE = B.BAND_ROLE
ROLE_CN = B.ROLE_CN
CLS_ORDER = ['ar', 'carbine', 'smg', 'lmg', 'dmr', 'sniper', 'shotgun', 'sidearm']
CLS_CN = {
    'ar': '突击步枪', 'carbine': '卡宾枪', 'smg': '冲锋枪', 'lmg': '机枪',
    'dmr': '射手步枪', 'sniper': '狙击步枪', 'shotgun': '霰弹枪', 'sidearm': '副武器'
}
M_CN = {'ctl': '后坐控制', 'prec': '精准', 'mob': '机动', 'hip': '腰射', 'v0': '弹速'}

# Small tweak to vssm_auto weights so recoil grip + match ammo beats tungsten + green laser
B.ROLE_W['vssm_auto'] = {'mobility': 0.5, 'hipfire': 0.1, 'control': 1.2, 'precision': 0.5, 'v0': 0.02, 'mag': 0.9}
orig_sb = B.special_bonus
def patched_sb(w, ids, role, opt_cn_map):
    s = orig_sb(w, ids, role, opt_cn_map)
    if role == 'vssm_auto' and '比赛级' in [opt_cn_map.get(i, '') for i in ids]:
        s += 6.0
    return s
B.special_bonus = patched_sb

def headshot_range(w, o):
    dmg = o['dmg']; head = o['mult']['head']
    last = None
    for d in range(0, 401):
        if engine.interp(dmg, d) * head >= 100 - 1e-9:
            last = d
        else:
            break
    return last

def process_one(iw):
    key = iw['key']
    w = engine.load(key)
    base_ids = list(w.get('default_build') or [])
    base = B.stats(w, base_ids)
    cls = w['clsId']
    rec = {
        'key': key, 'name': w['name'], 'en': w.get('en', w['name']),
        'cls': w['cls'], 'clsId': cls, 'labs': bool(iw.get('labs')),
        'fire': base['fire'], 'burst': w.get('burst'), 'bolt': bool(w.get('bolt')),
        'budget': w.get('budget', 100),
        'base': B.summarize(base), 'mult': base['mult'], 'pellets': base['pellets'],
        'bp': B.breakpoints(base), 'bands': {}, 'builds': {}
    }
    for bn, a, b in BANDS:
        rec['bands'][bn] = round(B.band_ttk(base, a, b, base['v0']), 1)

    if cls == 'sniper':
        hs = headshot_range(w, base)
        rec['hs_max'] = hs
        sweet = [f"{b['from']}–{b['to']}m" if b['to'] is not None else f"{b['from']}m+" for b in rec['bp'] if b['btk'] == 1]
        rec['sweet_spot'] = '、'.join(sweet) if sweet else '无'
        rec['cycle_s'] = round(base['cycle'] / 1000, 2)

    if cls == 'shotgun':
        rec['shot_pts'] = {str(d): B.btk_ttk(base, d) for d in (5, 10, 20, 30)}
        ammo_cmp = []
        for s in w['slots']:
            if s['id'] == 'ammo':
                for o in s['opts']:
                    ad = (w.get('ammo') or {}).get(o['id'], {})
                    if ad.get('dmg'):
                        dm = ad['dmg']; pel = ad.get('pellets', 1)
                        def k_at(d):
                            v = engine.interp(dm, d) * pel
                            return math.ceil(100 / v - 1e-9) if v > 0 else 99
                        ammo_cmp.append({'cn': o['cn'], 'cost': o['cost'], 'k10': k_at(10), 'k20': k_at(20), 'k40': k_at(40)})
        rec['ammo_cmp'] = ammo_cmp

    if cls in AUTO:
        roles = ['cqb', 'mid', 'long']
    elif cls == 'dmr':
        roles = ['vssm_auto', 'mid', 'long'] if key == 'vssm' else ['mid', 'long']
    elif cls == 'sniper':
        roles = ['snipe_long', 'snipe_aggro']
    elif cls == 'shotgun':
        roles = ['shot']
    else:
        roles = ['cqb']

    dflt = B.default_choice(w)
    role_band_hint = {'cqb': '近', 'mid': '中近', 'long': '远', 'snipe_long': '远', 'snipe_aggro': '中', 'shot': '近', 'vssm_auto': '近'}
    for role in roles:
        best, base_o, slots = B.optimize(w, role)
        sc, ch, cost, o = best
        prog, fkept = B.slot_progression(w, role, ch, base_o, slots)
        build_items = []
        skip = {'sight'} if cls == 'sniper' else {'sight', 'secondarysight'}
        for s in w['slots']:
            if s['id'] in skip:
                continue
            aid = ch.get(s['id'])
            if aid is None:
                continue
            nm, c, tp = B.name_of(w, aid)
            build_items.append({
                'slot': s['id'], 'slot_cn': B.SLOT_CN.get(s['id'], s['id']),
                'cn': nm, 'cost': c, 'default': aid == dflt.get(s['id'])
            })
        sight_rec = B.pick_sight(w, role_band_hint[role], cls)
        build_items.append({'slot': 'sight', 'slot_cn': '瞄具', 'cn': sight_rec, 'cost': B.SIGHT_COST, 'default': False})

        clean_prio = []
        downgrades = []
        for p in prog:
            if p['loss'] < -0.2:
                downgrades.append(f"{p['slot_cn']}换为{p['cn']}（省点数给核心槽位）")
                continue
            if p['loss'] < 0.4:
                continue
            clean_prio.append({
                'slot_cn': p['slot_cn'], 'cn': p['cn'], 'cost': p['cost'],
                'loss': p['loss'], 'steps': p['steps']
            })
        st_sum = B.summarize(o)
        if key == 'vssm' and role == 'vssm_auto':
            st_sum['ttk_0m'] = round(2 * o['cycle'])
        rec['builds'][role] = {
            'role_cn': ROLE_CN[role],
            'score': round(sc, 1),
            'cost': cost + B.SIGHT_COST,
            'stats': st_sum,
            'items': build_items,
            'prio': clean_prio,
            'factory_kept': fkept,
            'downgrades': downgrades
        }

    # Special attachment notes
    fn = []
    for s in w['slots']:
        for o in s['opts']:
            if o['cost'] <= 0 and o['id'] not in base_ids:
                continue
            for m in w['mods'].get(o['id'], []):
                if '射击模式' in m[0]:
                    extra = '（射速提至800RPM，0–9m 理论TTK 150ms）' if key == 'vssm' and '全自动' in str(m[2]) else ''
                    fn.append(f"{o['cn']}（{o['cost']}点）→ {m[2]}{extra}")
                if m[0] == 'CanFireWhileSprinting' and m[2] == 1:
                    fn.append(f"{o['cn']}（{o['cost']}点）→ 允许冲刺直接开火")
            if o['cn'] == '扩口弹匣井':
                fn.append(f"扩口弹匣井（{o['cost']}点）→ 允许开镜换弹 + 换弹加速6%")
    rec['notes'] = sorted(set(fn))
    return key, rec

def norm(vals, invert=False):
    lo, hi = min(vals.values()), max(vals.values())
    out = {}
    for k, v in vals.items():
        x = 50 if hi == lo else (v - lo) / (hi - lo) * 100
        out[k] = 100 - x if invert else x
    return out

def eff(r, stat, role_keys):
    b = r['base'].get(stat)
    pots = [r['builds'][x]['stats'].get(stat) for x in role_keys if x in r['builds'] and r['builds'][x]['stats'].get(stat) is not None]
    if b is None:
        return None
    return 0.5 * b + 0.5 * (max(pots) if pots else b)

def tier_of(rank, n):
    p = rank / n
    if p <= 0.15: return 'T0'
    if p <= 0.40: return 'T1'
    if p <= 0.75: return 'T2'
    return 'T3'

def classify_all(A):
    W = {
        '近':   {'ttk': .55, 'mob': .20, 'hip': .15, 'ctl': .10, 'prec': 0, 'v0': 0},
        '中近': {'ttk': .50, 'mob': .15, 'hip': 0, 'ctl': .20, 'prec': .15, 'v0': 0},
        '中':   {'ttk': .40, 'mob': 0, 'hip': 0, 'ctl': .30, 'prec': .20, 'v0': .10},
        '远':   {'ttk': .30, 'mob': 0, 'hip': 0, 'ctl': .30, 'prec': .25, 'v0': .15},
    }
    autos = [k for k in A if A[k]['clsId'] in AUTO]
    M = {}
    for b in BAND_KEYS:
        M['ttk_' + b] = norm({k: A[k]['bands'][b] for k in autos}, invert=True)
    M['ctl'] = norm({k: eff(A[k], 'control', ['mid', 'long']) for k in autos})
    M['prec'] = norm({k: A[k]['base']['precision_est'] or 0 for k in autos})
    M['mob'] = norm({k: eff(A[k], 'mobility', ['cqb']) for k in autos})
    M['hip'] = norm({k: eff(A[k], 'hipfire', ['cqb']) for k in autos})
    M['v0'] = norm({k: eff(A[k], 'v0', ['long', 'mid']) for k in autos})

    scores = {b: {} for b in BAND_KEYS}
    ranks = {b: {} for b in BAND_KEYS}
    for b in BAND_KEYS:
        wt = W[b]
        for k in autos:
            scores[b][k] = (wt['ttk'] * M['ttk_' + b][k] + wt['mob'] * M['mob'][k] + wt['hip'] * M['hip'][k] +
                            wt['ctl'] * M['ctl'][k] + wt['prec'] * M['prec'][k] + wt['v0'] * M['v0'][k])
        for i, k in enumerate(sorted(autos, key=lambda x: -scores[b][x])):
            ranks[b][k] = i + 1

    n = len(autos)
    for k in autos:
        pct = {b: 1 - (ranks[b][k] - 1) / (n - 1) for b in BAND_KEYS}
        best = max(BAND_KEYS, key=lambda b: (pct[b], -BAND_KEYS.index(b)))
        good = [b for b in BAND_KEYS if pct[b] >= 0.6]
        arch = ('全能主力型（' + '/'.join(good) + '）') if len(good) >= 3 else {
            '近': '近战爆发型', '中近': '中近主力型', '中': '中距压制型', '远': '远距激光型'
        }[best]
        m_dict = {x: round(M[x][k]) for x in ('ctl', 'prec', 'mob', 'hip', 'v0')}
        pros = [M_CN[x] for x in ('ctl', 'prec', 'mob', 'hip', 'v0') if m_dict[x] >= 70]
        cons = [M_CN[x] for x in ('ctl', 'prec', 'mob', 'hip', 'v0') if m_dict[x] <= 25]
        A[k]['cls_meta'] = {
            'group': 'auto', 'n': n, 'best': best, 'good': good, 'arch': arch,
            'primary_role': BAND_ROLE[best],
            'rank': {b: ranks[b][k] for b in BAND_KEYS},
            'tier': {b: tier_of(ranks[b][k], n) for b in BAND_KEYS},
            'm': m_dict, 'pros': pros, 'cons': cons
        }

    # DMRs
    dmrs = [k for k in A if A[k]['clsId'] == 'dmr']
    WD = {'中': {'ttk': .45, 'mob': .1, 'ctl': .2, 'prec': .15, 'v0': .1},
          '远': {'ttk': .35, 'mob': 0, 'ctl': .2, 'prec': .25, 'v0': .2}}
    MD = {
        'ttk_中': norm({k: A[k]['bands']['中'] for k in dmrs}, invert=True),
        'ttk_远': norm({k: A[k]['bands']['远'] for k in dmrs}, invert=True),
        'ctl': norm({k: eff(A[k], 'control', ['mid', 'long']) for k in dmrs}),
        'prec': norm({k: A[k]['base']['precision_est'] or 0 for k in dmrs}),
        'mob': norm({k: A[k]['base']['mobility'] or 0 for k in dmrs}),
        'v0': norm({k: eff(A[k], 'v0', ['long', 'mid']) for k in dmrs}),
    }
    drk = {'中': {}, '远': {}}
    for b in ('中', '远'):
        wt = WD[b]
        sc_b = {k: wt['ttk']*MD['ttk_'+b][k] + wt['mob']*MD['mob'][k] + wt['ctl']*MD['ctl'][k] + wt['prec']*MD['prec'][k] + wt['v0']*MD['v0'][k] for k in dmrs}
        for i, k in enumerate(sorted(dmrs, key=lambda x: -sc_b[x])):
            drk[b][k] = i + 1
    for k in dmrs:
        best = '中' if drk['中'][k] <= drk['远'][k] else '远'
        arch = '近中隐蔽特化（可改全自动）' if k == 'vssm' else ('中远连狙主力' if best == '中' else '远距精确射手')
        A[k]['cls_meta'] = {
            'group': 'dmr', 'n': len(dmrs), 'best': '近' if k == 'vssm' else best,
            'arch': arch,
            'primary_role': 'vssm_auto' if k == 'vssm' else ('mid' if best == '中' else 'long'),
            'rank': {'中': drk['中'][k], '远': drk['远'][k]},
            'tier': {'中': tier_of(drk['中'][k], len(dmrs)), '远': tier_of(drk['远'][k], len(dmrs)), '近': 'T0' if k == 'vssm' else 'T3'},
            'pros': [M_CN[x] for x in ('ctl', 'prec', 'mob', 'v0') if MD[x][k] >= 70],
            'cons': [M_CN[x] for x in ('ctl', 'prec', 'mob', 'v0') if MD[x][k] <= 25],
        }

    # Snipers
    snipers = [k for k in A if A[k]['clsId'] == 'sniper']
    for k in snipers:
        sw = A[k]['sweet_spot']
        hs = A[k]['hs_max']
        if k == 'minifix':
            arch = '中近快瞄轻狙（0–149m一枪头）'; best = '中'; role = 'snipe_aggro'; tier = 'T1'
        elif '150m+' in sw or '120m+' in sw:
            arch = f'超远距反器材重狙（甜区 {sw}）'; best = '远'; role = 'snipe_long'; tier = 'T1'
        else:
            arch = f'全距主力栓狙（胸口甜区 {sw}）'; best = '远'; role = 'snipe_long'; tier = 'T0' if A[k]['base']['v0'] >= 740 else 'T1'
        A[k]['cls_meta'] = {'group': 'sniper', 'best': best, 'arch': arch, 'primary_role': role, 'tier': {best: tier, '远': tier}}

    # Shotguns
    for k in [k for k in A if A[k]['clsId'] == 'shotgun']:
        b10 = A[k]['shot_pts']['10'][0]
        arch = '近战一枪致死霰弹' if b10 == 1 else '高容错连喷霰弹'
        tier = 'T0' if b10 == 1 else 'T1'
        A[k]['cls_meta'] = {'group': 'shotgun', 'best': '近', 'arch': arch, 'primary_role': 'shot', 'tier': {'近': tier}}

    # Sidearms
    sides = sorted([k for k in A if A[k]['clsId'] == 'sidearm'], key=lambda x: A[x]['bands']['近'])
    for i, k in enumerate(sides):
        t = 'T0' if i < 2 else ('T1' if i < 5 else 'T2')
        arch = '高伤左轮副武' if A[k]['bp'][0]['btk'] == 2 else ('全自动冲锋手枪' if A[k]['fire'] == '全自动' else '速射自卫手枪')
        A[k]['cls_meta'] = {'group': 'sidearm', 'best': '近', 'arch': arch, 'primary_role': 'cqb', 'tier': {'近': t}, 'rank': {'近': i + 1}}

def main():
    weapons = [w for w in engine.INDEX['weapons'] if w['clsId'] != 'pickup']
    A = {}
    with cf.ThreadPoolExecutor(6) as ex:
        for k, rec in ex.map(process_one, weapons):
            A[k] = rec
    # Keep original order
    ordered = {w['key']: A[w['key']] for w in weapons}
    classify_all(ordered)
    out_path = os.path.join(BASE, 'full_data.json')
    json.dump({'meta': {'date': engine.INDEX['date'], 'build': engine.INDEX['build'], 'count': len(ordered)}, 'weapons': ordered},
              open(out_path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('Saved full_data.json, size:', os.path.getsize(out_path))

if __name__ == '__main__':
    main()
