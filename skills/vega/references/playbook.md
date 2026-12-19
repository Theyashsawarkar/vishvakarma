# Vega playbook

Each practice: **why**, **find** (how to see it), **fix** (our stacks), **trap**
(what goes wrong), **prove** (the number that should move). Read only the
sections you need.

---

## 1. Measure

### 1.1 Track real-user speed (RUM)

- **Why:** lab tests run on a fast laptop. Real users are on mid-range phones
  and patchy networks; their numbers are the truth.
- **Find:** is there any RUM? Look for `web-vitals`, Sentry Performance,
  Datadog RUM, Vercel Speed Insights, Cloudflare Web Analytics, PostHog.
- **Fix:** smallest version, no vendor:
  ```js
  import { onLCP, onINP, onCLS, onTTFB } from "web-vitals";
  const send = (m) => navigator.sendBeacon("/rum", JSON.stringify({ n: m.name, v: m.value, r: m.rating, p: location.pathname }));
  [onLCP, onINP, onCLS, onTTFB].forEach((f) => f(send));
  ```
  Store per route; look at p75, the number Google uses.
- **Trap:** RUM that also records sessions is a legal risk (see `vidhi`,
  session replay). Metrics only, no input content.
- **Prove:** p75 LCP, INP, CLS per route, over a week.

### 1.2 Trace slow backend requests with OpenTelemetry

- **Why:** a slow endpoint is usually one slow span (a query, an external
  call). Traces show which.
- **Find:** `@opentelemetry/*` in package.json; otherwise there are no traces.
- **Fix (Node, load before anything else):**
  ```js
  // tracing.js, run with: node --import ./tracing.js server.js
  import { NodeSDK } from "@opentelemetry/sdk-node";
  import { getNodeAutoInstrumentations } from "@opentelemetry/auto-instrumentations-node";
  import { OTLPTraceExporter } from "@opentelemetry/exporter-trace-otlp-http";
  new NodeSDK({ traceExporter: new OTLPTraceExporter(), instrumentations: [getNodeAutoInstrumentations()] }).start();
  ```
  Auto-instrumentation covers http, express, mongoose/mongodb, pg, ioredis.
  Send to Jaeger or Grafana Tempo locally, or any OTLP backend. Sample (10%)
  in production.
- **Trap:** never put tokens, passwords or personal data in span attributes.
- **Prove:** the top 5 slowest routes by p95, each with its slowest span.

### 1.3 Test on slow phones and networks

- **Why:** a fast dev machine hides main-thread work and round trips.
- **Fix:** Chrome DevTools: CPU 4× slowdown + "Slow 4G". Lighthouse mobile.
  For Expo, a release build (`eas build --profile preview`) on the slowest
  Android at hand; dev builds are much slower and lie.
- **Prove:** the same journeys timed on the slow profile, before and after.

---

## 2. Network and assets

### 2.1 Serve static files through a CDN

- **Why:** files served from a nearby edge arrive in tens of ms, not hundreds.
- **Find:** are JS, CSS, images and fonts served from the app server
  (`express.static`) to the world?
- **Fix:** e.g. S3 + CloudFront (or Cloudflare, Vercel's edge). Put
  hashed build files and user uploads behind CloudFront; the app serves only
  HTML and the API.
- **Trap:** a CDN in front of HTML or API responses needs correct
  `Cache-Control`, or users see each other's pages.
- **Prove:** TTFB for a static file from two regions; origin request count.

### 2.2 Brotli (or Gzip) compression

- **Why:** text (HTML, JS, CSS, JSON, SVG) shrinks 70-90%.
- **Find:** `curl -sI -H 'Accept-Encoding: br, gzip' <url> | grep -i content-encoding`.
- **Fix:** best done at the edge (CloudFront "compress objects automatically",
  nginx `brotli on;`) or pre-compressed at build time. In Express:
  ```js
  import compression from "compression";
  app.use(compression()); // gzip; for Brotli, serve .br files built ahead or use the CDN
  ```
- **Trap:** don't compress images, video or zips again; don't compress
  responses that mix a secret with attacker-controlled input over HTTPS
  (BREACH), e.g. CSRF tokens echoed with query text.
- **Prove:** transfer size of the main JS and the largest JSON response.

### 2.3 Browser caching for static files

- **Fix:** fingerprinted files (`app.3f9a1c.js`):
  `Cache-Control: public, max-age=31536000, immutable`. HTML:
  `Cache-Control: no-cache` (revalidate each time). API: decide per route.
  ```js
  app.use("/assets", express.static("dist/assets", { immutable: true, maxAge: "1y" }));
  ```
- **Trap:** `immutable` on a file whose name doesn't change on deploy means
  users keep the old file for a year.
- **Prove:** repeat-visit requests and bytes (DevTools, "Disable cache" off).

### 2.4 Images in WebP or AVIF

- **Why:** AVIF is often ~50% smaller than JPEG at the same look, WebP ~25-35%.
- **Find:** the scanner lists `.png/.jpg/.jpeg/.gif` over 100 KB and `<img>`
  tags pointing at them.
- **Fix:** convert at build or upload time (`sharp`), serve with `<picture>`:
  ```html
  <picture>
    <source srcset="hero.avif" type="image/avif">
    <source srcset="hero.webp" type="image/webp">
    <img src="hero.jpg" width="1200" height="630" alt="…">
  </picture>
  ```
  Next.js: `next/image` does it. Expo: `expo-image` (caches, supports WebP/AVIF).
  Always set `width`/`height` (or `aspect-ratio`) so nothing jumps (CLS).
- **Trap:** keep PNG for screenshots with text if AVIF blurs them; check by eye.
- **Prove:** image bytes on the heaviest page; LCP.

### 2.5 Lazy-load images below the screen

- **Fix:** `loading="lazy" decoding="async"` on images below the fold. The
  hero (LCP) image is the opposite: no lazy, `fetchpriority="high"`.
- **Trap:** lazy-loading the LCP image makes LCP worse.
- **Prove:** first-load bytes and requests; LCP unchanged or better.

### 2.6 Self-host fonts, few weights

- **Why:** a Google Fonts link is two extra connections before text shows,
  and (in the EU) a GDPR problem. Each weight is another file.
- **Find:** `fonts.googleapis.com`, `fonts.gstatic.com`, `use.typekit.net`.
- **Fix:** download WOFF2 (or `@fontsource/<font>` packages), serve from your
  own origin or CDN, one variable font file instead of 4-6 static weights,
  subset to the scripts you use, `font-display: swap`, preload only the one
  used above the fold:
  ```html
  <link rel="preload" href="/fonts/inter-var.woff2" as="font" type="font/woff2" crossorigin>
  ```
- **Trap:** check the font's licence allows self-hosting (OFL fonts do).
- **Prove:** time to first text paint; requests to third-party origins = 0.

### 2.7 Load third-party scripts after the page

- **Find:** `<script src="https://…">` without `async`/`defer`, tag managers,
  chat widgets, analytics in `<head>`.
- **Fix:** `defer` (keeps order) or `async`; load chat widgets on first
  interaction or idle (`requestIdleCallback`); Next.js `<Script strategy="lazyOnload">`.
- **Trap:** consent scripts must still run first where consent is required.
- **Prove:** Total Blocking Time / INP; main-thread time by third parties.

### 2.8 Split JavaScript by page

- **Fix:** route-level dynamic imports (`React.lazy` + `Suspense`,
  `import()` in Vite, automatic in Next.js app router); heavy widgets (charts,
  editors, maps) imported only where used. Check with
  `npx vite-bundle-visualizer` or `@next/bundle-analyzer`.
- **Trap:** too many tiny chunks become a waterfall; split by route and by
  heavy feature, not by every component.
- **Prove:** JS kB on the first route; INP.

### 2.9 Remove unused dependencies

- **Find:** `npx knip` (unused files, exports and deps) or `npx depcheck`;
  `npx cost-of-modules` for weight. The scanner flags known heavy packages
  (moment, lodash full import, etc.).
- **Fix:** remove; replace moment with `Intl`/`date-fns`, `lodash` with
  per-function imports or native methods.
- **Trap:** knip can miss dynamic requires and config-loaded plugins; run the
  tests and the build after each removal.
- **Prove:** install size, bundle kB, cold start (serverless).

---

## 3. Rendering

### 3.1 Render on the server or at build time

- **Why:** HTML that arrives with content paints before JS runs.
- **Fix:** marketing and content pages: static (SSG) at build time. Pages
  with per-user data: SSR or streaming SSR (Next.js app router, Remix). A
  client-only SPA dashboard can stay client-rendered if it's behind login and
  the shell is fast.
- **Trap:** SSR without caching can make TTFB worse; cache rendered HTML at
  the CDN where it's the same for everyone.
- **Prove:** LCP and FCP on the slow profile.

### 3.2 Skeleton screens

- **Fix:** while data loads, show placeholders in the exact shape and size of
  the content (no layout jump when it arrives). Spatial: tinted glass blocks,
  a slow shimmer that stops under `prefers-reduced-motion`. Show a skeleton
  only after ~150-300 ms so fast loads don't flash.
- **Trap:** a skeleton that doesn't match the final layout causes CLS.
- **Prove:** CLS; perceived wait (users report "faster" even at equal time).

### 3.3 Optimistic UI

- **Fix:** update the screen at once, send the request, roll back on error
  with a visible notice and an undo. TanStack Query `onMutate` / `onError`
  rollback; React 19 `useOptimistic`.
- **Trap:** never optimistic for payments, deletes that can't be undone, or
  anything with legal weight; always roll back visibly (always a way back).
- **Prove:** time from tap to visible change (should be < 100 ms).

### 3.4 Stream AI responses token by token

- **Fix (Express + Anthropic SDK, server-sent events):**
  ```js
  app.post("/ask", async (req, res) => {
    res.set({ "Content-Type": "text/event-stream", "Cache-Control": "no-cache", Connection: "keep-alive" });
    const stream = client.messages.stream({ model, max_tokens: 1024, messages: req.body.messages });
    stream.on("text", (t) => res.write(`data: ${JSON.stringify(t)}\n\n`));
    stream.on("end", () => res.end());
    stream.on("error", () => res.end());
    req.on("close", () => stream.abort());
  });
  ```
  Client: `fetch` + `ReadableStream` reader, append as it arrives. Behind
  nginx: `proxy_buffering off;` or the stream arrives all at once.
- **Trap:** compression middleware can buffer SSE; exclude the route.
- **Prove:** time to first token vs time to full answer.

### 3.5 Virtualize long lists

- **Fix:** web: `@tanstack/react-virtual`; React Native/Expo: `FlashList`
  (`@shopify/flash-list`) instead of `ScrollView` + `.map` or a plain
  `FlatList` for big lists. Paginate first (5.1); virtualize what's loaded.
- **Trap:** find-in-page and screen readers only see rendered rows; keep
  server search (the search + sort rule) so nothing is unreachable.
- **Prove:** render time and memory with 1,000+ rows; scroll FPS.

### 3.6 Prevent unnecessary re-renders

- **Find:** React DevTools Profiler, "Highlight updates"; `why-did-you-render`.
- **Fix:** keep state close to where it's used; split contexts (a context
  value object changes every render unless memoised); `React.memo` on heavy
  pure components; stable callbacks (`useCallback`) only where a memoised
  child needs them; the React Compiler where the project can use it.
- **Trap:** memoising everything costs more than it saves; measure first.
- **Prove:** commits and render ms for the slow interaction (INP).

---

## 4. Client data

### 4.1 Prevent duplicate API calls

- **Find:** the network tab shows the same request twice or more on one page
  (two components fetching the same thing, StrictMode double effects, retries).
- **Fix:** one data layer with request de-duplication and caching (TanStack
  Query / SWR key the request; same key = one request). For hand-rolled
  fetches, share the in-flight promise:
  ```js
  const inflight = new Map();
  export function once(key, fn) {
    if (!inflight.has(key)) inflight.set(key, fn().finally(() => inflight.delete(key)));
    return inflight.get(key);
  }
  ```
  Server side: an idempotency key on POSTs that create things (payments,
  orders) so a double tap doesn't create two.
- **Prove:** requests per page load.

### 4.2 Debounce search and autocomplete

- **Fix:** wait ~250-300 ms after the last keystroke, cancel the previous
  request, ignore late answers:
  ```js
  let timer, ctrl;
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      ctrl?.abort(); ctrl = new AbortController();
      try { render(await (await fetch(`/search?q=${encodeURIComponent(input.value)}`, { signal: ctrl.signal })).json()); }
      catch (e) { if (e.name !== "AbortError") showError(e); }
    }, 275);
  });
  ```
- **Prove:** requests per typed word; result flicker gone.

### 4.3 Run independent requests in parallel

- **Find:** the scanner flags consecutive `await`s; DevTools shows a waterfall.
- **Fix:** `const [user, orders] = await Promise.all([getUser(id), getOrders(id)]);`
  Use `Promise.allSettled` when one failing shouldn't sink the rest.
- **Trap:** don't parallelise calls that depend on each other or that hit a
  rate limit; cap concurrency for big fan-outs (`p-limit`).
- **Prove:** endpoint or page time (should approach the slowest call, not the sum).

---

## 5. API and backend

### 5.1 Paginate API results

- **Fix:** cursor pagination for feeds and large tables (stable under
  inserts), offset only for small admin lists. Mongoose:
  ```js
  const q = after ? { _id: { $lt: after } } : {};
  const items = await Item.find(q).sort({ _id: -1 }).limit(limit + 1).select("title owner createdAt").lean();
  const next = items.length > limit ? items.pop()._id : null;
  ```
  Postgres: `WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC LIMIT $3`.
  Cap `limit` on the server (e.g. ≤ 100).
- **Trap:** sort must have a unique tie-break (`_id`/`id`), or rows repeat
  or vanish between pages (the search + sort rule asks for this too).
- **Prove:** response size and p95 for the list endpoint.

### 5.2 Timeouts on every external call

- **Find:** the scanner flags `fetch`/`axios`/`got` without a timeout or signal.
- **Fix:**
  ```js
  await fetch(url, { signal: AbortSignal.timeout(5000) });
  const http = axios.create({ timeout: 5000 });
  ```
  Also: Mongoose `serverSelectionTimeoutMS`, `socketTimeoutMS`; pg
  `statement_timeout`; ioredis `commandTimeout`. Retry only idempotent calls,
  with backoff and jitter; a circuit breaker for flaky providers.
- **Trap:** a timeout shorter than the provider's normal p99 turns slow into
  broken; set from measured latency.
- **Prove:** p99 under a provider outage (stub the provider slow).

### 5.3 Move slow tasks to a background job queue

- **What:** sending email, image/video processing, PDF generation, webhooks
  out, AI calls whose answer isn't needed in the response, imports/exports.
- **Fix:** BullMQ on the Redis we already run:
  ```js
  import { Queue, Worker } from "bullmq";
  const q = new Queue("mail", { connection });
  await q.add("welcome", { userId }, { attempts: 5, backoff: { type: "exponential", delay: 2000 }, removeOnComplete: 1000 });
  new Worker("mail", async (job) => sendWelcome(job.data.userId), { connection, concurrency: 5 });
  ```
  The request returns 202 with a job id; the UI polls or gets a push.
- **Trap:** jobs run at least once; make them idempotent.
- **Prove:** p95 of the request that used to do the work.

### 5.4 Cache hot data in Redis

- **Fix (cache-aside with ioredis):**
  ```js
  async function cached(key, ttl, load) {
    const hit = await redis.get(key);
    if (hit) return JSON.parse(hit);
    const value = await load();
    await redis.set(key, JSON.stringify(value), "EX", ttl);
    return value;
  }
  ```
  Delete the key when the data changes; add jitter to TTLs; for very hot keys,
  guard against a stampede (a short lock or serve-stale-while-refresh).
- **Trap:** never cache per-user or permission-dependent data under a shared
  key; never cache money or stock counts without an invalidation plan.
- **Prove:** hit rate, p95 of the endpoint, database load.

---

## 6. Database

### 6.1 Fix N+1 queries

- **Find:** the scanner flags an `await` on a model or query inside a loop;
  traces show the same query many times per request.
- **Fix (Mongoose):** fetch the related docs once:
  ```js
  const posts = await Post.find(q).lean();
  const authors = await User.find({ _id: { $in: posts.map((p) => p.author) } }).select("name avatar").lean();
  const byId = new Map(authors.map((a) => [String(a._id), a]));
  ```
  or `.populate("author", "name avatar")` (one extra query, not N), or an
  aggregation `$lookup`. SQL: a `JOIN` or `WHERE id = ANY($1)`; Prisma
  `include`; DataLoader for GraphQL.
- **Prove:** queries per request (from traces) and p95.

### 6.2 Indexes for common queries

- **Find:** Mongo `explain("executionStats")`: `COLLSCAN`, or
  `totalDocsExamined` ≫ `nReturned`; the profiler / Atlas slow queries.
  Postgres: `EXPLAIN (ANALYZE, BUFFERS)` showing `Seq Scan` on a big table;
  `pg_stat_statements` for the top queries.
- **Fix:** a compound index matching filter, then sort (Mongo: equality →
  sort → range). `schema.index({ owner: 1, createdAt: -1 })`. Postgres:
  `CREATE INDEX CONCURRENTLY …`. Text search: a text index or Atlas Search /
  Postgres `tsvector` + GIN, and `pg_trgm` for "contains".
- **Trap:** every index slows writes and takes memory; drop unused ones
  (`$indexStats`, `pg_stat_user_indexes`). Build big indexes off-peak.
- **Prove:** docs/rows examined vs returned; query ms.

### 6.3 Select only the fields you need

- **Fix:** Mongoose `.select("title price")` and `.lean()` for read-only
  results (plain objects, much less memory and CPU); SQL: name the columns,
  never `SELECT *` in app code; Prisma `select`.
- **Trap:** `.lean()` skips getters, virtuals and defaults; use it where the
  code doesn't rely on them.
- **Prove:** response bytes; query time; Node heap.

### 6.4 Connection pooling

- **Fix:** one pool per process, created at start-up, never per request.
  Mongoose `maxPoolSize` (default 100; size to the work, e.g. 10-30);
  `pg.Pool({ max: 10-20 })`; behind serverless or many instances, PgBouncer
  (transaction mode) or Prisma Accelerate / RDS Proxy.
- **Trap:** instances × pool size must stay under the database's connection
  limit.
- **Prove:** p95 under load; "too many connections" errors gone.

---

## 7. Infrastructure

### 7.1 Servers close to the database

- **Why:** an API in Mumbai talking to a database in Virginia pays ~200 ms
  per query round trip; ten queries is two seconds.
- **Find:** compare regions of the app (EC2/ECS/Lambda) and the database
  (Atlas cluster, RDS); measure one `SELECT 1` / `ping` round trip from the app.
- **Fix:** same region (ideally same AZ for hot paths); move the smaller one.
  Users far away get a CDN and edge caching, not a far-away database.
- **Prove:** round-trip ms; endpoint p95.

### 7.2 Load-balance across several app instances

- **Fix:** ≥ 2 instances behind an ALB (or ECS service with desired count 2+),
  health checks on a cheap `/health`, Node's `cluster` or PM2 to use every CPU
  on a box. Sessions in Redis, not in memory; uploads to S3, not local disk.
- **Trap:** in-memory caches, rate limits and WebSocket rooms break across
  instances; move them to Redis (and use sticky sessions or a Redis adapter
  for sockets).
- **Prove:** req/s at a fixed p95; zero-downtime deploys.
