"""The akarshan skill's hooks.py: what the facts prove, checking a spec, and the cover pages per platform."""
import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "akarshan")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import hooks  # noqa: E402

with open(os.path.join(SKILL, "examples", "ci-story.json")) as f:
    SPEC = json.load(f)
with open(os.path.join(SKILL, "examples", "ci-facts.txt")) as f:
    FACTS = f.read()


def spec(**changes):
    s = copy.deepcopy(SPEC)
    for path, v in changes.items():
        node, keys = s, path.split("__")
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        node[keys[-1]] = v
    return s


class Numbers(unittest.TestCase):
    def test_shares_and_ratios_are_read_modestly(self):
        d = hooks.derived(FACTS)
        for ok in ("80", "79", "75", "4.9", "5", "31"):          # 39–42 → 7.9: from 39, the nearer end
            self.assertIn(ok, d, ok)
        for bad in ("81", "85", "90"):                         # from 42, or rounded up past the unit
            self.assertNotIn(bad, d, bad)
        self.assertIn("888", hooks.derived("Server $96 -> $22 a month"))   # a month's saving, as a year
        self.assertNotIn("87", hooks.derived("39 min, 5x faster"))          # 5x is a ratio, not a measurement
        self.assertNotIn("80", hooks.derived("39 min\n7.9 min"))           # only within one fact line

    def test_x_counts_links_and_emoji_wide(self):
        self.assertEqual(hooks.x_length("a https://example.org/very/long/path 🧪"), 1 + 1 + 23 + 1 + 2)


class Check(unittest.TestCase):
    def errors(self, s, facts=FACTS):
        return hooks.check(s, facts)

    def test_the_example_passes(self):
        err, _ = self.errors(SPEC)
        self.assertEqual(err, [])

    def test_a_share_the_facts_dont_prove_is_refused(self):
        err, _ = self.errors(spec(cover__number="~90%"))
        self.assertTrue(any("90%" in e and "isn't proven" in e for e in err), err)

    def test_percent_faster_for_a_time_cut_is_wrong(self):
        err, _ = self.errors(spec(titles__og="CI is now ~80% faster"))
        self.assertTrue(any("faster/slower" in e for e in err), err)
        err, _ = self.errors(spec(titles__og="CI is now ~80% faster", metric="rate"))
        self.assertFalse(any("faster/slower" in e for e in err), err)

    def test_exact_figures_up_front_are_a_warning_unless_they_are_the_hook(self):
        s = spec(cover__says="from 39 min to 7.9 min")
        _, warn = self.errors(s)
        self.assertTrue(any("exact figure" in w for w in warn), warn)
        _, warn = self.errors(spec(cover__says="236 databases, never dropped"))   # a count, not a before -> after
        self.assertFalse(any("236" in w and "exact" in w for w in warn), warn)
        _, warn = self.errors(spec(cover__says="was 39 min", counts=["39"]))       # or listed as the hook
        self.assertFalse(any("exact" in w for w in warn), warn)

    def test_a_number_not_in_the_facts_is_an_error(self):
        err, _ = self.errors(spec(cover__chip="fixed in 3 days"))
        self.assertTrue(any("3 isn't in the facts" in e for e in err), err)

    def test_limits_question_titles_and_heat(self):
        err, warn = self.errors(spec(titles__search="x" * 61, titles__blog="Why did our CI fail?"))
        self.assertTrue(any("titles.search is 61" in e for e in err), err)
        self.assertTrue(any("question" in w for w in warn), warn)
        err, _ = self.errors(spec(kind="security", heat=3))
        self.assertTrue(any("heat 3" in e for e in err), err)
        err, _ = self.errors(spec(cover__headline="one two three four five six seven eight nine ten"))
        self.assertTrue(any("at most 9" in e for e in err), err)

    def test_meme_on_a_win_and_a_repeated_look_are_warned(self):
        _, warn = self.errors(spec(cover__visual={"type": "meme", "setup": "a", "punch": "b"}))
        self.assertTrue(any("meme on a speed story" in w for w in warn), warn)
        _, warn = self.errors(spec(last_visuals=["artefact", "bars"]))
        self.assertTrue(any("vary the layout" in w for w in warn), warn)

    def test_a_platform_can_change_its_own_cover(self):
        c = hooks.covers(SPEC)
        self.assertEqual(c["og"]["headline"], "One line made our CI ~5x slower")
        self.assertEqual(c["linkedin"]["headline"], SPEC["cover"]["headline"])


class Pages(unittest.TestCase):
    def test_each_platform_gets_its_own_size_and_layout(self):
        for p, (w, h) in hooks.PLATFORMS.items():
            page = hooks.page(SPEC, p)
            self.assertIn(f"width:{w}px;height:{h}px", page, p)
        self.assertIn('class="portrait"', hooks.page(SPEC, "linkedin"))
        self.assertIn('class="landscape"', hooks.page(SPEC, "blog"))
        og = hooks.page(SPEC, "og")
        self.assertIn('class="og"', og)
        self.assertNotIn('class="chip"', og)                    # a link preview: the number and the headline

    def test_a_logo_is_an_image_never_inlined(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            svg = os.path.join(d, "logo.svg")
            with open(svg, "w") as f:
                f.write('<svg xmlns="http://www.w3.org/2000/svg"><script>x()</script></svg>')
            page = hooks.page(spec(cover__logo=svg), "x")
        self.assertIn('src="data:image/svg+xml;base64,', page)
        self.assertNotIn("x()", page)

    def test_bars_show_their_text_never_their_values(self):
        page = hooks.page(SPEC, "linkedin")
        self.assertIn("−80%", page)
        self.assertNotIn(">39<", page)
        self.assertNotIn(">7.9<", page)

    def test_every_visual_draws_and_text_is_escaped(self):
        for v in ({"type": "artefact", "ok_until": 12, "end": 81, "note": "<b>dies</b>"},
                  {"type": "split", "left": "a", "right": "b"}, {"type": "steps", "items": ["one", "two"]},
                  {"type": "meme", "setup": "x", "punch": "y"}, {"type": "count", "n": 40, "hot": [3]},
                  {"type": "receipt", "items": [{"label": "a", "text": "b", "gone": True}], "stamp": "SAVED"}):
            page = hooks.page(spec(cover__visual=v), "linkedin")
            self.assertIn(f'class="v {v["type"]}"' if v["type"] != "artefact" else 'class="v art"', page, v["type"])
        self.assertIn("&lt;b&gt;dies&lt;/b&gt;", hooks.page(spec(cover__visual={"type": "artefact", "note": "<b>dies</b>"}), "x"))


if __name__ == "__main__":
    unittest.main()


class Holes(unittest.TestCase):
    def test_every_rendered_field_and_the_chart_shape_are_checked(self):
        s = spec(cover__visual={"type": "receipt", "items": [{"label": "a", "text": "b"}], "total": "$9,999 saved",
                                "stamp": "made up 777"})
        err, _ = hooks.check(s, FACTS)
        self.assertTrue(any("9,999" in e for e in err), err)
        self.assertTrue(any("777" in e for e in err), err)
        bars = spec(cover__visual={"type": "bars", "items": [{"label": "before", "value": 500}, {"label": "now", "value": 7.9}]})
        self.assertTrue(any("chart's shape" in e for e in hooks.check(bars, FACTS)[0]))

    def test_a_malformed_cover_is_an_error_not_a_crash(self):
        err, _ = hooks.check(spec(cover="oops"), FACTS)
        self.assertTrue(err)

    def test_chart_values_as_text_and_lit_cells_are_checked(self):
        s = spec(cover__visual={"type": "bars", "items": [{"label": "a", "value": "90"}, {"label": "b", "value": "oops"}]})
        err, _ = hooks.check(s, FACTS)
        self.assertTrue(any("90 isn't" in e for e in err) and any("must be a number" in e for e in err), err)
        c = spec(cover__visual={"type": "count", "n": 40, "hot": list(range(13))})
        self.assertTrue(any("lit" in e for e in hooks.check(c, FACTS)[0]))
        honest = spec(cover__visual={"type": "bars", "items": [{"label": "before", "value": 100}, {"label": "now", "value": 20}]})
        self.assertFalse(any("chart" in e for e in hooks.check(honest, FACTS)[0]))

    def test_the_mark_is_checked_too(self):
        self.assertIn(("cover.linkedin.mark", "Acme"), hooks._texts(spec(cover__mark="Acme")))
