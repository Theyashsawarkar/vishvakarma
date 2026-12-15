"""The anvikshiki skill's learn.py: honest options, fair draws with logged odds, a slow and shrunk fit."""
import json
import os
import random
import sys
import unittest
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "anvikshiki", "scripts"))

import learn  # noqa: E402

with open(os.path.join(ROOT, "skills", "tattvabodha", "examples", "ci-story.json")) as f:
    STORY = json.load(f)


class Eligible(unittest.TestCase):
    def test_only_honest_options(self):
        e = learn.eligible(STORY)                                      # a speed win
        self.assertNotIn("meme", e["visual"])
        sec = learn.eligible(dict(STORY, kind="security"))
        self.assertEqual(sec["heat"], [0, 1])                          # no joke on a security story
        self.assertNotIn("bars", learn.eligible(dict(STORY, measurements=[], counts=[]))["visual"])


class Draw(unittest.TestCase):
    def test_uniform_first_with_the_odds_logged(self):
        d = learn.draw(STORY, seed="x")
        for pick in d.values():
            self.assertIn(pick["value"], pick["options"])
            self.assertAlmostEqual(pick["p"], 1 / len(pick["options"]), places=3)
        self.assertEqual(learn.draw(STORY, seed="x"), d)              # reproducible

    def test_every_option_gets_drawn(self):
        seen = {learn.draw(STORY, seed=i)["frame"]["value"] for i in range(80)}
        self.assertEqual(seen, set(learn.eligible(STORY)["frame"]))

    def test_learnt_odds_stay_between_floor_and_cap(self):
        state = {"linkedin": {"posts": 100, "odds": {"frame": {"share": 0.97, "how-we": 0.01, "villain": 0.01, "contrarian": 0.01}}}}
        p = learn.odds("frame", learn.eligible(STORY)["frame"], state)
        self.assertLessEqual(max(p.values()), learn.CAP + 1e-9)
        self.assertGreaterEqual(min(p.values()), learn.FLOOR - 1e-9)


class Fit(unittest.TestCase):
    def outcomes(self, n, lift, seed=1):
        rng, out = random.Random(seed), []
        for i in range(n):
            frame = ("share", "hunt")[i % 2]
            base = 20.0
            y = rng.lognormvariate(0, 0.7) * base * (lift if frame == "share" else 1)
            out.append({"platform": "linkedin", "day": (date(2026, 12, 15) - timedelta(days=i)).isoformat(),
                        "metric": y, "baseline": base, "choices": {"frame": frame, "heat": 1}})
        return out

    def test_a_small_sample_keeps_the_odds_even(self):
        st = learn.fit(self.outcomes(10, 2.0), today="2026-12-15")["linkedin"]
        self.assertEqual(set(st["odds"]["frame"].values()), {0.5})     # 5 uses each: not enough to act

    def test_a_large_real_difference_moves_the_odds(self):
        st = learn.fit(self.outcomes(120, 2.5), today="2026-12-15")["linkedin"]
        self.assertGreater(st["effects"]["frame"]["share"]["mean"], st["effects"]["frame"]["hunt"]["mean"])
        self.assertGreater(st["odds"]["frame"]["share"], st["odds"]["frame"]["hunt"])
        self.assertLessEqual(st["odds"]["frame"]["share"], learn.CAP + 1e-9)

    def test_no_real_difference_moves_nothing(self):
        st = learn.fit(self.outcomes(120, 1.0, seed=3), today="2026-12-15")["linkedin"]
        self.assertEqual(set(st["odds"]["frame"].values()), {0.5})


class Bounds(unittest.TestCase):
    def test_odds_always_sum_to_one_inside_the_bounds(self):
        for n in (2, 5, 6, 14, 25):
            p = learn._bounded({str(i): (0.97 if i == 0 else 0.001) for i in range(n)})
            self.assertAlmostEqual(sum(p.values()), 1.0, places=6)
            self.assertLessEqual(max(p.values()), max(learn.CAP, 1 / n) + 1e-9)

    def test_unseen_options_get_no_bonus(self):
        state = {"linkedin": {"posts": 100, "odds": {"frame": {"share": 0.25, "how-we": 0.25}}}}
        p = learn.odds("frame", ["share", "how-we", "villain", "contrarian"], state)
        self.assertAlmostEqual(p["villain"], p["share"], places=6)
