"""Python port of BF6 Tracker gunsmith stat engine (public web gunsmith formulas)."""
import json, math, os, glob
BASE = os.environ.get('BF6_SNAPSHOT') or os.path.dirname(os.path.abspath(__file__))
TABLES = json.load(open(os.path.join(BASE, 'tables.json'), encoding='utf-8'))['tables']
INDEX = json.load(open(os.path.join(BASE, 'index.json'), encoding='utf-8'))
COND_MAP = {'开启激光时': 'laser', '开启灯光时': 'light', '架设脚架时': 'bipod', '架设两脚架时': 'bipod', '架设握把脚架时': 'bipod'}
DEFAULT_COND = {'laser': True, 'light': True, 'bipod': False}
EPS = 1e-9

def load(key):
    return json.load(open(os.path.join(BASE, 'w', f'{key}.json'), encoding='utf-8'))

def clamp_idx(e, n):
    return max(0, min(n - 1, e))

def interp(dmg, x):
    if not dmg:
        return 0
    if x <= dmg[0][0]:
        return dmg[0][1]
    for s in range(len(dmg) - 1):
        t, i = dmg[s], dmg[s + 1]
        if t[0] <= x < i[0]:
            return i[1] if i[0] == t[0] else t[1] + (i[1] - t[1]) * (x - t[0]) / (i[0] - t[0])
    return dmg[-1][1]

def disp_block(a, zoom, mv):
    t = f'DispersionBehavior.{zoom}.{mv}.'
    return {'inc': a(t + 'IncreasePerShot', 0), 'coef': a(t + 'FiringDecreaseCoefficient', 0),
            'off': a(t + 'FiringDecreaseOffset', 0)}

def recoil_block(a, S, zoom):
    t = f'Recoil.{zoom}.'
    ie = t + 'RecoilAmountMultiplierExponent'
    he = t + 'RecoilDirectionVariationMultiplierExponent'
    u = a(t + 'RecoilAmount', 0); d = a(t + 'RecoilAmountMultiplier', 1); M = a(ie, 0)
    m = a(t + 'RecoilDirectionVariation', 0); x = a(t + 'RecoilDirectionVariationMultiplier', 1); f = a(he, 0)
    return {'amount': u * d ** (M + S(ie)), 'amountTier': S(ie), 'dir': a(t + 'RecoilDirection', 0),
            'var': m * x ** (f + S(he)), 'varTier': S(he), 'dur': a(t + 'RecoilDuration', 0.025),
            'fac': a(t + 'RecoilDecreaseFactor', 0)}

def precision_lookup(w, o, base_t, S):
    if not w.get('prec') or not w['prec'].get('rows'):
        return None
    h = 'Recoil.Zoomed.RecoilAmountMultiplierExponent'
    u = 'Recoil.Zoomed.RecoilDirectionVariationMultiplierExponent'
    d = [o['rpm'], None, o['disp_adsS_inc'], (base_t.get(h) or 0) + S(h), o['recAds']['dur'], o['recAds']['fac'], (base_t.get(u) or 0) + S(u)]
    rows = w['prec']['rows']
    m = [r for r in rows if not r[7]]
    xr = [r for r in rows if r[7]]
    def f(c, g, A):
        return c == -1 or abs(c - g) <= A * max(1, abs(g))
    def sel(A):
        return [g for g in m if (w.get('bolt') or f(g[0], d[0], A)) and f(g[2], d[2], A) and g[3] == d[3] and f(g[4], d[4], A) and f(g[5], d[5], A) and g[6] == d[6]]
    def same(c):
        return len(c) and all(round(g[1]) == round(c[0][1]) for g in c)
    o_ = sel(1e-4)
    if o_ and same(o_):
        return o_[0][1]
    if not o_:
        o_ = sel(0.002)
        if same(o_):
            return o_[0][1]
    if len(m) == 1:
        return m[0][1]
    if not m and len(xr) == 1:
        return xr[0][1]
    return None

def compute(w, ids, cond=DEFAULT_COND):
    n = TABLES
    i = w['t']
    h, u, d, M = {}, {}, {}, {}
    slot_of = {}
    for s in w.get('slots', []):
        for p in s['opts']:
            slot_of[p['id']] = s['id']
    f_ammo_hip = 0
    for r in ids:
        for p in w['mods'].get(r, []):
            l, D, b, E = p
            if E and not cond.get(COND_MAP.get(E, E)):
                continue
            if not isinstance(b, (int, float)) and D != '=':
                continue
            if D == '+档':
                h[l] = h.get(l, 0) + b
            elif D == '×':
                u[l] = u.get(l, 1) * b
            elif D == '÷':
                u[l] = u.get(l, 1) / b
            elif D == '=':
                d[l] = b
            elif D == '+':
                M[l] = M.get(l, 0) + b
            if slot_of.get(r) == 'ammo' and l == 'UnzoomedMinAnglesArrayIndex':
                f_ammo_hip += b
    def a(r, p=None):
        l = d[r] if r in d else (i[r] if r in i else p)
        if isinstance(l, (int, float)) and not isinstance(l, bool):
            if r in M:
                l += M[r]
            if r in u:
                l *= u[r]
        return l
    S = lambda r: h.get(r, 0)
    o = {}
    o['recAds'] = recoil_block(a, S, 'Zoomed')
    o['recHip'] = recoil_block(a, S, 'Unzoomed')
    c = i.get('UnzoomedMinAnglesArrayIndex')
    g = i.get('MovingZoomedMinAnglesArrayIndex')
    A = None if c is None else clamp_idx(c + S('UnzoomedMinAnglesArrayIndex'), len(n['hda_s']))
    N = None if g is None else clamp_idx(g + S('MovingZoomedMinAnglesArrayIndex'), len(n['zda']))
    o['disp_adsS_inc'] = a('DispersionBehavior.Zoomed.Stationary.IncreasePerShot', 0)
    o['ads_move_spread'] = None if N is None else n['zda'][N]
    o['hip_spread'] = None if A is None else n['hda_s'][A]
    dep_tbl = n.get(w.get('deploy')) or n['dta_weapons']
    def z(r, L):
        return None if i.get(r) is None else clamp_idx(i[r] + S(r), L)
    idx = {'hip': A, 'zda': N, 'zt': z('WeaponZoomTransitionIndex', len(n['ida'])),
           'anim': None if i.get('AnimationZoomSettingsIndex') is None else clamp_idx(i['AnimationZoomSettingsIndex'] + S('WeaponZoomTransitionIndex'), len(n['ida'])),
           'ms': z('WeaponZoomedMoveSpeedMultiplierIndex', len(n['msa'])),
           'spr': z('SprintSettingsIndex', len(n['ssa'])),
           'dep': z('WeaponDeployTimeIndex', len(dep_tbl))}
    o['idx'] = idx
    o['adsTime'] = None if idx['zt'] is None else n['ida'][idx['zt']] + 1 / 60
    o['adsMove'] = None if idx['ms'] is None else n['msa'][idx['ms']]
    o['sprintFire'] = None if idx['spr'] is None else n['ssa'][idx['spr']]
    o['deploy'] = None if idx['dep'] is None else dep_tbl[idx['dep']]
    o['fireSprint'] = 1 if a('CanFireWhileSprinting', 0) else 0
    ammo = w.get('ammo') or {}
    F = next((r for r in ids if r in ammo and ammo[r].get('swap')), None) or next((r for r in ids if r in ammo), None)
    y = ammo[F] if F else None
    o['ammoId'] = F
    o['dmg'] = (y and y.get('dmg')) or w['dmg']
    o['mult'] = dict((y and y.get('mult')) or w['mult'])
    o['pellets'] = (y and y.get('pellets')) or w.get('pellets') or 1
    o['hsIdx'] = clamp_idx(a('Shot.DamageProtectionMultiplierIndex', 0) + S('Shot.DamageProtectionMultiplierIndex'), len(n['hs']))
    o['mult']['head'] = n['hs'][o['hsIdx']]
    o['pen'] = n['pen'][clamp_idx(a('Shot.DamagePenetrationMultiplierIndex', 0) + S('Shot.DamagePenetrationMultiplierIndex'), len(n['pen']))]
    o['v0'] = a('Shot.InitialSpeed.z', 0)
    o['mag'] = a('Ammo.MagazineCapacity', 0)
    o['reloadTac'] = a('ReloadInfoArray[0].ReloadTimeBulletsLeft', 0)
    o['reloadEmpty'] = a('ReloadInfoArray[1].ReloadTime', 0)
    o['spot2'] = a('spot.2D', 150); o['spot3'] = a('spot.3D', 54)
    o['sway'] = a('sway', 1)
    o['regen'] = a('Shot 回血延迟(FFD+0x1d4)', 5)
    P = w['fire']; U = w['cycle_ms']
    for r in ids:
        for p in w['mods'].get(r, []):
            if '射击模式' in p[0] and isinstance(p[2], str) and p[2].startswith('全自动'):
                P = '全自动'; U = 60000 / w['rof']
    o['fire'] = P; o['cycle'] = U; o['rpm'] = 60000 / U
    C = o['recAds']
    Z = C['var'] * math.pi / 180
    sinc = math.sin(Z) / Z if Z > 0 else 1
    o['control'] = 96 / (1.1 * C['amount'] * sinc + 0.75) ** 2.25 + 4
    if c is not None:
        shotgun = w['clsId'] == 'shotgun'
        p = clamp_idx(c + S('UnzoomedMinAnglesArrayIndex') - (0 if shotgun else f_ammo_hip), len(n['hipfire']))
        l = n['hipfire'][p] + ((w.get('pellet_disp') or 0) if shotgun else 0)
        D = min(100, 10 * math.sqrt(0.425 / math.tan(1.25 * l * math.pi / 180) * 83.33333587646484 / 40.92409896850586))
        b = 'DispersionBehavior.Unzoomed.Stationary.IncreasePerShot'
        E = math.sqrt(1.2) if abs(a(b, 0) - (i.get(b) or 0)) > 1e-9 else 1
        o['hipfire'] = min(100, D * E)
    else:
        o['hipfire'] = None
    if any(idx[k] is None for k in ('dep', 'anim', 'spr', 'ms', 'zda')):
        o['mobility'] = None
    else:
        o['mobility'] = idx['dep'] + 4 * idx['anim'] + idx['spr'] + 2 * idx['ms'] + 4 * idx['zda'] + 4 * o['fireSprint']
    o['precision'] = precision_lookup(w, o, i, S)
    return o

def btk(dmg_per_shot, mult):
    e = dmg_per_shot * mult['upper_torso']
    return math.ceil(100 / e - EPS)

def ttk_at(w, o, dist, part='upper_torso'):
    dm = interp(o['dmg'], dist) * o['pellets']
    per = dm * o['mult'].get(part, 1)
    k = math.ceil(100 / per - EPS)
    return k, (k - 1) * o['cycle']

def default_ids(w):
    return list(w.get('default_build') or [])

if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    for key in sys.argv[1:] or ['pkm']:
        w = load(key)
        o = compute(w, default_ids(w))
        print(key, w['name'], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in o.items() if k in ('control', 'hipfire', 'mobility', 'precision', 'adsTime', 'v0', 'rpm', 'mag')})
