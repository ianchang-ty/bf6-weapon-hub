import json, math, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
import engine
from engine import compute, load, interp, TABLES, INDEX, EPS

BASE = engine.BASE
AUTO = ('ar', 'carbine', 'smg', 'lmg')
REQUIRED = ('barrel', 'magazine', 'ammo')
SIGHT_COST = 10
BANDS = [('近', 0, 15), ('中近', 15, 35), ('中', 35, 60), ('远', 60, 100)]
BAND_KEYS = ['近', '中近', '中', '远']
BAND_RANGE = {'近': '0–15m', '中近': '15–35m', '中': '35–60m', '远': '60m+'}
BAND_ROLE = {'近': 'cqb', '中近': 'mid', '中': 'mid', '远': 'long'}
ROLE_CN = {
    'cqb': '近战机动', 'mid': '中距控枪', 'long': '远距激光',
    'snipe_long': '远距架点狙', 'snipe_aggro': '中近冲锋狙',
    'shot': '近战霰弹', 'vssm_auto': '全自动特化(AS VAL)'
}
SLOT_CN = {
    'muzzle': '枪口', 'barrel': '枪管', 'rightrail': '右导轨', 'leftrail': '左导轨',
    'bottomrail': '下挂', 'toprail': '上导轨', 'sight': '瞄具',
    'secondarysight': '副瞄具/镜配件', 'magazine': '弹匣', 'ammo': '弹药', 'ergonomic': '人体工学'
}
SIGHT_MAG = {'近': (1.0, 1.25), '中近': (1.25, 1.75), '中': (1.75, 2.5), '远': (2.5, 3.5)}

def precision_est(w, o, S_amount, S_var):
    p = o.get('precision')
    if p is not None:
        return p
    rows = [r for r in (w.get('prec') or {}).get('rows', []) if not r[7]]
    if not rows:
        return None
    ips = o['disp_adsS_inc']; dur = o['recAds']['dur']; fac = o['recAds']['fac']
    best_ips = min(set(r[2] for r in rows), key=lambda v: abs(v - ips))
    rr = [r for r in rows if r[2] == best_ips]
    pairs = set((r[4], r[5]) for r in rr)
    bp = min(pairs, key=lambda pf: abs(pf[0] - dur) * 1000 + abs(pf[1] - fac))
    rr = [r for r in rr if (r[4], r[5]) == bp]
    vt = min(set(r[6] for r in rr), key=lambda v: abs(v - S_var))
    rr = sorted([r for r in rr if r[6] == vt], key=lambda r: r[3])
    lo, hi = rr[0], rr[-1]
    if S_amount <= lo[3]:
        return lo[1] + (S_amount - lo[3]) * ((rr[1][1] - lo[1]) if len(rr) > 1 else 0)
    if S_amount >= hi[3]:
        return hi[1] + (S_amount - hi[3]) * ((hi[1] - rr[-2][1]) if len(rr) > 1 else 0)
    for a, b in zip(rr, rr[1:]):
        if a[3] <= S_amount <= b[3]:
            return a[1] + (b[1] - a[1]) * (S_amount - a[3]) / max(1e-9, (b[3] - a[3]))
    return rr[0][1]

def stats(w, ids):
    o = compute(w, ids)
    h = 'Recoil.Zoomed.RecoilAmountMultiplierExponent'
    u = 'Recoil.Zoomed.RecoilDirectionVariationMultiplierExponent'
    o['precision_est'] = precision_est(
        w, o,
        (w['t'].get(h) or 0) + o['recAds']['amountTier'],
        (w['t'].get(u) or 0) + o['recAds']['varTier']
    )
    return o

def btk_ttk(o, d, part='upper_torso'):
    dm = interp(o['dmg'], d) * o['pellets'] * o['mult'].get(part, 1)
    if dm <= 0:
        return 99, 99999
    k = math.ceil(100 / dm - EPS)
    return k, (k - 1) * o['cycle']

def band_ttk(o, a, b, v0):
    vals = []
    for d in range(a, b + 1):
        k, t = btk_ttk(o, max(d, 0.5))
        vals.append(t + 1000 * d / max(v0, 1))
    return sum(vals) / len(vals)

def breakpoints(o):
    out, prev = [], None
    for d10 in range(0, 2001, 5):
        d = d10 / 10
        k, t = btk_ttk(o, max(d, 0.05))
        if prev is None or k != prev[0]:
            out.append([d, k, t])
            prev = (k, t)
    res = []
    for i, (d, k, t) in enumerate(out):
        end = out[i + 1][0] if i + 1 < len(out) else None
        res.append({'from': round(d), 'to': None if end is None else round(end), 'btk': k, 'ttk': round(t)})
    return res

ROLE_W = {
    'cqb':        {'mobility': 1.0, 'hipfire': 0.55, 'control': 0.4, 'precision': 0.25, 'v0': 0.0, 'mag': 0.55},
    'mid':        {'mobility': 0.25, 'hipfire': 0.05, 'control': 1.0, 'precision': 0.65, 'v0': 0.02, 'mag': 0.6},
    'long':       {'mobility': 0.1, 'hipfire': 0.0, 'control': 1.0, 'precision': 0.85, 'v0': 0.05, 'mag': 0.5},
    'snipe_long': {'mobility': 0.3, 'hipfire': 0.0, 'control': 0.15, 'precision': 0.0, 'v0': 0.12, 'mag': 0.4, 'sway': 25},
    'snipe_aggro':{'mobility': 1.3, 'hipfire': 0.1, 'control': 0.15, 'precision': 0.0, 'v0': 0.03, 'mag': 0.8, 'sway': 10},
    'shot':       {'mobility': 1.0, 'hipfire': 1.25, 'control': 0.3, 'precision': 0.0, 'v0': 0.0, 'mag': 1.2},
    'vssm_auto':  {'mobility': 0.6, 'hipfire': 0.3, 'control': 1.0, 'precision': 0.5, 'v0': 0.02, 'mag': 0.9},
}

def special_bonus(w, ids, role, opt_cn_map):
    cns = [opt_cn_map.get(i, '') for i in ids]
    b = 0.0
    if role == 'snipe_long':
        if 'DLC 枪栓' in cns: b += 40.0
        if '比赛级' in cns: b += 18.0
        if '测距仪' in cns: b += 16.0
        if '防眩光涂层' in cns: b += 12.0
        if any('消音器' in c for c in cns): b += 8.0
    elif role == 'snipe_aggro':
        if 'DLC 枪栓' in cns: b += 45.0
        if '防眩光涂层' in cns: b += 10.0
        if '比赛级' in cns: b += 6.0
    elif role in ('long', 'mid') and w['clsId'] == 'dmr':
        if '比赛级' in cns: b += 8.0
    elif role == 'cqb':
        for i in ids:
            if any(m[0] == 'CanFireWhileSprinting' and m[2] == 1 for m in w['mods'].get(i, [])):
                b += 6.0
    elif role == 'vssm_auto':
        if '折叠枪托' in cns: b += 80.0
    return b

def objective(w, o, base, role, ids, opt_cn_map):
    W = ROLE_W[role]
    s = 0.0
    for k in ('mobility', 'hipfire', 'control'):
        if o.get(k) is not None and base.get(k) is not None:
            s += W[k] * (o[k] - base[k])
    if o.get('precision_est') is not None and base.get('precision_est') is not None:
        s += W['precision'] * (o['precision_est'] - base['precision_est'])
    s += W['v0'] * (o['v0'] - base['v0'])
    dm = min(o['mag'], 46) - min(base['mag'], 46)
    s += W['mag'] * dm
    if 'sway' in W:
        s += W['sway'] * (base['sway'] - o['sway'])
    s += special_bonus(w, ids, role, opt_cn_map)
    return s

def default_choice(w):
    dd = {}
    dset = set(w.get('default_build') or [])
    for s in w['slots']:
        t = next((o for o in s['opts'] if o['id'] in dset), None)
        dd[s['id']] = t['id'] if t else None
    return dd

def slot_options(w, include_sec_sight=False):
    skip = {'sight'} if include_sec_sight else {'sight', 'secondarysight'}
    dset = set(w.get('default_build') or [])
    QUAL_KEEP = {'DLC 枪栓', '测距仪', '防眩光涂层', '扩口弹匣井'}
    slots = []
    for s in w['slots']:
        if s['id'] in skip:
            continue
        opts, seen = [], {}
        for o in s['opts']:
            cn = (o.get('cn') or '').strip()
            if not cn:
                continue
            if o['cost'] <= 0 and o['id'] not in dset:
                continue
            mods = w['mods'].get(o['id'])
            ammo_ov = (w.get('ammo') or {}).get(o['id'])
            if not mods and not ammo_ov and cn not in QUAL_KEEP and o['id'] not in dset:
                continue
            sig_obj = {'m': mods or [], 'q': cn if cn in QUAL_KEEP else '', 'a': ammo_ov or {}}
            sig = json.dumps(sig_obj, sort_keys=True, ensure_ascii=False)
            if sig in seen:
                prev = seen[sig]
                if o['cost'] < prev['cost'] or (o['cost'] == prev['cost'] and o['id'] in dset):
                    opts[opts.index(prev)] = o
                    seen[sig] = o
                continue
            seen[sig] = o
            opts.append(o)
        cand = [{'id': o['id'], 'cn': o['cn'], 'cost': o['cost'], 'type': o.get('type', ''), 'd': bool(o.get('d'))} for o in opts]
        if s['id'] not in REQUIRED:
            cand.append({'id': None, 'cn': '（空）', 'cost': 0, 'type': '', 'd': False})
        slots.append({'id': s['id'], 'opts': cand})
    return slots

def optimize(w, role, budget=None, beam=180):
    is_sniper = w['clsId'] == 'sniper'
    budget = (budget if budget is not None else w.get('budget', 100)) - SIGHT_COST
    slots = slot_options(w, include_sec_sight=is_sniper)
    dflt = default_choice(w)
    base_ids = list(w.get('default_build') or [])
    base = stats(w, base_ids)
    opt_cn_map = {o['id']: o['cn'] for s in w['slots'] for o in s['opts']}

    mag_floor = min(base['mag'], 50 if w['clsId'] == 'lmg' else (5 if is_sniper else 30))
    if w['clsId'] in ('dmr', 'shotgun', 'sidearm'):
        mag_floor = base['mag']
    for s in slots:
        if s['id'] == 'magazine':
            filt = []
            for opt in s['opts']:
                if opt['id']:
                    m = next((x[2] for x in w['mods'].get(opt['id'], []) if x[0] == 'Ammo.MagazineCapacity' and x[1] == '='),
                             base['mag'] if opt['id'] in base_ids else base['mag'])
                    if m >= mag_floor:
                        filt.append(opt)
            if filt:
                s['opts'] = filt

    cheapest = {s['id']: min(s['opts'], key=lambda x: x['cost']) for s in slots}
    def filler(sid):
        return cheapest[sid] if sid in REQUIRED else {'id': None, 'cost': 0}

    PRIORITY_FIRST = {'ergonomic': 0, 'ammo': 1, 'secondarysight': 2, 'leftrail': 3}
    order = sorted(slots, key=lambda s: (PRIORITY_FIRST.get(s['id'], 10), -len(s['opts'])))
    states = [({}, 0)]
    for s in order:
        nxt = []
        for ch, cost in states:
            for opt in s['opts']:
                c2 = cost + opt['cost']
                rest = sum(filler(x['id'])['cost'] for x in order if x['id'] not in ch and x['id'] != s['id'])
                if c2 + rest > budget:
                    continue
                ch2 = dict(ch); ch2[s['id']] = opt['id']
                full = dict(ch2)
                for x in order:
                    if x['id'] not in full:
                        full[x['id']] = filler(x['id'])['id']
                ids = [v for v in full.values() if v]
                if dflt.get('sight'):
                    ids.append(dflt['sight'])
                o = stats(w, ids)
                nxt.append((objective(w, o, base, role, ids, opt_cn_map), ch2, c2))
        nxt.sort(key=lambda t: (-round(t[0], 6), t[2]))
        out, seen = [], set()
        for sc, ch2, c2 in nxt:
            key = tuple(sorted((k, v or '') for k, v in ch2.items()))
            if key in seen:
                continue
            seen.add(key); out.append((ch2, c2))
            if len(out) >= beam:
                break
        states = out

    best = None
    for ch, cost in states:
        ids = [v for v in ch.values() if v] + ([dflt['sight']] if dflt.get('sight') else [])
        o = stats(w, ids)
        sc = objective(w, o, base, role, ids, opt_cn_map)
        if best is None or sc > best[0] + 1e-9 or (abs(sc - best[0]) < 1e-9 and cost < best[2]):
            best = (sc, ch, cost, o)
    return best, base, slots

def slot_progression(w, role, choice, base, slots):
    dflt = default_choice(w)
    sight = dflt.get('sight')
    opt_cn_map = {o['id']: o['cn'] for s in w['slots'] for o in s['opts']}
    all_slot_opts = {s['id']: s['opts'] for s in w['slots']}

    def score(ch):
        ids = [v for v in ch.values() if v] + ([sight] if sight else [])
        return objective(w, stats(w, ids), base, role, ids, opt_cn_map)

    full = score(choice)
    res = []
    factory_kept = []

    for s in slots:
        sid = s['id']
        cur = choice.get(sid)
        d_id = dflt.get(sid)
        if cur == d_id:
            if cur is not None:
                nm, dc, _ = name_of(w, cur)
                if dc >= 15 or sid in ('barrel', 'bottomrail', 'leftrail'):
                    factory_kept.append({'slot': sid, 'slot_cn': SLOT_CN.get(sid, sid), 'cn': nm, 'cost': dc})
            continue
        alt = dict(choice)
        alt[sid] = d_id if (d_id or sid not in REQUIRED) else cur
        loss = full - score(alt)
        cur_nm, cur_cost, _ = name_of(w, cur)

        # Find genuine lower-or-equal-cost stepping stones in the same slot
        steps = []
        if cur is not None and loss > 0.5:
            seen_cn = {cur_nm}
            if d_id:
                seen_cn.add(name_of(w, d_id)[0])
            for raw_o in all_slot_opts.get(sid, []):
                oid = raw_o['id']
                ocn = (raw_o.get('cn') or '').strip()
                ocost = raw_o['cost']
                if not ocn or ocn in seen_cn or ocost <= 0 or ocost > cur_cost:
                    continue
                # Must fit if swapped into default build or current build without exceeding budget by much
                t = dict(alt); t[sid] = oid
                gain = score(t) - score(alt)
                base_gain = score(dict(alt, **{sid: cur})) - score(alt)
                if base_gain <= 0.2:
                    continue
                ratio = gain / base_gain
                if 0.35 <= ratio <= 1.05:
                    seen_cn.add(ocn)
                    steps.append((ocost, round(min(ratio, 1.0) * 100), ocn))
            steps.sort(key=lambda x: (x[0], -x[1]))
            # Keep clean monotonic progression (higher cost must give higher or distinct tier)
            clean_steps = []
            best_pct = 0
            for oc, pct, ocn in steps:
                if oc == cur_cost and pct < 85:
                    continue
                if pct > best_pct + 4:
                    clean_steps.append({'cn': ocn, 'cost': oc, 'kept': pct})
                    best_pct = pct
            steps = clean_steps[:3]

        res.append({
            'slot': sid, 'slot_cn': SLOT_CN.get(sid, sid),
            'id': cur, 'cn': '拆掉原厂件（省点数）' if cur is None else cur_nm,
            'cost': cur_cost, 'loss': round(loss, 1),
            'default_cn': name_of(w, d_id)[0] if d_id else '无',
            'steps': steps
        })
    res.sort(key=lambda r: -r['loss'])
    return res, factory_kept

def name_of(w, aid):
    if aid is None:
        return '（空）', 0, ''
    for s in w['slots']:
        for o in s['opts']:
            if o['id'] == aid:
                return o['cn'], o['cost'], o.get('type', '')
    return '（空）', 0, ''

def pick_sight(w, band, cls_id):
    if cls_id == 'sniper':
        return '6x–10x 狙击镜' if band == '远' else '3.5x–6x 中高倍镜'
    lo, hi = SIGHT_MAG.get(band, (1.0, 1.5))
    s = next((s for s in w['slots'] if s['id'] == 'sight'), None)
    if not s:
        return '红点 1.00x'
    cands = []
    for o in s['opts']:
        m = re.search(r'(\d\.\d\d) 倍', o['cn'])
        if m and '热成像' not in o.get('type', '') and not w['mods'].get(o['id']):
            mag = float(m.group(1))
            if lo <= mag <= hi:
                cands.append((mag, o['cn'], o['cost']))
    if not cands:
        return '机械瞄具/红点'
    cands.sort()
    return f"{cands[-1][1]}" if band == '远' else f"{cands[0][1]}"

def summarize(o):
    return {
        k: (round(o[k], 2) if isinstance(o.get(k), float) else o.get(k))
        for k in ('control', 'hipfire', 'mobility', 'precision_est', 'adsTime', 'v0', 'rpm', 'mag', 'sway', 'reloadTac', 'sprintFire', 'adsMove')
    }

if __name__ == '__main__':
    for k in ('pkm', 'hk433', 'm2010esr', 'minifix', 'vssm'):
        w = load(k)
        roles = ['snipe_long', 'snipe_aggro'] if w['clsId'] == 'sniper' else (['vssm_auto', 'mid'] if k == 'vssm' else ['mid', 'cqb'])
        for r in roles:
            best, base, slots = optimize(w, r)
            sc, ch, cost, o = best
            prog, fkept = slot_progression(w, r, ch, base, slots)
            print(f"=== {w['name']} [{r}] {cost+10}pts score={sc:.1f} ===")
            print("  build:", [(SLOT_CN[s], name_of(w, v)[0], name_of(w, v)[1]) for s, v in ch.items() if v])
            print("  factory_kept:", fkept)
            for p in prog[:4]:
                print("  prio:", p['slot_cn'], p['cn'], p['cost'], 'loss=', p['loss'], 'steps=', p['steps'])
