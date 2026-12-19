---
name: vega
description: Make an app fast and prove it - measure first, then work through 31 proven speed fixes in order (skeletons, WebP/AVIF, de-duplicated and debounced requests, pagination, a CDN, background jobs, N+1 queries, compression, Redis caching, timeouts, streamed AI answers, optimistic UI, lazy images, parallel requests, indexes, OpenTelemetry tracing, SSR/SSG, code splitting, virtualized lists, pooling, browser caching, load balancing, self-hosted fonts, real-user monitoring, slow-device testing), each with how to find it, how to fix it in our stacks (Express, Mongoose, Postgres, ioredis, React, Next, Expo) and how to prove it. Use when building, reviewing or auditing any web app, API, backend or mobile app for speed, when a page, screen, endpoint or query is slow, before a launch, or when the user says slow, laggy, janky, performance, speed up, optimise, latency, Core Web Vitals, Lighthouse or load time.
---

# Vega: fast, and proven fast

*Vega* (वेग) is speed, the force of a rushing river. This skill makes an app
fast in a fixed order and never claims a gain it didn't measure.

## The three rules

1. **Measure before you touch anything.** No baseline, no fix. A guess at
   what's slow is usually wrong, and a fix you can't measure can't be told
   apart from a regression.
2. **One change, one measurement.** Change one thing, measure the same way,
   keep it only if the number moved. Record before → after.
3. **Never trade correctness for speed.** A cache that serves stale money, an
   optimistic update with no rollback, or a timeout that drops a payment is a
   bug, not a speed-up. Every optimistic or cached path keeps a way back (the
   user's "always a way back" rule).

## The flow

```
0 Baseline  →  1 Scan  →  2 Triage  →  3 Fix (one at a time)  →  4 Prove  →  5 Guard
```

**0. Baseline.** Capture the numbers that matter for this app before any change:

| Surface | Measure with | Numbers |
| --- | --- | --- |
| Web page | Lighthouse (mobile, throttled) + a real-user monitor if live | LCP, INP, CLS, TTFB, JS shipped (KB), requests |
| API | `autocannon` / `k6` against a staging copy; OpenTelemetry traces | p50 / p95 / p99 latency, req/s, error rate |
| Database | `explain()` (Mongo) / `EXPLAIN ANALYZE` (Postgres); slow query log | docs or rows examined vs returned, ms |
| Mobile (Expo) | a release build on a slow Android phone; React DevTools profiler | cold start, JS FPS, time to first content |

Save them to `perf/baseline.md` (date, commit, device, network profile).

**1. Scan.** `python3 <skill-dir>/scripts/scan.py <repo>` finds leads in the
code (Google-hosted fonts, images not in WebP/AVIF, `<img>` without lazy
loading, blocking third-party scripts, `fetch`/`axios` without a timeout,
awaits inside loops, `SELECT *`, Mongoose queries without `.select`/`.lean`,
heavy dependencies, long lists rendered with `.map`). Leads, not verdicts:
confirm each in the code and the measurements.

**2. Triage.** Order the work by measured cost × reach, not by this list's
order. The usual winners, in practice: N+1 queries and missing indexes,
serial requests that could run in parallel, unpaginated lists, uncompressed
or uncached static files, oversized images and JS, and a server far from its
database.

**3. Fix.** For each item, read its entry in
[`references/playbook.md`](references/playbook.md): why it matters, how to
find it, the fix in our stacks, and the trap to avoid.

**4. Prove.** Re-measure exactly as in step 0. Write before → after in
`perf/baseline.md`. A fix that didn't move a number is reverted unless it
removes risk (a timeout, a pool limit).

**5. Guard.** Keep it fast: a Lighthouse budget or `size-limit` in CI, a slow
query alert, RUM dashboards, an index on every new query path.

## The 31 practices, by layer

| Layer | Practice | Playbook § |
| --- | --- | --- |
| **Measure** | Track real-user speed (RUM) | 1.1 |
| | Trace slow backend requests with OpenTelemetry | 1.2 |
| | Test on slow phones and slow networks | 1.3 |
| **Network and assets** | Serve static files through a CDN | 2.1 |
| | Brotli (or Gzip) compression | 2.2 |
| | Browser caching for static files | 2.3 |
| | Images in WebP or AVIF | 2.4 |
| | Lazy-load images below the screen | 2.5 |
| | Self-host fonts, few weights | 2.6 |
| | Load third-party scripts after the page | 2.7 |
| | Split JavaScript by page | 2.8 |
| | Remove unused dependencies | 2.9 |
| **Rendering** | Render on the server or at build time | 3.1 |
| | Skeleton screens while loading | 3.2 |
| | Update the UI before the server answers (optimistic UI) | 3.3 |
| | Stream AI responses token by token | 3.4 |
| | Virtualize long lists | 3.5 |
| | Prevent unnecessary re-renders | 3.6 |
| **Client data** | Prevent duplicate API calls | 4.1 |
| | Debounce search and autocomplete | 4.2 |
| | Run independent requests in parallel | 4.3 |
| **API and backend** | Paginate API results | 5.1 |
| | Timeouts on every external call | 5.2 |
| | Slow tasks to a background job queue | 5.3 |
| | Cache hot data in Redis | 5.4 |
| **Database** | Fix N+1 queries | 6.1 |
| | Indexes for common queries | 6.2 |
| | Select only the columns (fields) you need | 6.3 |
| | Connection pooling | 6.4 |
| **Infrastructure** | Servers close to the database | 7.1 |
| | Load-balance across several app instances | 7.2 |

## Specialist skills to call

| When | Call |
| --- | --- |
| A slow or unindexed MongoDB query, index design (§6.1-6.3) | `mongodb-query-optimizer` |
| Mongoose schema shape, embedding vs referencing, unbounded arrays | `mongodb-schema-design` |
| Pool size, timeouts, connection errors (§5.2, §6.4) | `mongodb-connection` |
| React / Next.js re-renders, waterfalls, bundle size (§2.8, §3.1, §3.6, §4.3) | `vercel-react-best-practices` |
| React Native / Expo: FPS, startup, lists, images, memory (§1.3, §3.5) | `react-native-best-practices` |
| Explaining a bottleneck to someone (a flame graph, a query path) | `visualize` or `diagram-design` |

## How it fits our other rules

- **Skeletons** follow the Spatial look: tinted glass blocks in the final
  layout's shapes, a slow shimmer that respects reduced motion, never a
  spinner in the middle of an empty page, and no animation under a blur.
- **Self-hosted fonts** also clear a legal risk (Google Fonts sends visitors'
  IP addresses to Google; see `vidhi`). Do both at once.
- **Lists** keep search + sort on the server when paginated (the global rule);
  pagination and search share one query and one index.
- **Design work** still runs through `shilpa`; vega runs after it, before a
  launch, and whenever something feels slow.
- **A measured win** (a p95 from 1.8 s to 240 ms, a page from 2.1 MB to 380 KB)
  goes to Kīrti (when it is installed) with its real numbers.

## Report

End with a table: practice, what was found (file:line or measurement),
what changed, before → after, and what is left (with the reason it was left).
Say plainly which items were not measured.
