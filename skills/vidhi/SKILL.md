---
name: vidhi
description: Audit an app for six legal risks and fix them - an age gate on signup (COPPA, India's DPDP, GDPR Art. 8), self-hosted fonts instead of Google Fonts (GDPR, the Munich ruling), session replay turned off or behind consent with input masking (CIPA wiretap suits, GDPR/ePrivacy), an unsubscribe link and postal address in every marketing email (CAN-SPAM, Gmail/Yahoo one-click rules), renewal terms right next to the subscribe button (California's auto-renewal law, ROSCA), and a registered DMCA agent (17 U.S.C. 512, the Copyright Office directory). Scans the code, writes a report with file:line evidence, fixes what code can fix on a branch, and walks the user through what only they can do. Use when the user asks for a legal, compliance or privacy audit, before launching or opening signups, when adding signup, analytics or session recording, marketing email, subscriptions or payments, or user uploads, or when they mention COPPA, GDPR, DPDP, CAN-SPAM, CIPA, auto-renewal or DMCA.
---

# Vidhi: six legal risks, found and fixed

*Vidhi* (विधि) is rule, law, the right way to do a thing.

**This is not legal advice.** It finds well-known, recurring risks and applies
the standard fixes. Say so in the report, and tell the user to have a lawyer
check anything with money or children at stake, or a launch outside India,
the US and the EU.

## Before you start: five facts from the user

Ask once (dvarapala `ask_user`, one message), unless the repo answers them:

1. **Where are the users?** India, the US (which states), the EU/UK, elsewhere.
2. **Who is it for?** Adults only, a general audience, or children too.
3. **Marketing email?** Newsletters, promotions, drip campaigns (not just
   receipts and password resets).
4. **Paid subscriptions or free trials** that renew on their own?
5. **Can users upload or post content** others see (posts, images, video,
   comments, files)?

A risk that doesn't apply is reported as "not applicable, because …", never
silently skipped.

## The flow

```
Facts  →  Scan  →  Confirm  →  Report  →  Fix (branch)  →  User steps  →  Re-scan
```

1. **Scan:** `python3 <skill-dir>/scripts/scan.py <repo>` (add `--json` for
   machines). It finds signup forms and date-of-birth fields, Google/Adobe
   font links, session-replay SDKs and their masking options, email-sending
   code and templates (unsubscribe link, postal address, List-Unsubscribe
   header), subscribe/checkout buttons and nearby renewal text, and signs of
   user-generated content and a DMCA/copyright page.
2. **Confirm:** open every finding. The scanner finds leads; you decide.
3. **Report:** write `legal-audit.md` in the repo: one section per risk with
   status (OK / AT RISK / NOT APPLICABLE / NEEDS THE USER), the evidence
   (file:line), the law and why it matters, the fix, and what's left.
4. **Fix on a branch** (`legal/vidhi-<date>`), one commit per risk, then show
   the diff. Code and templates only. **Never** write or change legal text
   (terms, privacy policy, renewal wording beyond the facts) without the
   user's approval, and **never** invent facts: the postal address, the
   company name, the DMCA agent and the prices come from the user.
5. **User steps:** what only the user can do (registering the DMCA agent,
   paying its fee, choosing a postal address, signing a vendor DPA). Walk
   them through it; hand any payment or sign-in to them (sutradhar hands
   those over by itself).
6. **Re-scan** and update the report.

## The six risks

Details, laws, sources and code for each are in
[`references/risks.md`](references/risks.md). In short:

| # | Risk | The fix | Main laws |
| --- | --- | --- | --- |
| 1 | No age gate at signup | A neutral date-of-birth screen; under-age users blocked or routed to verifiable parental consent; no retry with a new date | COPPA (US, under 13; amended rule in force since 22 Apr 2026); DPDP (India, under 18, parental consent); GDPR Art. 8 (EU, 13-16 by country) |
| 2 | Fonts loaded from Google | Self-host WOFF2 files; no request to fonts.googleapis.com or fonts.gstatic.com | GDPR: LG München, 3 O 17493/20 (20 Jan 2022), €100 damages for sending a visitor's IP to Google |
| 3 | Session replay recording everything | Remove it, or load it only after opt-in consent, with every input masked and sensitive pages excluded | California CIPA §631 wiretap suits (SB 690, even if enacted, leaves §631 claims standing); GDPR/ePrivacy consent |
| 4 | Marketing email missing an unsubscribe link or address | A working unsubscribe link plus the List-Unsubscribe and List-Unsubscribe-Post headers (RFC 8058); a valid postal address in every marketing email; opt-outs honoured within 2 days | CAN-SPAM (up to $53,088 per email in 2026); Gmail and Yahoo bulk-sender rules |
| 5 | Renewal terms far from the subscribe button | Price, billing interval, "renews until you cancel", and how to cancel, in plain text right next to the button; express consent (an unticked checkbox or an unambiguous button); confirmation email; online cancellation | California ARL (Bus. & Prof. Code §17600+, amended by AB 2863, from 1 Jul 2025); FTC ROSCA |
| 6 | No registered DMCA agent | Register the agent in the Copyright Office's DMCA directory ($6, renew every 3 years), publish the same details on the site, and adopt a repeat-infringer policy | 17 U.S.C. §512(c)(2), §512(i); 37 CFR 201.38 |

## How it fits our other rules

- **Fonts:** the same fix as vega §2.6 (speed). Do them together.
- **Forms:** the age screen uses the premium picker rule (no native date
  input, no browser validation bubbles) and the caret rule.
- **Secrets:** a replay vendor key or a mail provider key never enters the
  repo; the user's postal address goes in config, not hard-coded in
  templates committed to a public repo.
- **Kīrti** (when installed): a finished audit with real before → after counts (e.g. "6 risks
  at risk → 0") is a win; hand it over without any client names in public text.

## Report template

```markdown
# Legal audit (vidhi) · <repo> · <date>
Not legal advice. Facts used: users in <…>; audience <…>; marketing email <yes/no>; subscriptions <yes/no>; user content <yes/no>.

| # | Risk | Status | Evidence | Fixed in | Left for you |
| 1 | Age gate | AT RISK → OK | src/auth/Signup.tsx:42 | a1b2c3d | Parental-consent flow if under-18s in India |
…
```
