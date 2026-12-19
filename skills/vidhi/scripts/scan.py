#!/usr/bin/env python3
"""vidhi scan: evidence for six legal risks in a repository.

Usage: python3 scan.py <repo> [--json]

1 age-gate         signup/register forms and whether they ask for a birth date or age
2 font-cdn         fonts loaded from Google Fonts, Adobe Fonts or another font CDN
3 session-replay   session-recording SDKs, and whether masking options are set
4 email            marketing templates and send calls: unsubscribe, postal address, List-Unsubscribe
5 subscribe        subscribe/trial/upgrade buttons and checkout, with renewal terms nearby or not
6 dmca             signs of user-generated content, and a copyright/DMCA page

Leads, not verdicts: open every finding before reporting it. Standard library only.
"""
import json
import os
import re
import sys

SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".expo", "coverage", "out", ".turbo", "vendor",
             ".venv", "venv", "__pycache__", ".cache", "android", "ios", "Pods", ".hallmark"}
TEXT_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".html", ".htm", ".css",
            ".scss", ".ejs", ".hbs", ".handlebars", ".njk", ".liquid", ".mjml", ".py", ".rb", ".php", ".go", ".md",
            ".mdx", ".json", ".yaml", ".yml", ".erb", ".twig", ".jinja", ".j2"}

FONT_CDN = re.compile(r"(fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net|p\.typekit\.net|fonts\.bunny\.net|fast\.fonts\.net)")
NEXT_FONT = re.compile(r"from\s+[\"']next/font/google[\"']")
REPLAY = {
    "Hotjar": r"static\.hotjar\.com|hotjar\.com/c/hotjar|@hotjar/browser|hj\(\s*['\"]",
    "FullStory": r"fullstory\.com/s/fs\.js|@fullstory/browser|FullStory\.init|window\['_fs_",
    "Microsoft Clarity": r"clarity\.ms/tag|@microsoft/clarity|clarity\(\s*['\"]",
    "LogRocket": r"logrocket|LogRocket\.init",
    "Smartlook": r"smartlook",
    "Mouseflow": r"mouseflow",
    "Inspectlet": r"inspectlet",
    "Lucky Orange": r"luckyorange",
    "OpenReplay": r"@openreplay/tracker|openreplay",
    "PostHog recording": r"posthog\.init|posthog-js|posthog-react-native",
    "Sentry Replay": r"replayIntegration|new\s+Replay\(|Sentry\.Replay|replaysSessionSampleRate",
    "Datadog session replay": r"sessionReplaySampleRate|@datadog/browser-rum",
    "Amplitude replay": r"@amplitude/session-replay|sessionReplay",
    "Mixpanel replay": r"record_sessions_percent",
    "Contentsquare": r"contentsquare|t\.contentsquare\.net",
    "Quantum Metric": r"quantummetric",
    "Heap": r"heap-\d+\.js|heapanalytics",
}
MASKING = re.compile(r"maskAllInputs|maskAllText|maskTextSelector|inputSanitizer|textSanitizer|blockAllMedia|"
                     r"defaultPrivacyLevel|privacyLevel|data-hj-suppress|data-hj-allow|fs-exclude|fs-mask|data-private|"
                     r"data-clarity-mask|ph-no-capture|mask_all_inputs|disable_session_recording", re.I)
CONSENT = re.compile(r"consent|cookieconsent|onetrust|cookiebot|usercentrics|didomi|klaro|iubenda|opt_in|optIn|"
                     r"opt_out_capturing_by_default|startSessionRecording", re.I)
MAIL_SEND = re.compile(r"nodemailer|createTransport|sendMail\(|@sendgrid/mail|sgMail\.send|resend\.emails\.send|"
                       r"SendEmailCommand|SendRawEmailCommand|ses\.send|postmark|mailgun|@getbrevo|sib-api|"
                       r"mailchimp|mailjet|sparkpost|@react-email|mjml", re.I)
MARKETING_HINT = re.compile(r"newsletter|campaign|promo|marketing|digest|announcement|drip|nurture|winback|"
                            r"we miss you|offer|deal|weekly|monthly update|broadcast", re.I)
TRANSACTIONAL_HINT = re.compile(r"reset|verify|verification|otp|password|receipt|invoice|magic.?link|login|"
                                r"confirm(ation)?|2fa|security alert", re.I)
UNSUB = re.compile(r"unsubscribe|opt[\s-]?out|manage (your )?(email )?preferences|email preferences", re.I)
LIST_UNSUB = re.compile(r"List-Unsubscribe", re.I)
ADDRESS = re.compile(r"(\d{1,6}\s+\w+[\w\s,.'-]{3,60}\b(street|st\.?|road|rd\.?|avenue|ave\.?|lane|blvd|marg|nagar|"
                     r"floor|suite|building|sector|po box|p\.o\. box)|\b\d{6}\b|\b\d{5}(-\d{4})?\b|postal_?address|"
                     r"company_?address|mailing_?address|COMPANY_ADDRESS|POSTAL_ADDRESS|physicalAddress)", re.I)
SUBSCRIBE_BTN = re.compile(r">\s*(subscribe( now)?|start (my |your )?(free )?trial|try (it )?free|upgrade( now| to \w+)?|"
                           r"get (pro|premium|plus)|go (pro|premium)|buy (plan|now)|choose plan|start plan|"
                           r"join (pro|premium))\s*<|mode:\s*[\"']subscription[\"']|subscription_data|"
                           r"razorpay\.subscriptions|Purchases\.purchase|purchasePackage|requestSubscription|"
                           r"\btitle=\{?[\"'](Subscribe|Start (free )?trial|Upgrade)", re.I)
RENEWAL = re.compile(r"renew|auto-?renew|until (you )?cancel|cancel (any ?time|anytime)|per month|per year|/\s?mo\b|"
                     r"/\s?month|/\s?yr\b|/\s?year|billed|recurring|monthly|annually|then\s+[₹$€£]", re.I)
SIGNUP_FILE = re.compile(r"(sign[-_]?up|register|registration|create[-_]?account|onboard)", re.I)
SIGNUP_ROUTE = re.compile(r"""\.(post|put)\(\s*[\"'`][^\"'`]*/"""
                          r"""(sign-?up|register|signup|create-account|(auth/)?otp/verify|verify-otp|otp-verify)[\"'`/]""", re.I)
SIGNUP_CODE = re.compile(r"(sign\s?up|create (an |your )?account|register)\b", re.I)
AGE = re.compile(r"date[_ -]?of[_ -]?birth|\bdob\b|birth[_ -]?(date|day|year|month)|\bage\b|isAdult|is_adult|"
                 r"ageVerified|age_verified|minimumAge|min_age|over_?13|over_?18|18\+|13\+", re.I)
UGC = re.compile(r"multer|upload\.single|upload\.array|busboy|formidable|presignedPost|getSignedUrl|"
                 r"createPresignedPost|PutObjectCommand|ImagePicker|launchImageLibraryAsync|DocumentPicker|"
                 r"\b(Comment|Post|Review|Submission|Upload|Media|Video|Photo)(Model|Schema)?\b\s*=\s*(mongoose\.)?"
                 r"(model|Schema)|model\(\s*[\"'](Comment|Post|Review|Submission|Upload|Media|Video|Photo)", re.I)
DMCA = re.compile(r"dmca|copyright agent|designated agent|notice of (claimed )?infringement|counter[- ]?notice|"
                  r"repeat infringer", re.I)

findings = []


def add(risk, kind, status, path, line, text, note):
    findings.append({"risk": risk, "kind": kind, "status": status, "file": path, "line": line,
                     "excerpt": re.sub(r"\s+", " ", text).strip()[:150], "note": note})


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            yield os.path.join(d, f)


def line_of(text, idx):
    return text.count("\n", 0, idx) + 1


def is_test(rel):
    return bool(re.search(r"(\.test\.|\.spec\.|/tests?/|/__tests__/|/fixtures?/|/e2e/|/mocks?/)", "/" + rel))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    root = os.path.abspath(sys.argv[1])
    as_json = "--json" in sys.argv
    replay_files, mail_files, ugc_hits, dmca_hits, signup_files = [], [], [], [], []
    any_masking = any_consent = any_list_unsub = False

    for path in walk(root):
        rel = os.path.relpath(path, root)
        ext = os.path.splitext(path)[1].lower()
        if ext not in TEXT_EXT or is_test(rel) or rel.endswith(("package-lock.json", "pnpm-lock.yaml", "yarn.lock")):
            continue
        try:
            text = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if len(text) > 800_000 or ".min." in rel:
            continue
        doc = ext in {".md", ".mdx"}

        # 2 fonts
        if not doc:
            for m in FONT_CDN.finditer(text):
                add(2, "font-cdn", "AT RISK", rel, line_of(text, m.start()), text[max(0, m.start() - 60):m.end() + 40],
                    "self-host the font files; remove the third-party link")
            if NEXT_FONT.search(text):
                m = NEXT_FONT.search(text)
                add(2, "font-cdn", "OK", rel, line_of(text, m.start()), m.group(0),
                    "next/font/google downloads at build time and self-hosts: fine")

        # 3 session replay
        if not doc and ext != ".json":
            for vendor, pat in REPLAY.items():
                m = re.search(pat, text, re.I)
                if m:
                    replay_files.append(rel)
                    masked = bool(MASKING.search(text))
                    consent = bool(CONSENT.search(text))
                    any_masking |= masked
                    any_consent |= consent
                    add(3, "session-replay", "CHECK", rel, line_of(text, m.start()), text[max(0, m.start() - 40):m.end() + 60],
                        f"{vendor}: masking {'set here' if masked else 'NOT set here'}, "
                        f"consent {'referenced here' if consent else 'NOT referenced here'}")
        if ext == ".json" and os.path.basename(rel) == "package.json":
            for vendor, pat in REPLAY.items():
                m = re.search(pat, text, re.I)
                if m and vendor not in ("Datadog session replay",):
                    add(3, "session-replay", "CHECK", rel, line_of(text, m.start()), m.group(0), f"{vendor} is a dependency")

        # 4 email
        if not doc and ext != ".json":
            m = MAIL_SEND.search(text)
            is_template = ext in {".mjml", ".hbs", ".handlebars", ".njk", ".ejs", ".html", ".htm", ".liquid", ".tsx", ".jsx"} and \
                re.search(r"(e-?mails?|mail|templates?/(e-?mail|mail))", rel, re.I)
            if m or is_template:
                mail_files.append(rel)
                if LIST_UNSUB.search(text):
                    any_list_unsub = True
                marketing = bool(MARKETING_HINT.search(rel + " " + text[:4000]))
                transactional = bool(TRANSACTIONAL_HINT.search(rel))
                has_unsub, has_addr = bool(UNSUB.search(text)), bool(ADDRESS.search(text))
                if is_template:
                    kind = "marketing" if marketing and not transactional else ("transactional" if transactional else "unclear")
                    status = "OK" if (has_unsub and has_addr) or kind == "transactional" else "AT RISK"
                    add(4, "email-template", status, rel, 1, kind,
                        f"{kind} template: unsubscribe {'yes' if has_unsub else 'NO'}, postal address {'yes' if has_addr else 'NO'}")
                elif m:
                    add(4, "email-send", "CHECK", rel, line_of(text, m.start()), text[max(0, m.start() - 30):m.end() + 50],
                        f"send call: List-Unsubscribe header {'set here' if LIST_UNSUB.search(text) else 'NOT set here'}")

        # 5 subscribe
        if not doc:
            for m in SUBSCRIBE_BTN.finditer(text):
                lo, hi = max(0, m.start() - 900), min(len(text), m.end() + 900)
                near = text[lo:hi]
                ok = bool(RENEWAL.search(near)) and bool(re.search(r"cancel", near, re.I))
                add(5, "subscribe", "CHECK" if ok else "AT RISK", rel, line_of(text, m.start()), m.group(0),
                    "renewal terms and cancel wording found near the button: check they are in the same view"
                    if ok else "no renewal terms + cancel wording near this button")

        # 1 signup
        route = SIGNUP_ROUTE.search(text) if not doc and ext != ".json" else None
        if route:
            signup_files.append(rel)
            m = AGE.search(text)
            add(1, "age-gate", "CHECK" if m else "AT RISK", rel, line_of(text, route.start()), route.group(0),
                "signup API " + ("mentions age/birth date: check it is enforced here" if m else
                                 "with no age or birth-date check in this file: follow the handler"))
        elif not doc and ext != ".json" and (SIGNUP_FILE.search(os.path.basename(rel)) or
                                          (ext in {".tsx", ".jsx", ".vue", ".svelte", ".html"} and SIGNUP_CODE.search(text)
                                           and re.search(r"<(form|input|TextInput)", text))):
            signup_files.append(rel)
            m = AGE.search(text)
            prefill = re.search(r"(defaultValue|value|initial\w*)\s*[:=]\s*[\"'{(]*\s*(19|20)\d\d", text)
            if m:
                add(1, "age-gate", "CHECK" if not prefill else "AT RISK", rel, line_of(text, m.start()), m.group(0),
                    "asks for age/birth date: check it's neutral and enforced on the server"
                    + ("; a pre-filled year was found" if prefill else ""))
            else:
                add(1, "age-gate", "AT RISK", rel, 1, os.path.basename(rel), "signup without any age or birth-date field")

        # 6 dmca
        if not doc and ext != ".json":
            m = UGC.search(text)
            if m:
                ugc_hits.append((rel, line_of(text, m.start()), m.group(0)))
        m = DMCA.search(text)
        if m:
            dmca_hits.append((rel, line_of(text, m.start()), text[max(0, m.start() - 40):m.end() + 40]))

    if ugc_hits:
        for rel, ln, ex in ugc_hits[:8]:
            add(6, "user-content", "CHECK", rel, ln, ex, "users can upload or post content")
        if dmca_hits:
            for rel, ln, ex in dmca_hits[:4]:
                add(6, "dmca-page", "CHECK", rel, ln, ex, "a copyright/DMCA mention: check the agent is registered and details match")
        else:
            add(6, "dmca-page", "AT RISK", ".", 0, "no DMCA/copyright page found", "register a DMCA agent and publish a /copyright page")
    if replay_files and not any_masking:
        add(3, "replay-masking", "AT RISK", ".", 0, "no masking option anywhere", "mask all inputs and text, exclude sensitive pages")
    if replay_files and not any_consent:
        add(3, "replay-consent", "AT RISK", ".", 0, "no consent gate referenced", "load replay only after opt-in consent")
    if mail_files and not any_list_unsub:
        add(4, "list-unsubscribe", "AT RISK", ".", 0, "no List-Unsubscribe header anywhere",
            "add List-Unsubscribe + List-Unsubscribe-Post (RFC 8058) to marketing sends")
    if not signup_files:
        add(1, "age-gate", "NONE FOUND", ".", 0, "no signup form found", "confirm how accounts are created (OAuth only? app?)")

    seen, out = set(), []
    for f in findings:
        k = (f["kind"], f["file"], f["line"])
        if k not in seen:
            seen.add(k)
            out.append(f)
    out.sort(key=lambda f: (f["risk"], {"AT RISK": 0, "CHECK": 1, "NONE FOUND": 2, "OK": 3}.get(f["status"], 4), f["file"]))
    if as_json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return
    names = {1: "Age gate", 2: "Self-hosted fonts", 3: "Session replay", 4: "Marketing email",
             5: "Renewal terms by the button", 6: "DMCA agent"}
    for risk in range(1, 7):
        items = [f for f in out if f["risk"] == risk]
        at = sum(f["status"] == "AT RISK" for f in items)
        head = "no findings" if not items else f"{at} at risk, {len(items) - at} to check"
        print(f"\n{risk}. {names[risk]}: {head}")
        for f in items[:14]:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"   {f['status']:<10} {loc}  {f['note']}")
        if len(items) > 14:
            print(f"   … {len(items) - 14} more (--json for all)")
    print("\nvidhi scan: leads, not verdicts. Not legal advice. Confirm each, then write legal-audit.md.")


if __name__ == "__main__":
    main()
