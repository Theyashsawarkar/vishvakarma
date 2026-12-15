"""kathashilpa's blog.py and sukti's posts.py: the blog post and the posts, against the facts and the rules."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "kathashilpa", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "skills", "sukti", "scripts"))

import blog  # noqa: E402
import posts  # noqa: E402

with open(os.path.join(ROOT, "skills", "tattvabodha", "examples", "ci-story.json")) as f:
    STORY = json.load(f)
LINK = "https://blogs.example.dev/p/made-up/"
FILLER = " ".join(["The made-up pipeline did a made-up thing and here is why it mattered to the team."] * 30)
BODY = (f"Every merge now waits ~80% less, and the cause was one line.\n\n## What broke\n\n{FILLER}\n\n"
        f"## The fix\n\n{FILLER}\n\nMerge to live went from 39–42 min to 7.9 min, measured on real merges.\n")
BLOG = {"title": "~80% less waiting on every merge, from one line", "summary": "A made-up pipeline, told in full.",
        "category": "backend", "series": "", "body": BODY}
POSTS = {"linkedin": "Every merge now waits ~80% less. One line in our test setup made a database per test file, "
                     "and nobody dropped them.\n\nThe tests weren't slow; their database was drowning. "
                     "It took 39–42 min; now 7.9.\n\n" + LINK,
         "x": "One line in our test setup made ~236 databases. CI now waits ~80% less.\n\n" + LINK}


class Blog(unittest.TestCase):
    def test_a_good_post_passes(self):
        self.assertEqual(blog.check(BLOG, STORY, ["backend"])[0], [])

    def test_exact_figures_in_the_title_or_opening_are_refused(self):
        bad = dict(BLOG, title="From 39 minutes to 7.9: our CI")
        self.assertTrue(any("order" in e for e in blog.check(bad, STORY)[0]))
        early = dict(BLOG, body="It took 39 min, now 7.9.\n\n" + BODY)
        self.assertTrue(any("body (order)" in e for e in blog.check(early, STORY)[0]))

    def test_length_title_line_and_made_up_numbers(self):
        self.assertTrue(any("words" in e for e in blog.check(dict(BLOG, body="Too short."), STORY)[0]))
        self.assertTrue(any("'# '" in e for e in blog.check(dict(BLOG, body="# Title\n" + BODY), STORY)[0]))
        self.assertTrue(any("truth" in e for e in blog.check(dict(BLOG, summary="CI is 90% quicker"), STORY)[0]))


class Posts(unittest.TestCase):
    def test_good_posts_pass(self):
        self.assertEqual(posts.check(POSTS, STORY, LINK)[0], [])

    def test_the_fold_the_link_and_x_s_length(self):
        early = dict(POSTS, linkedin="It took 39 min; now 7.9 min. " + POSTS["linkedin"])
        self.assertTrue(any("order" in e for e in posts.check(early, STORY, LINK)[0]))
        self.assertTrue(any("doesn't link" in e for e in posts.check(dict(POSTS, x="~80% less waiting."), STORY, LINK)[0]))
        self.assertTrue(any("weighted" in e for e in posts.check(dict(POSTS, x="a" * 300 + LINK), STORY, LINK)[0]))

    def test_bait_tags_and_a_repeated_opening(self):
        bait = dict(POSTS, linkedin=POSTS["linkedin"] + "\n\nFollow for more! #a #b #c #d")
        err = posts.check(bait, STORY, LINK)[0]
        self.assertTrue(any("bait" in e for e in err) and any("hashtags" in e for e in err))
        err = posts.check(POSTS, STORY, LINK, recent=["Every merge now waits ~80% less, again"])[0]
        self.assertTrue(any("opens like a recent post" in e for e in err))
