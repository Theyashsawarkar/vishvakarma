#!/usr/bin/env python3
"""vega scan: find speed leads in a repository.

Usage: python3 scan.py <repo> [--json] [--all]

--all also scans one-off code (scripts/, tools/, bin/, migrations/), skipped by default.

Leads, not verdicts: every finding points at a playbook section to confirm
against measurements before anything changes. Standard library only.
"""
import json
import os
import re
import sys

SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".expo", "coverage", "out", ".turbo", "vendor",
             ".venv", "venv", "__pycache__", ".cache", "android", "ios", "Pods", ".hallmark", "public/build"}
CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro"}
MARKUP_EXT = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".ejs", ".hbs", ".njk", ".liquid"}
STYLE_EXT = {".css", ".scss", ".sass", ".less"}
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif"}
HEAVY = {
    "moment": "use Intl.DateTimeFormat or date-fns",
    "lodash": "import single functions (lodash/get) or use native methods",
    "jquery": "native DOM APIs",
    "request": "deprecated; use fetch with AbortSignal.timeout",
    "aws-sdk": "AWS SDK v2; move to modular @aws-sdk/client-* (v3)",
    "core-js": "check it is needed for your browser targets",
    "faker": "a dev dependency, not a runtime one",
}

findings = []


def add(rule, section, path, line, text, hint):
    findings.append({"rule": rule, "section": section, "file": path, "line": line,
                     "excerpt": text.strip()[:140], "hint": hint})


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            yield os.path.join(d, f)


def is_test(path):
    return bool(re.search(r"(\.test\.|\.spec\.|/tests?/|/__tests__/|/fixtures?/|/e2e/|/seeds?/)", "/" + path))


LOOP_START = re.compile(r"^\s*(for\s*\(|for\s+await\s*\(|while\s*\(|.*\.forEach\(\s*async)")
DB_CALL = re.compile(r"await\s+[\w.]*(find|findOne|findById|findMany|findUnique|countDocuments|aggregate|query|execute|"
                     r"select|insert|update|save|get|fetch|axios|request|populate)\w*\s*\(", re.I)
FETCH = re.compile(r"(?<![\w.])fetch\(\s*[^)\s{]")
METHOD_DEF = re.compile(r"^\s*(async\s+)?(fetch|get|request)\s*\(")
AXIOS_CALL = re.compile(r"\baxios\.(get|post|put|patch|delete|request)\(")
SELECT_STAR = re.compile(r"select\s+\*\s+from", re.I)
MONGOOSE_READ = re.compile(r"\b[A-Z][a-z]\w*\.(find|findOne|findById)\((?![^)]*=>)")
AWAIT_DECL = re.compile(r"^\s*(const|let|var)\s+(\{[^}]*\}|\[[^\]]*\]|\w+)\s*=\s*await\s+(.+)")
IMG_TAG = re.compile(r"<(img|Image)\b[^>]*>", re.I | re.S)
SCRIPT_TAG = re.compile(r"<script\b[^>]*\bsrc=[\"']https?://[^>]*>", re.I)
FONT_HOST = re.compile(r"(fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net)")


def names(decl):
    return set(re.findall(r"[A-Za-z_]\w*", decl)) - {"const", "let", "var"}


ALL = "--all" in sys.argv


def scan_code(path, rel, text, lines, ext):
    test = is_test(rel) or (not ALL and bool(re.match(r"(scripts?|tools|bin|migrations?)/", rel)))
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if s.startswith("//") or s.startswith("*"):
            continue
        if FONT_HOST.search(ln):
            add("font-third-party", "2.6", rel, i, ln, "self-host the fonts (and see vidhi: fonts)")
        if test:
            continue
        if FETCH.search(ln) and not METHOD_DEF.match(ln) and "signal" not in ln:
            window = " ".join(lines[i - 1:i + 5])
            if "signal" not in window and "timeout" not in window.lower():
                add("no-timeout", "5.2", rel, i, ln, "fetch without a signal: add AbortSignal.timeout(ms)")
        if AXIOS_CALL.search(ln) and "timeout" not in " ".join(lines[i - 1:i + 4]):
            add("no-timeout", "5.2", rel, i, ln, "axios call: set timeout (or use an instance created with one)")
        if SELECT_STAR.search(ln):
            add("select-star", "6.3", rel, i, ln, "name the columns you need")
        if MONGOOSE_READ.search(ln):
            stmt = " ".join(lines[i - 1:i + 7])
            if ".lean(" not in stmt and ".select(" not in stmt and "projection" not in stmt:
                add("mongoose-full-docs", "6.3", rel, i, ln, "read-only query: add .select(...) and .lean()")
    # awaits inside loops (N+1 leads)
    depth_loop = []
    for i, ln in enumerate(lines, 1):
        if LOOP_START.match(ln):
            depth_loop.append(i)
        if depth_loop and DB_CALL.search(ln) and i - depth_loop[-1] <= 8 and not test:
            add("await-in-loop", "6.1", rel, i, ln, f"await inside the loop at line {depth_loop[-1]}: batch it ($in / JOIN / Promise.all)")
            depth_loop.pop()
        if depth_loop and i - depth_loop[-1] > 8:
            depth_loop.pop()
    # consecutive independent awaits (parallel candidates)
    for i in range(len(lines) - 1):
        a, b = AWAIT_DECL.match(lines[i]), AWAIT_DECL.match(lines[i + 1])
        if a and b and not test:
            if not (names(a.group(2)) & set(re.findall(r"[A-Za-z_]\w*", b.group(3)))):
                add("serial-awaits", "4.3", rel, i + 1, lines[i] + " / " + lines[i + 1].strip(),
                    "two awaits that look independent: Promise.all")
    # React Native: ScrollView + map
    if ext in {".jsx", ".tsx", ".js"} and "react-native" in text and "<ScrollView" in text and re.search(r"\.map\(", text):
        add("unvirtualized-list", "3.5", rel, 1, "ScrollView with .map(...)", "long lists: FlashList")


def scan_markup(rel, text, lines):
    for m in IMG_TAG.finditer(text):
        tag = m.group(0)
        if "loading=" not in tag and "priority" not in tag and "fetchpriority" not in tag:
            line = text.count("\n", 0, m.start()) + 1
            add("img-not-lazy", "2.5", rel, line, tag, "below the fold: loading=\"lazy\"; the LCP image: fetchpriority=\"high\"")
        if re.search(r"\.(png|jpe?g|gif)[\"'?]", tag, re.I):
            line = text.count("\n", 0, m.start()) + 1
            add("img-legacy-format", "2.4", rel, line, tag, "serve AVIF/WebP via <picture> or next/image / expo-image")
    for m in SCRIPT_TAG.finditer(text):
        tag = m.group(0)
        if not re.search(r"\b(async|defer)\b|type=[\"']module", tag):
            line = text.count("\n", 0, m.start()) + 1
            add("blocking-third-party", "2.7", rel, line, tag, "defer, async, or load after the page")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    root = os.path.abspath(sys.argv[1])
    as_json = "--json" in sys.argv
    uses_express = uses_compression = False
    for path in walk(root):
        rel = os.path.relpath(path, root)
        ext = os.path.splitext(path)[1].lower()
        if ext in IMG_EXT:
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size > 100_000:
                add("big-legacy-image", "2.4", rel, 0, f"{size // 1024} KB",
                    "convert to AVIF/WebP (sharp), keep the original only if needed")
            continue
        if ext == ".json" and os.path.basename(path) == "package.json":
            try:
                pkg = json.load(open(path, encoding="utf-8"))
            except (OSError, ValueError):
                continue
            deps = pkg.get("dependencies", {}) or {}
            for name, why in HEAVY.items():
                if name in deps:
                    add("heavy-dependency", "2.9", rel, 0, f"{name} {deps[name]}", why)
            if "compression" in deps:
                uses_compression = True
            continue
        if ext not in CODE_EXT | MARKUP_EXT | STYLE_EXT:
            continue
        try:
            text = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if len(text) > 800_000 or ".min." in path:
            continue
        lines = text.split("\n")
        if re.search(r"\bexpress\(\)", text):
            uses_express = True
        if "compression(" in text:
            uses_compression = True
        if ext in STYLE_EXT:
            for i, ln in enumerate(lines, 1):
                if FONT_HOST.search(ln):
                    add("font-third-party", "2.6", rel, i, ln, "self-host the fonts (and see vidhi: fonts)")
            continue
        if ext in CODE_EXT:
            scan_code(path, rel, text, lines, ext)
        if ext in MARKUP_EXT:
            scan_markup(rel, text, lines)
            if ext in {".html", ".htm", ".ejs", ".hbs", ".njk", ".liquid"}:
                for i, ln in enumerate(lines, 1):
                    if FONT_HOST.search(ln):
                        add("font-third-party", "2.6", rel, i, ln, "self-host the fonts (and see vidhi: fonts)")
    if uses_express and not uses_compression:
        add("no-compression", "2.2", ".", 0, "express() without compression", "compress at the CDN/proxy, or app.use(compression())")

    seen, unique = set(), []
    for f in findings:
        key = (f["rule"], f["file"], f["line"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    unique.sort(key=lambda f: (f["section"], f["file"], f["line"]))
    if as_json:
        print(json.dumps(unique, indent=2))
        return
    if not unique:
        print("vega scan: no leads found. Still measure (step 0): the scanner can't see runtime.")
        return
    by_rule = {}
    for f in unique:
        by_rule.setdefault((f["section"], f["rule"]), []).append(f)
    for (section, rule), items in sorted(by_rule.items()):
        print(f"\n§{section}  {rule}  ({len(items)})  {items[0]['hint']}")
        for f in items[:12]:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"   {loc}  {f['excerpt']}")
        if len(items) > 12:
            print(f"   … {len(items) - 12} more (--json for all)")
    print(f"\nvega scan: {len(unique)} leads in {len(by_rule)} kinds. Confirm each against measurements before changing code.")


if __name__ == "__main__":
    main()
