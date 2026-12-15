"""The maryada skill's guard: truth, order, wording, privacy and the never-list."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "maryada", "scripts"))

import guard  # noqa: E402

with open(os.path.join(ROOT, "skills", "tattvabodha", "examples", "ci-story.json")) as f:
    STORY = json.load(f)


def rules(text, where, **kw):
    return [r for r, _ in guard.check(text, STORY, where, **kw)]


class Truth(unittest.TestCase):
    def test_a_number_not_in_the_facts_is_refused(self):
        self.assertEqual(rules("CI is now 90% faster to finish", "post")[:1], ["truth"])
        self.assertEqual(rules("~80% less waiting on every merge", "title"), [])

    def test_exact_figures_wait_for_the_middle(self):
        self.assertIn("order", rules("From 39 minutes to 7.9", "title"))
        long = "~80% less waiting. " + "The story goes on. " * 40 + "It took 39–42 min; now 7.9 min."
        self.assertNotIn("order", rules(long, "blog"))                       # the middle: fine
        self.assertIn("order", rules("It took 39 min; now 7.9. " + "More. " * 60, "blog"))   # the first quarter: not
        self.assertEqual(rules("236 test databases, one setup line", "cover"), [])          # a count may lead

    def test_versions_aren_t_figures(self):
        self.assertEqual(rules("sutradhar v0.2 is out", "title"), [])


class Wording(unittest.TestCase):
    def test_percent_faster_for_time_is_wrong_unless_a_rate(self):
        self.assertIn("said", rules("~80% faster merges", "hook"))
        self.assertNotIn("said", rules("~80% faster merges", "hook", metric_rate=True))
        self.assertIn("said", rules("4 times cheaper", "post"))


class Never(unittest.TestCase):
    def test_the_tactics(self):
        for text, rule in (("Like this if you agree", "bait"), ("Comment YES and I'll send it", "bait"),
                           ("Follow for more tips", "bait"), ("Only 3 spots left", "scarcity"),
                           ("Humbled to share that our CI is ~80% faster", "humblebrag"),
                           ("You won't believe what slowed our CI", "clickbait"),
                           ("Impressive profile! Let's connect", "flattery")):
            self.assertIn(rule, rules(text, "post"), text)

    def test_a_plain_honest_post_passes(self):
        text = ("Every merge now waits ~80% less. One line in our test setup made a database for every test file. "
                "Has anyone else hit this with Vitest and MongoDB?")
        self.assertEqual(rules(text, "post"), [])

    def test_private_names_and_notes(self):
        s = dict(STORY, private=["Made-up Corp"])
        self.assertIn("privacy", [r for r, _ in guard.check("At Made-up Corp we cut CI time", s, "post")])
        self.assertIn("note", rules("Loved your post https://example.org", "note"))
        self.assertIn("note", rules("x" * 301, "note"))


class Words(unittest.TestCase):
    def test_a_ratio_in_words_is_checked(self):
        self.assertIn("truth", rules("Merges are now ten times faster", "post"))

    def test_n_times_without_a_comparison_isnt_a_ratio(self):
        self.assertNotIn("truth", rules("I ran the benchmark three times to be sure.", "blog"))

    def test_a_proven_share_equal_to_a_figure_may_lead(self):
        s = {"facts": [{"id": "f1", "claim": "p99 went from 100 ms to 50 ms", "source": "x"}],
             "measurements": [{"id": "m1", "what": "p99", "before": [100], "after": [50], "unit": "ms",
                               "better": "lower", "metric": "time", "fact": "f1"}]}
        self.assertEqual([r for r, _ in guard.check("~50% less time on every request", s, "cover")], [])
        self.assertIn("order", [r for r, _ in guard.check("From 100 ms to 50", s, "cover")])


class Prose(unittest.TestCase):
    def test_code_and_list_markers_arent_claims(self):
        text = "Steps:\n\n1. Open it.\n2. Run `sleep 45` there.\n3. Done.\n\n```sh\nport=8791\n```\n"
        self.assertNotIn("truth", rules(text, "blog"))
        self.assertIn("truth", rules("Took 45 minutes.", "blog"))

    def test_a_commit_hash_isnt_a_number(self):
        self.assertNotIn("truth", rules("Fixed in 030e9f1.", "post"))

    def test_comment_followed_by_a_word_isnt_bait(self):
        self.assertNotIn("bait", rules("I had to comment out the line that set it.", "blog"))
        self.assertIn("bait", rules("Comment GUIDE and I'll send it", "post"))
