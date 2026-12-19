"""vega's speed scanner and vidhi's legal-risk scanner on small made-up repos."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEGA = os.path.join(ROOT, "skills", "vega", "scripts", "scan.py")
VIDHI = os.path.join(ROOT, "skills", "vidhi", "scripts", "scan.py")


def repo(files: dict[str, str]) -> str:
    d = tempfile.mkdtemp()
    for rel, text in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
    return d


def scan(script: str, d: str) -> list[dict]:
    r = subprocess.run([sys.executable, "-I", script, d, "--json"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


class Vega(unittest.TestCase):
    def test_finds_the_usual_leads(self):
        d = repo({
            "package.json": json.dumps({"dependencies": {"express": "^5", "moment": "^2"}}),
            "src/server.js": "const app = express();\n",
            "src/posts.js": (
                "async function list(ids) {\n"
                "  for (const id of ids) {\n"
                "    const post = await Post.findById(id);\n"
                "  }\n"
                "  const user = await getUser(1);\n"
                "  const orders = await getOrders(2);\n"
                "  const r = await fetch('https://api.example.com/x');\n"
                "  return db.query('SELECT * FROM posts');\n"
                "}\n"),
            "public/index.html": '<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">\n'
                                 '<img src="hero.jpg">\n<script src="https://cdn.example.com/w.js"></script>\n',
        })
        rules = {f["rule"] for f in scan(VEGA, d)}
        for rule in ("await-in-loop", "serial-awaits", "no-timeout", "select-star", "heavy-dependency",
                     "no-compression", "font-third-party", "img-not-lazy", "img-legacy-format", "blocking-third-party"):
            self.assertIn(rule, rules, rule)

    def test_quiet_on_clean_code_and_skips_tests_and_methods(self):
        d = repo({
            "src/a.js": ("class C { async fetch({ region } = {}) { return 1 } }\n"
                         "const r = await fetch(url, { signal: AbortSignal.timeout(5000) });\n"
                         "const items = TOOLS.find((t) => t.name === n);\n"
                         "const p = await Post.find(q).select('title').lean();\n"),
            "tests/a.test.js": "for (const x of xs) {\n  await Post.findById(x);\n}\n",
        })
        self.assertEqual(scan(VEGA, d), [])


class Vidhi(unittest.TestCase):
    def test_every_risk_found(self):
        d = repo({
            "src/pages/Signup.tsx": "<form><input name='email'/><button>Sign up</button></form>",
            "src/routes/auth.js": "router.post('/otp/verify', verify);\n",
            "index.html": '<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">\n'
                          "<script src='https://static.hotjar.com/c/hotjar-1.js'></script>\n",
            "src/mail.js": "import nodemailer from 'nodemailer';\ntransport.sendMail({ to, subject, html });\n",
            "emails/newsletter.html": "<p>Our monthly newsletter</p>",
            "src/Pricing.jsx": "<button>Start free trial</button>",
            "src/models/comment.model.js": "const Comment = mongoose.model('Comment', schema);\n",
        })
        out = scan(VIDHI, d)
        at_risk = {(f["risk"], f["kind"]) for f in out if f["status"] == "AT RISK"}
        self.assertIn((1, "age-gate"), at_risk)
        self.assertIn((2, "font-cdn"), at_risk)
        self.assertIn((3, "replay-masking"), at_risk)
        self.assertIn((3, "replay-consent"), at_risk)
        self.assertIn((4, "list-unsubscribe"), at_risk)
        self.assertIn((4, "email-template"), at_risk)
        self.assertIn((5, "subscribe"), at_risk)
        self.assertIn((6, "dmca-page"), at_risk)

    def test_compliant_code_passes(self):
        d = repo({
            "src/pages/Signup.tsx": "<form><input name='email'/><BirthMonthYear name='date_of_birth'/></form>",
            "src/fonts.js": "import { Inter } from 'next/font/google';\n",
            "emails/newsletter.html": "<p>News</p><a href='{{unsubscribe}}'>Unsubscribe</a><p>{{POSTAL_ADDRESS}}</p>",
            "src/mail.js": "sendMail({ headers: { 'List-Unsubscribe': url, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' } });\n",
            "src/Pricing.jsx": "<p>₹499 per month, renews until you cancel. Cancel any time.</p><button>Subscribe</button>",
        })
        out = scan(VIDHI, d)
        self.assertEqual([f for f in out if f["status"] == "AT RISK"], [])


if __name__ == "__main__":
    unittest.main()
