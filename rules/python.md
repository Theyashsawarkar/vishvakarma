---
paths:
  - "**/*.py"
  - "**/pyproject.toml"
---

# Python rules (pack: python)

- Follow the project's own style and tools first (its ruff/black/mypy config, its CLAUDE.md).
- Type hints on public functions; `pathlib` for paths; f-strings; `dataclasses` for plain records.
- Standard library before a dependency when it does the job well (many of our tools are stdlib-only
  on purpose: check the project's rules before adding one).
- Subprocess: a list of args, never `shell=True` with interpolated input; set `timeout=`; check the
  return code. Run interpreters on untrusted files with `-I`.
- Files: write atomically (temp file, `os.replace`), keep permissions, `encoding="utf-8"` explicitly.
- Errors: catch the narrowest exception; never a bare `except:`; log with `logging`, diagnostics to stderr.
- Tests next to the change (`unittest` or the project's pytest); run them and the linter before done.
