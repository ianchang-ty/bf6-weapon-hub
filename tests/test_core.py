"""Core tests (stdlib unittest, no dependencies):  python -m unittest discover -s tests"""
import itertools
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lab.core import combat, optimize, profile  # noqa: E402
from lab.core.schema import Option, Slot, Stats, Weapon  # noqa: E402


def stats(**kw):
    base = dict(dmg=[[0, 25], [20, 25], [20, 20]], mult={"upper_torso": 1, "head": 1.5}, rpm=600, mag=30,
                reload_s=2, v0=600, ads_s=0.25, kick_deg=0.5, kick_var_deg=30, bloom_deg=0.03,
                spread_ads_deg=0.05, spread_hip_deg=2.0)
    base.update(kw)
    return Stats(**base)


class CombatTests(unittest.TestCase):
    P = combat.params({})

    def test_interp_and_btk(self):
        s = stats()
        self.assertEqual(combat.interp(s.dmg, 10), 25)
        self.assertEqual(combat.interp(s.dmg, 30), 20)
        self.assertEqual(combat.btk(s, 10), 4)
        self.assertEqual(combat.btk(s, 30), 5)

    def test_perfect_accuracy_equals_raw_ttk(self):
        P = dict(self.P, aim_error_deg=0.0, sprint_share_close=0.0)
        s = stats(kick_deg=0, bloom_deg=0, spread_ads_deg=0, ads_s=0, v0=1e9)
        pt = combat.ettk_point(s, "auto", 10, P)
        self.assertAlmostEqual(pt.ms, 3 * 100, delta=1)     # 4 shots at 600 rpm

    def test_less_recoil_is_never_slower(self):
        for d in (10, 30, 60):
            hi = combat.ettk_point(stats(kick_deg=0.8), "auto", d, self.P).ms
            lo = combat.ettk_point(stats(kick_deg=0.4), "auto", d, self.P).ms
            self.assertLessEqual(lo, hi + 1e-6)

    def test_distance_monotone(self):
        ms = [p.ms for p in combat.ettk_curve(stats(), "auto", [5, 15, 30, 60], self.P)]
        self.assertEqual(ms, sorted(ms))

    def test_expected_shots_reference(self):
        # one hit needed, p = 0.5 each shot, huge mag -> geometric mean 2
        e = combat._expected_shots([0.5] * 200, 1, 200, 0)
        self.assertAlmostEqual(e, 2.0, places=2)


class ProfileTests(unittest.TestCase):
    def test_weights_follow_advantage(self):
        d = [5, 20, 60]
        pri = [1 / 3] * 3
        w = profile.weights([100, 200, 400], [200, 200, 200], pri)
        self.assertGreater(w[0], w[1])
        self.assertGreater(w[1], w[2])
        self.assertAlmostEqual(sum(w), 1.0)


def toy_weapon():
    slots = []
    for i in range(4):
        opts = [Option(f"s{i}o{j}", f"o{j}", cost=c) for j, c in enumerate((5, 10, 20))]
        opts.append(Option(None, "empty", 0))
        slots.append(Slot(f"s{i}", f"slot{i}", opts))
    return Weapon("toy", "Toy", "ar", "AR", budget=40, reserved=0, slots=slots, stock=[])


def toy_score(ids):
    # non-additive objective: diminishing returns + interaction between s0 and s1
    gain = {"o0": 30, "o1": 50, "o2": 62}
    v = 1000.0
    picked = {i.split("o")[0]: i.split("o")[1] for i in ids}
    tot = sum(gain["o" + o] for o in picked.values())
    v -= tot - 0.002 * tot * tot
    if picked.get("s0") == "2" and picked.get("s1") == "2":
        v -= 25
    return v


class OptimiseTests(unittest.TestCase):
    def test_matches_brute_force(self):
        w = toy_weapon()
        sc = optimize.Scorer(w, toy_score)
        best, val = optimize.optimise(w, sc)
        brute = float("inf")
        for combo in itertools.product(*[[o.id for o in s.options] for s in w.slots]):
            ch = {s.id: c for s, c in zip(w.slots, combo)}
            if sc.price(ch) <= w.budget:
                brute = min(brute, sc(ch))
        self.assertAlmostEqual(val, brute, places=6)

    def test_upgrade_path_is_improving_and_within_budget(self):
        w = toy_weapon()
        sc = optimize.Scorer(w, toy_score)
        path = optimize.upgrade_path(w, sc)
        self.assertTrue(path)
        self.assertTrue(all(p["gain_ms"] > 0 for p in path))
        self.assertTrue(all(p["total_cost"] <= w.budget for p in path))


class BundleIntegrityTests(unittest.TestCase):
    def test_app_bundles_synced_and_csp_clean(self):
        import gzip
        import json
        import re

        mobile_path = os.path.join(ROOT, "data", "mobile_data.json")
        gz_path = os.path.join(ROOT, "data", "desktop_bundle.json.gz")
        yield_dir = os.path.join(ROOT, "data", "yield", "bf6")
        latest_yield = sorted(f for f in os.listdir(yield_dir) if f.endswith(".json"))[-1]
        expected_build = latest_yield[:-5]

        with open(mobile_path, encoding="utf-8") as f:
            mob = json.load(f)
        with gzip.open(gz_path, "rt", encoding="utf-8") as f:
            desk = json.loads(f.read())
        self.assertEqual(mob["meta"]["build"], expected_build)
        self.assertEqual(desk["meta"]["build"], expected_build)
        self.assertEqual(len(mob["weapons"]), 69)
        self.assertTrue(all("yield" in w for w in mob["weapons"]))
        self.assertIn("yield_insights", mob)
        self.assertIn("yield_insights", desk)

        with open(os.path.join(ROOT, "mobile-pwa", "sw.js"), encoding="utf-8") as f:
            sw_txt = f.read()
        self.assertIn(expected_build, sw_txt, "sw.js CACHE_NAME out of sync with latest build")

        for fname in ("index.html", "app.js"):
            with open(os.path.join(ROOT, "mobile-pwa", fname), encoding="utf-8") as f:
                txt = f.read()
            self.assertIsNone(re.search(r'\bstyle\s*=\s*["\']', txt), f"CSP inline style found in {fname}")
            self.assertIsNone(re.search(r'\bonclick\s*=', txt), f"CSP inline handler found in {fname}")

    def test_web_ui_copy_and_css3_interactions(self):
        import re

        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        disallowed_phrases = (
            "先懂逻辑", "再抄配装", "照抄", "潜在需求", "先白嫖", "未满级无需焦虑", "严禁跳着开火",
        )
        hall_path = os.path.join(ROOT, "docs", "reports", "bf6", "20261208_1208", "hall.html")
        targets = [
            hall_path,
            os.path.join(ROOT, "mobile-pwa", "index.html"),
            os.path.join(ROOT, "mobile-pwa", "app.js"),
            os.path.join(ROOT, "mobile-pwa", "styles.css"),
        ]
        for p in targets:
            with open(p, encoding="utf-8") as f:
                txt = f.read()
            self.assertIsNone(emoji_re.search(txt), f"Unexpected decorative emoji in {p}")
            for phrase in disallowed_phrases:
                self.assertNotIn(phrase, txt, f"Disallowed mechanical/preachy phrase '{phrase}' in {p}")

        with open(hall_path, encoding="utf-8") as f:
            hall_txt = f.read()
        self.assertIn("preserve-3d", hall_txt)
        self.assertIn("rotateY(180deg)", hall_txt)
        self.assertIn("peerCmpBtn", hall_txt)
        self.assertIn("data-pop-t", hall_txt)
        self.assertIn("drawerBackdrop", hall_txt)

        with open(os.path.join(ROOT, "mobile-pwa", "styles.css"), encoding="utf-8") as f:
            pwa_css = f.read()
        self.assertIn("preserve-3d", pwa_css)
        self.assertIn("rotateY(180deg)", pwa_css)

    def test_docs_links_and_folding(self):
        import re

        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        for url in (
            "https://ianchang-ty.github.io/bf6-weapon-hub/hall.html",
            "https://ianchang-ty.github.io/bf6-weapon-hub/",
            "https://github.com/ianchang-ty/bf6-weapon-hub/releases/latest",
        ):
            self.assertIn(url, readme)

        md_files = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "SECURITY.md")]
        for dirpath, _, filenames in os.walk(os.path.join(ROOT, "docs")):
            for fn in filenames:
                if fn.endswith(".md"):
                    md_files.append(os.path.join(dirpath, fn))

        link_re = re.compile(r'(?:\]\(|src=["\'])(\.\.?/[^)"\'\s#]+)')
        fence_re = re.compile(r"```.*?```", re.DOTALL)
        inline_code_re = re.compile(r"`[^`]*`")
        for md_path in md_files:
            with open(md_path, encoding="utf-8") as f:
                raw = f.read()
            stripped = inline_code_re.sub("", fence_re.sub("", raw))
            for m in link_re.finditer(stripped):
                rel_target = m.group(1)
                resolved = os.path.normpath(os.path.join(os.path.dirname(md_path), rel_target))
                self.assertTrue(os.path.exists(resolved), f"Broken relative link {rel_target} in {md_path}")
            opens = len(re.findall(r"<details\b", stripped))
            closes = len(re.findall(r"</details>", stripped))
            self.assertEqual(opens, closes, f"Unbalanced <details> tags in {md_path}")

        for folded_doc in (
            os.path.join(ROOT, "README.md"),
            os.path.join(ROOT, "docs", "WEAPON_GUIDE.md"),
            os.path.join(ROOT, "docs", "reports", "bf6", "README.md"),
            os.path.join(ROOT, "docs", "reports", "bf6", "20261208_1208", "YIELD_REPORT.md"),
            os.path.join(ROOT, "docs", "reports", "bf6", "20261208_1208", "PATCH_DIFF.md"),
        ):
            with open(folded_doc, encoding="utf-8") as f:
                txt = f.read()
            self.assertGreater(txt.count("<details>"), 0, f"Expected folded <details> blocks in {folded_doc}")


if __name__ == "__main__":
    unittest.main()
