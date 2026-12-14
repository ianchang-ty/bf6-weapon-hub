"""Command line entry:  python -m lab <command> ...

  fetch    <game>                    download the current data into data/raw/<game>/<build>/
  analyze  <game> [--snap BUILD]     swap-yield analysis -> data/yield + docs/reports
  diff     <game> OLD NEW            patch diff between two snapshots
  guide    <game> [--snap BUILD]     refresh the classic weapon guide (BF6 only)
  pack     <game> [--snap BUILD]     pack mobile PWA & Windows desktop data bundles (BF6 only)
  update   <game>                    fetch + analyze + diff + guide + pack app bundles
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rel(p: str) -> str:
    return os.path.relpath(p, ROOT).replace("\\", "/")


def cfg_for(game: str, override: str = None) -> dict:
    cfg = json.load(open(os.path.join(ROOT, "configs", f"{game}.json"), encoding="utf-8"))
    if override:
        cfg = _merge(cfg, json.load(open(override, encoding="utf-8")))
    return cfg


def _merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def snaps(game: str):
    d = os.path.join(ROOT, "data", "raw", game)
    return sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))) if os.path.isdir(d) else []


def snap_dir(game: str, build: str = None) -> str:
    s = snaps(game)
    if not s:
        sys.exit(f"no snapshot for {game}; run: python -m lab fetch {game}")
    b = build or s[-1]
    return os.path.join(ROOT, "data", "raw", game, b)


def result_path(game: str, build: str) -> str:
    return os.path.join(ROOT, "data", "yield", game, f"{build}.json")


def report_dir(game: str, build: str) -> str:
    return os.path.join(ROOT, "docs", "reports", game, build)


def cmd_fetch(a):
    from .adapters import fetcher
    f = fetcher(a.game)
    if not f:
        sys.exit(f"{a.game} has no online source; put files under data/raw/{a.game}/<version>/")
    out = f(os.path.join(ROOT, "data", "raw", a.game))
    print("snapshot:", rel(out))
    return out


def _patch_summary(game: str, build: str, res: dict):
    from collections import Counter
    from .report import diff
    all_snaps = snaps(game)
    prevs = [b for b in all_snaps if b < build]
    if not prevs:
        return None
    prev_b = prevs[-1]
    prev_rp = result_path(game, prev_b)
    if not os.path.exists(prev_rp):
        return None
    with open(prev_rp, encoding="utf-8") as f:
        prev_res = json.load(f)
    rd = diff.result_diff(prev_res, res)
    moved = [r for r in rd if abs(r["d_best_pct"]) >= 0.5 or r["band_old"] != r["band_new"]]
    common_list = []
    if prev_b in all_snaps and build in all_snaps:
        dd = diff.data_diff(snap_dir(game, prev_b), snap_dir(game, build))
        cnt = Counter(
            (a["name"], a["change"])
            for w in dd["weapons"].values() for a in w["attachments"]
            if a["change"] in ("新增", "移除")
        )
        common_list = [f"{c}「{n}」（{cnt[(n, c)]}把枪）" for n, c in sorted(k for k, v in cnt.items() if v >= 5)]
    return {
        "old_date": prev_res["meta"]["date"],
        "new_date": res["meta"]["date"],
        "old_build": prev_b,
        "new_build": build,
        "moved": moved,
        "common": common_list,
    }


def _write_archive_index(game: str, cfg: dict):
    from .report import archive_md
    yd = os.path.join(ROOT, "data", "yield", game)
    rr = os.path.join(ROOT, "docs", "reports", game)
    if not os.path.isdir(yd):
        return
    os.makedirs(rr, exist_ok=True)
    idx_path = os.path.join(rr, "README.md")
    with open(idx_path, "w", encoding="utf-8") as f:
        f.write(archive_md.render(game, yd, rr, cfg))


def cmd_analyze(a):
    from . import run
    from .report import hall_html, yield_md
    cfg = cfg_for(a.game, getattr(a, "config", None))
    if getattr(a, "skill", None) is not None:
        cfg.setdefault("combat", {})["skill"] = a.skill
    if getattr(a, "level", None) is not None:
        cfg["player_level"] = a.level
    sd = snap_dir(a.game, a.snap)
    build = os.path.basename(sd)
    tag = "".join(f"_{k}{v}" for k, v in (("skill", getattr(a, "skill", None)), ("lv", getattr(a, "level", None))) if v is not None)
    res = run.run(a.game, sd, cfg, workers=a.workers)
    rp = result_path(a.game, build + tag)
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    with open(rp, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    all_s = snaps(a.game)
    is_latest = (not all_s) or (build == all_s[-1])
    patch = _patch_summary(a.game, build, res) if not tag else None
    rd = report_dir(a.game, build)
    os.makedirs(rd, exist_ok=True)
    name = f"YIELD_REPORT{tag}.md"
    with open(os.path.join(rd, name), "w", encoding="utf-8") as f:
        f.write(yield_md.render(res, cfg, is_latest=is_latest))
    hall = os.path.join(rd, f"hall{tag}.html")
    with open(hall, "w", encoding="utf-8") as f:
        f.write(hall_html.render(res, cfg, patch=patch))
    if not tag:
        _write_archive_index(a.game, cfg)
    print("result:", rel(rp))
    print("report:", rel(os.path.join(rd, name)))
    print("hall  :", rel(hall))
    return res


def _ensure_result(game, build, workers):
    rp = result_path(game, build)
    if not os.path.exists(rp):
        cmd_analyze(argparse.Namespace(game=game, snap=build, workers=workers, config=None))
    return json.load(open(rp, encoding="utf-8"))


def cmd_diff(a):
    from .report import diff
    cfg = cfg_for(a.game)
    old, new = a.old, a.new
    dd = diff.data_diff(snap_dir(a.game, old), snap_dir(a.game, new))
    rd = diff.result_diff(_ensure_result(a.game, old, a.workers), _ensure_result(a.game, new, a.workers))
    out = os.path.join(report_dir(a.game, new), "PATCH_DIFF.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(diff.render(dd, rd, cfg.get("title", a.game), cfg=cfg))
    _write_archive_index(a.game, cfg)
    print("diff:", rel(out))


def cmd_guide(a):
    if a.game != "bf6":
        sys.exit("classic guide exists only for bf6")
    sd = snap_dir(a.game, a.snap)
    leg = os.path.join(ROOT, "lab", "adapters", "bf6", "legacy")
    env = dict(os.environ, BF6_SNAPSHOT=sd, BF6_OUT=sd, PYTHONIOENCODING="utf-8")
    for s in ("run_pipeline.py", "gen_md_and_html_data.py"):
        subprocess.run([sys.executable, s], cwd=leg, env=env, check=True)
    shutil.copy(os.path.join(sd, "final_guide.md"), os.path.join(ROOT, "docs", "WEAPON_GUIDE.md"))
    print("guide:", rel(os.path.join(ROOT, "docs", "WEAPON_GUIDE.md")))


def cmd_pack(a):
    if a.game != "bf6":
        sys.exit("app bundle packer exists only for bf6")
    sd = snap_dir(a.game, a.snap)
    build = os.path.basename(sd)
    yp = result_path(a.game, build)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pack_data.py"), sd, yp], cwd=ROOT, check=True)


def cmd_update(a):
    before = snaps(a.game)
    out = cmd_fetch(a)
    build = os.path.basename(out)
    cmd_analyze(argparse.Namespace(game=a.game, snap=build, workers=a.workers, config=None))
    prev = [b for b in before if b != build]
    if prev:
        cmd_diff(argparse.Namespace(game=a.game, old=prev[-1], new=build, workers=a.workers))
    if a.game == "bf6":
        cmd_guide(argparse.Namespace(game=a.game, snap=build))
        cmd_pack(argparse.Namespace(game=a.game, snap=build))


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m lab", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "analyze", "diff", "guide", "pack", "update"):
        s = sub.add_parser(name)
        s.add_argument("game")
        s.add_argument("--workers", type=int, default=0)
        if name in ("analyze", "guide", "pack"):
            s.add_argument("--snap", default=None, help="snapshot/build id (default: latest)")
        if name == "analyze":
            s.add_argument("--config", default=None, help="JSON file overriding parts of configs/<game>.json")
            s.add_argument("--skill", type=float, default=None, help="recoil compensation 0-1 (default from config)")
            s.add_argument("--level", type=int, default=None, help="only use attachments unlocked at this level")
        if name == "diff":
            s.add_argument("old")
            s.add_argument("new")
    a = p.parse_args(argv)
    {"fetch": cmd_fetch, "analyze": cmd_analyze, "diff": cmd_diff, "guide": cmd_guide, "pack": cmd_pack, "update": cmd_update}[a.cmd](a)


if __name__ == "__main__":
    main()
