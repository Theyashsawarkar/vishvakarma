# Vidhi: the six risks in detail

Each risk: **applies when**, **the law** (with sources, checked 2026-12-19),
**find**, **fix**, **verify**, **left for the user**. Laws change: when a date
or amount matters to a decision, check the source again.

---

## 1. Age gate on signup

**Applies when:** anyone can sign up. Child-directed services carry the heaviest duties; a general-audience service still needs to know when it is collecting a child's data.

**The law**

- **US, COPPA** (under 13). The FTC's amended rule took effect 23 Jun 2025 with
  full compliance required by **22 Apr 2026**. It adds a "mixed audience"
  category that must determine whether a user is a child before collecting
  personal information. The FTC's guidance asks for a **neutral age screen**:
  free entry of month and year of birth, no default to an adult age, nothing
  that hints which answer gets in, and no "puzzle" gates.
  [Federal Register, 22 Apr 2025](https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule),
  [FTC COPPA FAQ](https://ftc.gov/tips-advice/business-center/guidance/complying-coppa-frequently-asked-questions).
- **India, DPDP Act 2023 + Rules 2025** (a child is **under 18**): verifiable
  parental consent before processing a child's data (an adult parent,
  verified via identity details or DigiLocker), and no tracking, behavioural
  monitoring or targeted ads at children, with narrow exemptions. Rules
  notified 13 Nov 2025; the consent and children's provisions are reported
  to apply from about **13 May 2027** (18 months). Check the Gazette text
  before relying on the date.
- **EU, GDPR Art. 8:** for services offered directly to children, parental
  consent below the national age of digital consent (13 to 16, by country).
  The UK adds the Age Appropriate Design Code (under 18).

**Find:** the scanner's `age-gate` findings list signup/register files and
whether they ask for a birth date or age. Also read the terms: "13+" or "18+"
in the terms without any check in the flow is a finding.

**Fix**

1. Ask for **month and year of birth** (day too if 18+ matters) in a neutral
   picker: empty by default, every year selectable, no wording like "you must
   be 13" before the answer. Our picker rule applies (custom picker, no native
   date input).
2. Decide on the **server** from the date (never trust a client flag):
   ```js
   function ageOn(dob, today = new Date()) {
     let a = today.getUTCFullYear() - dob.getUTCFullYear();
     const m = today.getUTCMonth() - dob.getUTCMonth();
     if (m < 0 || (m === 0 && today.getUTCDate() < dob.getUTCDate())) a--;
     return a;
   }
   const minAge = audienceIncludesIndia ? 18 : 13;   // from config, per the facts
   if (ageOn(dob) < minAge) return res.status(403).json({ code: "AGE_BLOCKED" });
   ```
3. **Under the minimum:** block, or route to a verifiable parental-consent
   flow if the product is meant for them (DPDP: a verified adult parent;
   COPPA: one of the FTC's consent methods). Don't store the child's other
   data while blocked.
4. **No retry with a new date:** remember a failed screen (a short-lived,
   non-identifying flag on the device, e.g. an httpOnly cookie or app storage
   for 24 h) and show the same answer if they go back and change the date.
5. Store only what you need: the year of birth or an "is adult" flag, not
   the full date, unless the product needs it.

**Verify:** sign up with ages 12, 13, 17, 18 and a back-button retry; the API
rejects a forged request without a valid date.

**Left for the user:** whether the product is for children at all (if yes,
COPPA and DPDP need more than a gate: notices, parental consent, data
deletion, a security programme; a lawyer).

---

## 2. Self-host fonts

**Applies when:** any page loads fonts from Google Fonts, Adobe Fonts
(Typekit) or another font CDN.

**The law:** LG München I, **3 O 17493/20, 20 Jan 2022**: embedding Google
Fonts sent the visitor's dynamic IP address to Google in the US without
consent; the court awarded **€100** damages under GDPR Art. 82 and ordered it
stopped, noting the fonts can be self-hosted. It triggered a wave of demand
letters in Germany. [The Register](https://www.theregister.com/2022/01/31/website_fine_google_fonts_gdpr/),
[IHK note](https://www.ihk.de/bergische/recht-und-steuern/wettbewerbsrecht/google-fonts-5646176).

**Find:** the scanner's `font-cdn` findings: `fonts.googleapis.com`,
`fonts.gstatic.com`, `use.typekit.net`, `fonts.bunny.net` (EU-hosted, still a
third party), `@import url(...)` of them in CSS, and `next/font/google`
(fine: Next.js downloads the font at build time and serves it itself; report
it as OK).

**Fix:** download the WOFF2 files (or install `@fontsource/<font>` /
`@fontsource-variable/<font>`), serve them from your own origin or CDN,
`@font-face` with `font-display: swap`, remove the `preconnect` and the
stylesheet link. One variable font file instead of many weights (vega §2.6).
Check the licence allows self-hosting (SIL OFL fonts do).

**Verify:** load every page with DevTools Network filtered to `font`: zero
requests to other origins. `curl` the built HTML for the old hosts.

---

## 3. Session replay: off, or consent + masking

**Applies when:** Hotjar, FullStory, Microsoft Clarity, LogRocket, Smartlook,
Mouseflow, Inspectlet, Lucky Orange, OpenReplay, PostHog session recording,
Sentry Replay, Datadog RUM session replay, Amplitude/Mixpanel session replay,
Contentsquare, Quantum Metric or similar records what users do.

**The law**

- **US, California CIPA §631** (wiretapping, two-party consent): a steady
  stream of class actions treats replay scripts as a third party intercepting
  the "contents" of communications; statutory damages are $5,000 per
  violation. **SB 690** (2026) narrows private pen-register suits (§638.51),
  but reports agree it **leaves §631 wiretap claims standing**; its final
  status was reported inconsistently, so check leginfo before relying on it.
  Courts split on what counts as "contents"; the Ninth Circuit revived a
  FullStory claim against Bloomingdale's, and the Third Circuit (May 2026,
  Cabela's) found standing where card data was captured.
  [Duane Morris](https://www.duanemorris.com/alerts/california_sb690_stalls_assembly_cipa_liability_remains_least_through_2026_0725.html),
  [Barnes & Thornburg](https://btlaw.com/en/insights/alerts/2026/cipa-ecpa-website-tracking-privacy-litigation-in-2026).
- **EU/UK, GDPR + ePrivacy:** replay is non-essential tracking: prior opt-in
  consent, a privacy-policy entry, and a data processing agreement with the vendor.
- **India, DPDP:** personal data needs notice and consent for a stated
  purpose; no tracking of children.

**Find:** the scanner's `session-replay` findings (SDK imports, script
hosts, init calls) and `replay-masking` (whether `maskAllInputs`,
`maskAllText`, `blockAllMedia`, `data-private`/`data-hj-suppress`/`fs-exclude`
style options are present).

**Fix, in order of preference**

1. **Turn it off** if nobody looks at the recordings. Delete the SDK and its
   key from config; ask the vendor to delete stored recordings.
2. **Keep it, safely:**
   - Load the SDK **only after opt-in consent** (a real choice, "No" as easy
     as "Yes"), and stop it when consent is withdrawn.
   - **Mask every input and all text by default**; unmask only what's safe:
     ```js
     // PostHog
     posthog.init(key, { disable_session_recording: true, session_recording: { maskAllInputs: true, maskTextSelector: "*" } });
     onConsent(() => posthog.startSessionRecording());
     // Sentry
     Sentry.replayIntegration({ maskAllText: true, maskAllInputs: true, blockAllMedia: true });
     // LogRocket
     LogRocket.init(id, { dom: { inputSanitizer: true, textSanitizer: true } });
     ```
     Hotjar, FullStory and Clarity: turn on their "mask all" / strict mode
     in the dashboard and add their suppress attributes to sensitive elements.
   - **Never record** checkout, payment, login, password reset, health or
     account-settings pages.
   - Name the vendor and purpose in the privacy policy; sign its DPA.

**Verify:** with consent not given, no request to the vendor's host; with
consent, a test recording shows masked fields (open one in the vendor's UI).

**Left for the user:** the consent wording and privacy-policy text (approve
them), the vendor DPA, deleting old recordings.

---

## 4. Marketing email: unsubscribe + postal address

**Applies when:** the app sends commercial email (newsletters, promotions,
"we miss you", product announcements). Transactional mail (receipts, resets,
security alerts) is exempt from most of CAN-SPAM but still needs honest
headers.

**The law**

- **US, CAN-SPAM** ([FTC compliance guide](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business)):
  every commercial email needs a **valid physical postal address** (a street
  address, a USPS-registered PO box, or a private mailbox at a commercial
  mail receiving agency), a **clear way to opt out**, honest From/Subject
  lines, and to be identified as an ad. Opt-outs must be honoured promptly
  (the FTC's older guide: within **10 business days**), the opt-out must work
  for at least **30 days** after sending, with no fee, no login, and no more
  than an email address or one web page. Penalties: up to **$53,088 per
  email** (the 2025 level, unchanged for 2026). Using an email vendor doesn't
  move the responsibility.
- **Gmail and Yahoo bulk-sender rules** (about 5,000+ messages a day to
  Gmail): **one-click unsubscribe** via `List-Unsubscribe` (an HTTPS URL)
  plus `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058), a
  visible unsubscribe link in the body, and unsubscribes honoured within
  **2 days**; also SPF, DKIM and DMARC.
  [AWS overview](https://aws.amazon.com/blogs/messaging-and-targeting/an-overview-of-bulk-sender-changes-at-yahoo-gmail/).
- **EU/UK:** marketing email needs prior consent (or the soft opt-in for
  existing customers) and an easy opt-out in every message.

**Find:** the scanner's `email-template` and `email-send` findings: templates
(MJML, React Email, Handlebars, HTML in `emails/` or `templates/`) and send
calls (nodemailer, SES, SendGrid, Resend, Postmark, Mailgun, Brevo), each
checked for an unsubscribe link, a postal address and List-Unsubscribe headers.

**Fix**

1. **One footer component** used by every marketing template: an
   unsubscribe link, the postal address (from config, given by the user),
   and why they're receiving it.
2. **Headers** on every marketing send:
   ```js
   const token = signUnsubscribeToken(user.id, list);            // HMAC, no login needed
   const url = `${BASE}/unsubscribe?t=${token}`;
   await transport.sendMail({ to, subject, html,
     headers: { "List-Unsubscribe": `<${url}>, <mailto:unsubscribe@${DOMAIN}?subject=${token}>`,
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } });
   ```
3. **The endpoint:** `POST /unsubscribe` (one-click, no page, no login) and
   `GET /unsubscribe` (a page with one button, and options to pick lists).
   Record the opt-out at once; the send path checks it before every
   marketing send (a suppression list).
4. Keep transactional mail on a separate stream so an unsubscribe never
   blocks password resets.

**Verify:** send a test campaign to a test inbox: header present, link
works without login, the address shows, and a second send is suppressed.

**Left for the user:** the postal address (a PO box or virtual mailbox if
they don't want their home address in every email), consent records for EU
subscribers.

---

## 5. Renewal terms next to the subscribe button

**Applies when:** anything renews or converts on its own (monthly or yearly
plans, free trials that become paid).

**The law**

- **California Automatic Renewal Law** (Bus. & Prof. Code §17600 and after):
  the auto-renewal terms must be shown **clearly and conspicuously, before
  the subscription is fulfilled and in visual proximity to the request for
  consent**; the business must get the consumer's **affirmative consent** to
  those terms, send an **acknowledgment** (with the terms and how to cancel),
  and allow **online cancellation**. **AB 2863**, for contracts made or
  renewed from **1 Jul 2025**: express affirmative consent to the renewal
  terms specifically, free-to-pay conversions covered, click-to-cancel,
  limits on save attempts, annual reminders and notice of price changes.
  [Fenwick](https://fenwick.com/insights/publications/california-tightens-requirements-for-automatically-renewing-subscriptions),
  [DWT](https://dwt.com/insights/2024/10/ab-2863-updates-california-automatic-renewal-law).
  The terms to show: that it renews until cancelled, the cancellation
  policy, the recurring charge and when it is charged (and that it may
  change, by how much if known), the length of the term, any minimum.
- **US federal, ROSCA:** clear disclosure of all material terms before
  billing information is collected, express informed consent, and a simple
  way to stop recurring charges. The FTC's 2024 "click-to-cancel" rule was
  **vacated by the Eighth Circuit in July 2025**; the FTC began new
  rulemaking in March 2026, with no new rule as of December 2026. The FTC
  still brings cases under ROSCA and Section 5.
  [Jones Day](https://www.jonesday.com/en/insights/2026/05/ftc-revives-clicktocancel-rule-new-risks-for-subscription-businesses).
- **India:** the RBI's e-mandate rules require pre-debit notifications and
  an easy way to withdraw a recurring card mandate; the Consumer Protection
  Act's dark-pattern guidelines (2023) list "subscription traps".

**Find:** the scanner's `subscribe-button` findings (Subscribe, Start
trial, Upgrade, Buy plan buttons; Stripe Checkout `mode: "subscription"`;
Razorpay subscriptions; RevenueCat/StoreKit/Play Billing paywalls) and
whether renewal words (renews, cancel, per month, /mo, billed) appear near the
button.

**Fix:** directly above or below the button, in body-size text with full
contrast (never grey fine print, never behind a "details" toggle):

> **₹499 a month, renews automatically until you cancel.** Charged today and
> on the same date each month. Cancel any time in Settings → Plan; you keep
> access until the end of the period.

For a trial: "Free for 7 days, then ₹499 a month until you cancel. We'll
remind you 3 days before the first charge." Then:

- Consent: the button itself names the commitment ("Start plan, ₹499/month")
  or an unticked checkbox next to the terms; never pre-ticked.
- A confirmation email with the same terms and a cancel link.
- Cancel online in a few steps, no phone call needed; any "save" offer is
  one screen and can be declined.
- In apps, the App Store and Play Store sheets show the price; the paywall
  still states the renewal terms next to the button.

**Verify:** a screenshot of each paywall and checkout shows the terms within
the same view as the button at phone and desktop sizes; cancel works online.

**Left for the user:** the exact prices and terms (approve the wording), the
reminder emails, the cancellation flow if it doesn't exist yet.

---

## 6. Register a DMCA agent

**Applies when:** users can post or upload content that others see (and the
service is used in the US). Without a registered agent, a service loses the
§512(c) safe harbor for content its users store.

**The law:** 17 U.S.C. §512(c)(2): the service must **designate an agent**
to receive takedown notices, **publish** the agent's name, address, phone
and email on its site, and **file the same details** with the Copyright
Office, which keeps a public directory; the site and the directory must
match and stay current. Since 1 Dec 2016, filing is online only (37 CFR
201.38); a designation **expires after 3 years** unless renewed; the fee is
**$6** per designation, amendment or renewal. §512(i): adopt, reasonably
implement and tell users about a **policy to terminate repeat infringers**.
[Copyright Office DMCA directory](https://copyright.gov/dmca-directory/),
[FAQ](https://www.copyright.gov/dmca-directory/faq.html).

**Find:** the scanner's `user-content` (uploads, posts, comments, profile
images) and `dmca-page` (a copyright/DMCA page or route) findings.

**Walk the user through it** (they do the sign-in and the payment):

1. Gather: the legal name of the service provider (the company, or the
   person if there is no company), its address, **every name the service
   goes by** (app names, domains, brand names: all of them), the agent's name
   or role ("Copyright Agent"), a mailing address, phone and email (use a
   role inbox like `copyright@<domain>`; a PO box is allowed for the agent).
2. Open [dmca.copyright.gov](https://dmca.copyright.gov), create the
   account (the user signs in; sutradhar hands this over), choose "Designate
   an agent", fill in the details from step 1, pay $6 (the user pays), and
   download the confirmation.
3. **Publish the same details** on the site: a `/copyright` (or `/dmca`)
   page linked from the footer and the terms, with how to send a notice
   (the elements in §512(c)(3)) and how a user can counter-notify.
4. **Repeat-infringer policy:** add it to the terms and implement it (count
   valid notices per account; suspend after a stated number; keep a log).
5. **Calendar:** renew before 3 years are up (the Office sends reminders to
   the account email); amend whenever any detail changes.
6. Build the notice inbox into ops: acknowledge, remove or disable access
   expeditiously, notify the uploader, handle counter-notices (restore in
   10-14 business days unless the claimant files suit).

**Verify:** the directory entry is searchable by every service name, and the
site page matches it word for word.

**Left for the user:** all of steps 1-2, and approving the policy text.
