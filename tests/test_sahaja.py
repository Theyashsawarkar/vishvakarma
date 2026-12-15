"""The sahaja skill's pace.py: varied post times, daily volumes and human gaps, inside the limits."""
import os
import statistics
import sys
import unittest
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "sahaja", "scripts"))

import pace  # noqa: E402

DAYS = [date(2026, 12, 15) + timedelta(days=i) for i in range(60)]


class PostTimes(unittest.TestCase):
    def test_inside_the_window_on_quarter_hours_and_varied(self):
        times = []
        for d in DAYS:
            t = pace.post_time(d, recent=times)
            times.append(t)
            self.assertTrue((9, 15) <= (t.hour, t.minute) <= (11, 15), t)
            self.assertEqual(t.minute % 15, 0)
        self.assertGreaterEqual(len({t.strftime("%H:%M") for t in times}), 5)
        for a, b, c in zip(times, times[1:], times[2:], strict=False):   # never the same three days running
            self.assertFalse(a.time() == b.time() == c.time())
        self.assertFalse(pace.regular(times[:7]))

    def test_the_same_day_gives_the_same_plan(self):
        self.assertEqual(pace.post_time("2026-12-20"), pace.post_time("2026-12-20"))


class Volume(unittest.TestCase):
    def test_varies_never_past_the_limits_and_lighter_at_weekends(self):
        vols = [pace.day_volume(d, 15) for d in DAYS]
        self.assertTrue(all(0 <= v <= 15 for v in vols))
        self.assertGreater(statistics.pstdev(vols), 1.5)                  # not the same every day
        wk = [v for d, v in zip(DAYS, vols, strict=True) if d.weekday() >= 5]
        wd = [v for d, v in zip(DAYS, vols, strict=True) if d.weekday() < 5]
        self.assertLess(statistics.mean(wk), statistics.mean(wd))
        self.assertEqual(pace.day_volume("2026-12-16", 15, week_left=3) <= 3, True)


class Gaps(unittest.TestCase):
    def test_bursty_with_pauses_never_a_metronome(self):
        g = pace.gaps(40, seed="x")
        self.assertEqual(len(g), 40)
        self.assertTrue(all(x > 0 for x in g))
        self.assertGreater(max(g), 3 * statistics.median(g))             # a long tail: pauses happen
        self.assertGreater(statistics.pstdev(g) / statistics.mean(g), 0.5)
