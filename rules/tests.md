---
paths:
  - "**/{test,tests,__tests__,spec,e2e}/**"
  - "**/*.{test,spec}.{js,ts,jsx,tsx,mjs,py}"
  - "**/test_*.py"
  - "**/*_test.go"
  - "**/playwright.config.*"
---

# Testing rules (pack: tests)

- A bug fix starts with a test that fails for that bug; a feature ships with tests of what it promises.
- Test behaviour through the public surface (HTTP, CLI, exported functions), not private internals.
- Made-up data only (the global no-secrets rule): no real names, numbers, addresses or tokens in fixtures.
- Deterministic: no real network, clock or randomness without a seed or a fake; no sleeps to wait
  (poll for the condition, Playwright's auto-waiting locators, fake timers).
- One reason to fail per test; names say what's expected ("rejects an expired token").
- End-to-end (Playwright): role-based locators (`getByRole`, `getByLabel`), not CSS paths; isolated
  state per test; traces on failure.
- Run the suite (and the linter) before calling work done; never skip or weaken a test to make it pass.
