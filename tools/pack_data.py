"""
Packs BF6 weapon export & swap-yield analysis JSON files into:
1. data/mobile_data.json & mobile-pwa/data.js (compact read-only package for mobile PWA & Android APK)
2. data/desktop_bundle.json.gz (full gunsmith + precomputed analysis + swap-yield bundle for Windows desktop .exe)

Usage:
  python tools/pack_data.py [raw-export-dir] [yield-json-path]
  (Defaults to the latest snapshot under data/raw/bf6/ and matching data/yield/bf6/<build>.json)
"""
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

USED_T_KEYS = {
    'UnzoomedMinAnglesArrayIndex', 'MovingZoomedMinAnglesArrayIndex',
    'WeaponZoomTransitionIndex', 'AnimationZoomSettingsIndex',
    'WeaponZoomedMoveSpeedMultiplierIndex', 'SprintSettingsIndex', 'WeaponDeployTimeIndex',
    'CanFireWhileSprinting', 'Shot.DamageProtectionMultiplierIndex',
    'Shot.DamagePenetrationMultiplierIndex', 'Shot.InitialSpeed.z',
    'Ammo.MagazineCapacity', 'Ammo.NumberOfMagazines',
    'ReloadInfoArray[0].ReloadTimeBulletsLeft', 'ReloadInfoArray[1].ReloadTime',
    'spot.2D', 'spot.3D', 'sway',
    'DispersionBehavior.Zoomed.Stationary.IncreasePerShot',
    'DispersionBehavior.Unzoomed.Stationary.IncreasePerShot',
    'Recoil.Zoomed.RecoilAmount', 'Recoil.Zoomed.RecoilAmountMultiplier',
    'Recoil.Zoomed.RecoilAmountMultiplierExponent', 'Recoil.Zoomed.RecoilDirection',
    'Recoil.Zoomed.RecoilDirectionVariation', 'Recoil.Zoomed.RecoilDirectionVariationMultiplier',
    'Recoil.Zoomed.RecoilDirectionVariationMultiplierExponent',
    'Recoil.Zoomed.RecoilDuration', 'Recoil.Zoomed.RecoilDecreaseFactor',
}


def _latest_raw_dir():
    base = os.path.join(ROOT, 'data', 'raw', 'bf6')
    if not os.path.isdir(base):
        sys.exit('No snapshot under data/raw/bf6/; run: python -m lab fetch bf6')
    snaps = sorted(x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x)))
    if not snaps:
        sys.exit('No snapshot under data/raw/bf6/; run: python -m lab fetch bf6')
    return os.path.join(base, snaps[-1])


def _slim_yield_weapon(yw):
    sw = yw.get('swaps', [])
    free = [s for s in sw if s['kind'] == 'free'][:5]
    buy = sorted([s for s in sw if s['kind'] == 'buy' and s.get('yield')], key=lambda s: -s['yield'])[:6]
    bad = sorted([s for s in sw if s['kind'] == 'bad' and s['d_cost'] > 0], key=lambda s: -s['d_ms'])[:4]
    pick = lambda s: [s['slot_name'], s['name'], s['d_cost'], s['d_ms'], s['yield']]
    return {
        'pf': yw['profile'],
        's0': yw['stock']['score'],
        's1': yw['best']['score'],
        'g': yw['best']['gain_pct'],
        'c0': yw['stock']['curve'],
        'c1': yw['best']['curve'],
        'cost': yw['best']['cost'],
        'bud': yw['budget'] - yw['reserved'],
        'fx': [[f['name'], f['cost']] for f in yw.get('fixed', [])],
        'it': [
            [i['slot_name'], i['name'], i['cost'], 1 if i.get('stock') else 0, 1 if i.get('stable') else 0, i['slot']]
            for i in yw['best']['items']
        ],
        'ct': {c['slot']: [c['ms'], c['per_pt']] for c in yw.get('contribution', [])},
        'path': [
            [p['slot_name'], p['name'], p['d_cost'], p['gain_ms'], p['yield'], p['total_cost']]
            for p in yw.get('path', [])
        ],
        'mg': [
            [
                m['name'], m['mag'], m['ads'], m['reload'], m['band_ms'],
                1 if m.get('chosen') else 0, 1 if m.get('stock') else 0,
                1 if m.get('heavy') else 0, 1 if m.get('fits') else 0
            ]
            for m in yw.get('mags', [])
        ],
        'free': [pick(s) for s in free],
        'buy': [pick(s) for s in buy],
        'bad': [pick(s) for s in bad],
        'ro': [
            [
                r['name'], r['score'], r['stock_score'], r['gain_pct'], r['cost'],
                [[i['slot_name'], i['name'], i['cost'], 1 if i.get('stock') else 0] for i in r['items']],
                r['bands']
            ]
            for r in yw.get('roles', [])
        ],
        'q': yw.get('qualitative', []),
    }


def pack(raw_dir=None, yield_path=None):
    src = os.path.abspath(raw_dir) if raw_dir else _latest_raw_dir()
    full_path = os.path.join(src, 'full_data.json')
    if not os.path.exists(full_path):
        sys.exit('Missing full_data.json in snapshot; run: python -m lab guide bf6')
    full = json.load(open(full_path, encoding='utf-8'))
    tables = json.load(open(os.path.join(src, 'tables.json'), encoding='utf-8'))['tables']

    build = full['meta']['build']
    yp = os.path.abspath(yield_path) if yield_path else os.path.join(ROOT, 'data', 'yield', 'bf6', f'{build}.json')
    yield_by_key = {}
    yield_meta = None
    yield_insights = None
    if os.path.exists(yp):
        from lab.report import insights
        yres = json.load(open(yp, encoding='utf-8'))
        for yw in yres.get('weapons', []):
            yield_by_key[yw['key']] = _slim_yield_weapon(yw)
        ym = yres['meta']
        yield_meta = {
            'd': ym['distances'],
            'prior': ym['prior'],
            'bands': ym['bands'],
            'skill': ym['combat']['skill'],
            'radius': ym['combat']['target_radius_m'],
            'ref': yres.get('class_ref', {}),
        }
        yield_insights = insights.build(yres)

    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'mobile-pwa'), exist_ok=True)

    mobile_weapons = []
    for k, w in full['weapons'].items():
        cm = w.get('cls_meta', {})
        bds = {}
        for rk, bd in w['builds'].items():
            bds[rk] = {
                'rc': bd['role_cn'],
                'c': bd['cost'],
                'st': bd['stats'],
                'it': bd['items'],
                'fk': bd.get('factory_kept', []),
                'pr': bd.get('prio', []),
                'dg': bd.get('downgrades', [])
            }
        entry = {
            'key': k,
            'name': w['name'],
            'en': w['en'],
            'cls': w['cls'],
            'clsId': w['clsId'],
            'labs': w['labs'],
            'fire': w['fire'],
            'burst': w.get('burst'),
            'budget': w['budget'],
            'base': w['base'],
            'bp': w['bp'],
            'bands': w['bands'],
            'sweet_spot': w.get('sweet_spot'),
            'hs_max': w.get('hs_max'),
            'cycle_s': w.get('cycle_s'),
            'ammo_cmp': w.get('ammo_cmp'),
            'notes': w.get('notes', []),
            'meta': cm,
            'builds': bds,
        }
        if k in yield_by_key:
            entry['yield'] = yield_by_key[k]
        mobile_weapons.append(entry)

    mobile_payload = {'meta': full['meta'], 'weapons': mobile_weapons}
    if yield_meta is not None:
        mobile_payload['yield_meta'] = yield_meta
        mobile_payload['yield_insights'] = yield_insights

    mobile_json_str = json.dumps(mobile_payload, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(ROOT, 'data', 'mobile_data.json'), 'w', encoding='utf-8').write(mobile_json_str)
    open(os.path.join(ROOT, 'mobile-pwa', 'data.js'), 'w', encoding='utf-8').write(
        'window.BF6_DATA=' + mobile_json_str + ';\n'
    )
    sw_path = os.path.join(ROOT, 'mobile-pwa', 'sw.js')
    if os.path.exists(sw_path):
        sw_txt = open(sw_path, encoding='utf-8').read()
        sw_new = re.sub(
            r"const CACHE_NAME = '[^']*';",
            f"const CACHE_NAME = 'bf6-weapon-hub-v2-{build}';",
            sw_txt,
            count=1,
        )
        if sw_new != sw_txt:
            open(sw_path, 'w', encoding='utf-8').write(sw_new)

    raw_weapons = {}
    for w_entry in mobile_weapons:
        k = w_entry['key']
        rw = json.load(open(os.path.join(src, 'w', f'{k}.json'), encoding='utf-8'))
        dset = set(rw.get('default_build') or [])
        clean_slots = []
        for s in rw.get('slots', []):
            opts = []
            for o in s.get('opts', []):
                cn = (o.get('cn') or '').strip()
                if not cn:
                    continue
                if o['cost'] <= 0 and o['id'] not in dset:
                    continue
                opts.append({
                    'id': o['id'],
                    'cn': cn,
                    'type': o.get('type', ''),
                    'cost': o['cost'],
                    'd': bool(o.get('d')),
                    'desc': o.get('desc', '')
                })
            if opts:
                clean_slots.append({'id': s['id'], 'opts': opts})

        slim_t = {tk: tv for tk, tv in rw.get('t', {}).items() if tk in USED_T_KEYS}
        raw_weapons[k] = {
            'deploy': rw.get('deploy', 'dta_weapons'),
            'rof': rw.get('rof', 600),
            'cycle_ms': rw.get('cycle_ms', 100),
            'bolt': bool(rw.get('bolt')),
            'pellet_disp': rw.get('pellet_disp'),
            'pellets': rw.get('pellets', 1),
            'dmg': rw.get('dmg', []),
            'mult': rw.get('mult', {}),
            'default_build': rw.get('default_build', []),
            't': slim_t,
            'ammo': rw.get('ammo', {}),
            'mods': rw.get('mods', {}),
            'prec': (rw.get('prec') or {}).get('rows', []),
            'slots': clean_slots
        }

    desktop_payload = {
        'meta': full['meta'],
        'tables': tables,
        'weapons': mobile_weapons,
        'gunsmith': raw_weapons,
    }
    if yield_meta is not None:
        desktop_payload['yield_meta'] = yield_meta
        desktop_payload['yield_insights'] = yield_insights

    desktop_bytes = json.dumps(desktop_payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    gz_path = os.path.join(ROOT, 'data', 'desktop_bundle.json.gz')
    with gzip.GzipFile(gz_path, 'wb', mtime=0) as gz:
        gz.write(desktop_bytes)

    rel_mobile = os.path.relpath(os.path.join(ROOT, 'data', 'mobile_data.json'), ROOT).replace('\\', '/')
    rel_gz = os.path.relpath(gz_path, ROOT).replace('\\', '/')
    print(f"{rel_mobile}: {len(mobile_json_str):,} chars (build {build}, yield={len(yield_by_key)} weapons)")
    print(f"{rel_gz}: {len(desktop_bytes):,} bytes -> gzipped: {os.path.getsize(gz_path):,} bytes")


def main():
    raw_dir = sys.argv[1] if len(sys.argv) > 1 else None
    yield_path = sys.argv[2] if len(sys.argv) > 2 else None
    pack(raw_dir, yield_path)


if __name__ == '__main__':
    main()
