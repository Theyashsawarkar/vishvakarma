# The research behind ākarṣaṇa

Evidence labels: **strong** = large randomised tests or peer review; **moderate** =
one big analysis, correlational, or lab work; **weak** = folklore or failed
replication. Most data is from news, YouTube and LinkedIn creators in general,
not developer posts, so the developer-specific rules are inferences.

## Titles

- **Test, don't trust taste** (strong). In 30,000+ real headline A/B tests,
  editors picked winners no better than chance; simpler wording won by ~1%.
  Shulman, Markowitz & Rogers, *Science Advances* 2024. https://news.osu.edu/simple-headlines-attract-more-online-news-readers/
- **Concrete and specific wins** (strong). Numbers and concreteness raised
  clicks in Upworthy's randomised tests; promising to "teach" lowered them;
  pointing ahead ("this one line…") raised them. Banerjee & Urminsky, *Marketing
  Science* 2025. https://home.uchicago.edu/ourminsky/Banerjee_Urminsky_Headlines.pdf
- **Negative words win, fear words lose** (strong). 105,000 variants, 370M
  impressions: each negative word +2.3% clicks, positive words lowered them,
  sad words helped, fear words hurt. Robertson et al., *Nature Human Behaviour*
  2023. https://www.nature.com/articles/s41562-023-01538-4
- **Questions usually lose** (strong). Four studies (53k Reddit posts, 3M
  papers, 22k news A/B tests, a lab study): readers found question titles less
  informative. Fang & Wheeler, *Journal of Consumer Psychology* 2026.
  https://www.gsb.stanford.edu/faculty-research/publications/titles-framed-questions-reduce-reader-engagement
- **"You" only to pick the reader** (moderate). It helped shares in a blog
  study, hurt paid-link clicks by ~36%, and backfired in Upworthy's tests.
- **How-to for search, not feeds** (moderate). "How to" did 49% worse in paid
  feeds; it matches search intent. Use two titles: keyword-first for search,
  hook-first for social.
- **Developers punish bait** (strong). Hacker News rewrites linkbait titles;
  YouTube scores thumbnails by watch time; Facebook demotes withholding
  headlines (2017). https://news.ycombinator.com/newsguidelines.html
- **Stories about a person** (moderate). They did better in A/B data;
  high-arousal stories are shared more (Berger & Milkman 2012).
- **Myths** (weak). Unfinished tasks don't stick in memory better (2025
  meta-analysis on the Zeigarnik effect); "odd numbers get 20% more clicks" has
  no source.
- **The fold** (moderate). LinkedIn cuts at about 210 characters on a laptop and
  about 140 on a phone. X wants the hook in its first line.

## Numbers

- **Relative numbers feel bigger** (strong). A Cochrane review (35 studies)
  found relative and absolute numbers equally understood, but relative ones
  felt bigger and persuaded more. Show the absolute in the post. Akl et al. 2011.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6464912
- **Bigger numerals feel bigger; ratios are felt more than differences** (moderate
  to strong). Pelham et al. 1994; Quattrone & Tversky 1988. A per-year saving
  feels bigger than a per-month one (Burson, Larrick & Lynch 2009).
- **Speed vs time wording** (moderate). Mixing them misleads technical readers
  (Nethercote on the GCC list; CPython 3.11 release notes; LWN threads).
- **Precise reads as measured** (moderate). Jerez-Fernandez et al. 2014; too
  much precision can backfire with experts (Loschelder et al. 2016).

## Covers

- **What wins on LinkedIn** (moderate to strong; 88,550 posts, each compared with
  the same creator's own other posts, multiple-comparison corrected):
  - before → after +76%
  - screenshot of a post or message +61%
  - meme +7% (+27% on advice posts)
  - diagram −11%
  - AI-made −14%
  - offer slab −20%
  - quote card −26%
  - poster −28%

  MagicPost 2026. https://magicpost.in/studies/linkedin-post-images
- **Portrait fills the feed** (moderate). 368,489 single-image LinkedIn posts:
  median engagement 2.83% portrait, 2.54% square, 2.14% landscape. AuthoredUp.
  LinkedIn shows up to 4:5; X shows up to 3:4 uncropped since 2021.
- **A link card alone costs reach** (moderate). On LinkedIn, a link card as the
  only visual cut impressions 35%; image plus URL got 2x the clicks of a card
  alone. X shows no headline under link cards (2023), so the og image carries it.
- **Dwell matters** (strong). LinkedIn's feed predicts the chance a member
  skips a post and demotes likely skips. https://www.linkedin.com/blog/engineering/feed/understanding-feed-dwell-time
- **Attention** (strong).
  - A picture captures attention regardless of its size; text in proportion to
    its area (Pieters & Wedel 2004).
  - Ordered complexity helps and clutter hurts (Pieters, Wedel & Batra 2010).
  - One feature that differs pops out pre-attentively (Treisman).
  - Anything that looks like an ad gets skipped (NN/g).
- **Thumbnails at scale** (moderate). 507k YouTube videos: 4–6 words of text
  most common among winners; drawn arrows and circles slightly more common;
  colour, brightness and contrast made no measurable difference. https://eden.so/blog/what-makes-a-good-youtube-thumbnail/
- **Faces** (strong).
  - A face is seen in ~100 ms.
  - A face looking at the text sends the eye there; one looking at the camera
    takes it from the message (Sajjacholapunt & Ball 2014).
  - On LinkedIn, a posed photo of the person added only +5%.
- **Humour** (strong).
  - It raises attention and liking (Eisend 2009).
  - Humour that lands raises status; humour that fails lowers perceived
    competence (Bitterly et al. 2017).
- **Consistency and habituation** (moderate). Keep distinctive assets fixed
  (Romaniuk); liking follows an inverted U with repetition (Montoya et al.
  2017); repeated identical formats get ignored (banner blindness).
