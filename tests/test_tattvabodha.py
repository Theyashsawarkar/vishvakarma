"""The tattvabodha skill's facts.py: checking a story's facts and what its measurements prove."""
import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "tattvabodha")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import facts  # noqa: E402

with open(os.path.join(SKILL, "examples", "ci-story.json")) as f:
    STORY = json.load(f)


class Check(unittest.TestCase):
    def test_the_example_is_fine(self):
        self.assertEqual(facts.check(STORY)[0], [])

    def test_a_fact_without_a_source_is_refused(self):
        s = copy.deepcopy(STORY)
        s["facts"][0]["source"] = ""
        self.assertTrue(any("no source" in e for e in facts.check(s)[0]))

    def test_a_measurement_must_say_its_fact_s_numbers(self):
        s = copy.deepcopy(STORY)
        s["measurements"][0]["after"] = [6.5]          # not what the fact says
        self.assertTrue(any("6.5 isn't in its fact" in e for e in facts.check(s)[0]))

    def test_strength_and_kind_are_required(self):
        s = copy.deepcopy(STORY)
        s["kind"] = "story"
        s["strength"]["proof"] = 9
        err = facts.check(s)[0]
        self.assertTrue(any("kind" in e for e in err) and any("strength.proof" in e for e in err))


class Shares(unittest.TestCase):
    def test_read_modestly_and_said_right(self):
        by = {s["measurement"]: s for s in facts.shares(STORY)}
        self.assertEqual(by["m1"]["share"], 80)                 # from 39 (not 42) to 7.9: 79.7% -> ~80%
        self.assertIn("~80% less time", by["m1"]["say"])
        self.assertIn("4.9x faster", by["m1"]["say"])           # never rounded up to 5.3x from 42
        self.assertIn("% faster", by["m1"]["never"])
        self.assertEqual(by["m2"]["share"], 77)
        self.assertIn("x cheaper", by["m2"]["never"])

    def test_a_rate_going_up_is_said_as_a_multiple(self):
        s = {"measurements": [{"id": "m", "what": "frame rate", "before": [24], "after": [60], "better": "higher", "metric": "rate"}]}
        self.assertEqual(facts.shares(s)[0]["say"], ["2.5x the frame rate"])

    def test_allowed_numbers_are_the_facts_counts_and_what_they_prove(self):
        allowed = facts.allowed_numbers(STORY)
        for n in ("80", "4.9", "236", "77", "7.9"):
            self.assertIn(n, allowed)
        self.assertNotIn("81", allowed)
        self.assertEqual(facts.measured(STORY), {"39", "42", "7.9", "96", "22"})


class Words(unittest.TestCase):
    def test_number_words_in_a_fact_count(self):
        s = copy.deepcopy(STORY)
        s["facts"].append({"id": "f9", "claim": "Three changes did it", "source": "x.md"})
        self.assertIn("3", facts.allowed_numbers(s))


class Counts(unittest.TestCase):
    def test_a_count_must_be_in_its_fact(self):
        s = copy.deepcopy(STORY)
        s["counts"].append({"what": "users", "value": 50000, "fact": "f1"})   # invented: f1 says no such thing
        self.assertTrue(any("50000 isn't in its fact" in e for e in facts.check(s)[0]))

    def test_a_malformed_answer_is_an_error_not_a_crash(self):
        s = dict(STORY, strength=[1], measurements="oops")
        self.assertTrue(facts.check(s)[0])


class Adverbs(unittest.TestCase):
    def test_once_and_twice_are_numbers(self):
        self.assertTrue({"1", "2"} <= facts._claim_numbers("It woke once, then twice more"))
