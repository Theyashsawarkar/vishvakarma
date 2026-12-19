---
paths:
  - "**/*.go"
  - "**/go.mod"
---

# Go rules (pack: go)

- `gofmt`/`goimports` clean; `go vet ./...` and the project's linter (golangci-lint if configured) pass.
- Errors are values: wrap with context (`fmt.Errorf("doing x: %w", err)`), check with `errors.Is/As`;
  never ignore one silently.
- `context.Context` is the first parameter of anything that blocks or calls out; respect cancellation;
  every HTTP client and server has timeouts.
- No goroutine without a way to stop it; protect shared state (mutex or channels); `go test -race` on
  concurrent code.
- Small interfaces defined where they're used; return concrete types.
- Table-driven tests with `t.Run`; run `go test ./...` before done.
