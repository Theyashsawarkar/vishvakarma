---
paths:
  - "**/{routes,controllers,handlers,api,middleware,middlewares,services}/**"
  - "**/*.{route,routes,controller,handler,service,middleware}.{js,ts,mjs,py}"
  - "**/{server,app,index,main}.{js,ts,mjs}"
  - "**/{app,main,api}.py"
---

# API rules (pack: api)

Condensed from the Zalando RESTful API Guidelines (CC-BY-4.0), RFC 9457 and the OWASP API Security Top 10.

**Shape:**
- Resources are plural nouns (`/campaigns/{id}`); verbs are HTTP methods. GET never changes state;
  PUT and DELETE are idempotent; a POST that creates or charges accepts an `Idempotency-Key`.
- Status codes say what happened: 200/201 (+`Location`)/204, 400 bad input, 401 not signed in,
  403 not allowed, 404, 409 conflict, 422 invalid, 429 slow down (+`Retry-After`), 5xx only for
  our faults.
- Errors are `application/problem+json` (RFC 9457): `type`, `title`, `status`, `detail`, plus a
  field list for validation errors. Never a stack trace or SQL to the client.
- Lists are paginated with a server-side cap (cursor for feeds, stable sort with a tie-break),
  and search + sort + filters combine (the house rule).
- Additive changes only within a version; breaking ones get a new version, and the old one a
  deprecation date (`Deprecation`/`Sunset` headers).

**Security (OWASP API Top 10):**
- Check authorisation on every object, on the server: the caller owns or may see this id (BOLA,
  the #1 API risk). Never trust ids, roles or prices from the client.
- Validate every input against a schema (zod, joi, pydantic) and allow-list the fields a caller
  may set (no mass assignment). Parameterised queries only; no `$where` or string-built queries.
- Rate-limit sign-in, OTP, password reset and anything that costs money; lock out by account and IP.
- Secrets from the environment or a secret store, never in code, logs or responses. `helmet` (or
  equivalent) headers; CORS allow-list, never `*` with credentials.

**Reliability:**
- Every outbound call has a timeout; retries only for idempotent calls, with backoff and jitter.
- Slow work (mail, media, AI, webhooks) goes to a queue; jobs are idempotent.
- Structured logs with a request id; no personal data or tokens in logs.
- Health endpoint that checks dependencies; graceful shutdown (stop accepting, drain, close pools).
