---
name: code-review
description: >-
  Use when reviewing pull requests or diffs that touch HTML (.html), CSS (.css), JavaScript, assets, or validation scripts in the Open Game Stack Website repository (OpenGameStack-Launcher.github.io). Performs a structured code review against OGS web standards, zero-dependency/privacy rules, cross-repo synchronization, accessibility, and automated validation requirements.
---

# Web Code Review (Open Game Stack Website)

Structured review procedure for changes to HTML, CSS, inline JavaScript, assets, and tests in `OpenGameStack-Launcher.github.io`. Apply this on pull requests, diffs, or any request to review website changes.

## Review Checklist

Walk the diff against each section below. Focus comments on lines that are part of the diff (changed or added), unless a change clearly breaks surrounding code.

### 1. Zero Dependencies, Privacy & Sovereign Web Architecture
- Reject any external runtime framework, library, or CDN link (`fonts.googleapis.com`, `fonts.gstatic.com`, `unpkg.com`, `jsdelivr.net`, `cdnjs.cloudflare.com`).
- Reject any analytics, telemetry, or tracking script (`google-analytics`, `googletagmanager`, tracking pixels, third-party beacons).
- Confirm all fonts (`assets/fonts/*.woff2`) and images (`assets/images/*.png`, `assets/images/*.svg`) are self-hosted within the repository.
- Confirm `CNAME` (`opengamestack.org`) is intact at the repository root.

### 2. Semantic HTML5, Accessibility & Navigation Consistency
- Every `.html` page must include `<!DOCTYPE html>`, `<html lang="en">`, `<meta charset="UTF-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1.0">`, a non-empty `<meta name="description">`, and a `<title>`.
- Confirm `<header class="site-header">`, `<main class="container" id="main">`, and `<footer class="site-footer">` landmarks are consistent across `index.html`, `launcher/index.html`, `mission/index.html`, `tools/index.html`, `tools/*/index.html`, and `examples/index.html`.
- Every `<img>` tag must include a descriptive, non-empty `alt` attribute.
- Keyboard focus states (`:focus-visible`) and `@media (prefers-reduced-motion: reduce)` rules in `assets/css/site.css` must be preserved.

### 3. Defensive Security & Safe DOM Construction
- Every external link (`http://` or `https://`) with `target="_blank"` must include `rel="noopener noreferrer"`.
- In any inline JavaScript (such as `tools/index.html`), confirm untrusted data (`repository.json`) is validated before rendering and rendered exclusively via `document.createElement()` and `.textContent`. Flag any use of `.innerHTML`, `outerHTML`, or `insertAdjacentHTML`.

### 4. Offline Fallback & Cross-Repo Synchronization
- **Offline Progressive Enhancement:** Confirm `tools/index.html` retains a complete static HTML tool catalog inside `<section class="catalog" ... data-catalog>` so the page works without JavaScript or network connectivity.
- **OGS Frozen Stacks Sync:** When updating tool catalog entries in `tools/index.html`, `content/tools.json`, or generated Tier-1 profile pages (`tools/*/index.html` via `scripts/build_content.py`), verify that static HTML cards, `categoryOrder`, `categoryDescriptions`, `toolDetails`, and profile release tables/manifests match sibling `../ogs-frozen-stacks/repository.json` (resolved relative to `<repo_root>`, or `../../../ogs-frozen-stacks/repository.json` from inside `.worktrees/issue-<number>`).
- **OGS Launcher Sync:** When updating release links or engine target notes in `index.html` and `launcher/index.html`, verify they match the published release in sibling `../ogs-launcher` (`OpenGameStack-Launcher/ogs-launcher`) and use canonical manifest filenames (`ogs_stack.json` and `ogs_config.json`).

### 5. Styling & Writing Standards
- Shared styling belongs in `assets/css/site.css` using `:root` CSS custom properties (`--primary`, `--bg-dark`, `--bg-surface`, `--card-bg`, etc.) and existing responsive breakpoints (`850px`, `768px`). Flag unnecessary inline `style=""` attributes.
- Confirm no em-dashes (`U+2014`) or en-dashes (`U+2013`, when used as parenthetical dashes) appear in page copy, comments, or documentation.

### 6. Automated Validation (`tests/validate_site.py`)
- Confirm `python3 tests/validate_site.py` (Ubuntu 26.04 LTS Bash) or `python tests/validate_site.py` (Windows 11 PowerShell) passes with 0 failures (`tests failed: 0`, exit code `0`). When `content/tools.json`, `scripts/build_content.py`, or `tools/*/index.html` change, also confirm `python3 scripts/build_content.py --check` / `python scripts/build_content.py --check` passes cleanly.
- Confirm new pages or structural invariants have corresponding checks in `tests/validate_site.py`, and that `docs/TESTING.md` / `docs/MANUAL_TESTING.md` are updated when needed.

## Output Format

Report findings grouped by severity:

- **Blocking:** Broken links or missing assets, external CDN/tracker additions, `.innerHTML` usage, missing `rel="noopener noreferrer"`, missing image `alt` text, broken offline fallback in `tools/index.html`, or failing `tests/validate_site.py`.
- **Should Fix:** Out-of-sync catalog/release metadata, inline styles instead of `site.css` classes, missing documentation updates.
- **Nit:** Copy polish, class naming, or minor readability suggestions.

For each finding, reference the file and line, explain the issue, and suggest the concrete fix. If the diff is clean, state that explicitly.
