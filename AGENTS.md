# AI Agent Guidelines for Open Game Stack Website (`OpenGameStack-Launcher.github.io`)

Welcome to the **Open Game Stack Website** repository (`OpenGameStack-Launcher/OpenGameStack-Launcher.github.io`), which powers [opengamestack.org](https://opengamestack.org). This file is the primary entry point for AI coding agents working in this workspace.

## 1. Project Mission & Core Architecture

**Vision:** "Sovereignty Over Subscription." This repository hosts the official public web presence for the Open Game Stack initiative, serving as the public front door for the OGS Launcher (`../ogs-launcher`) and the Frozen Tool Stack (`../ogs-frozen-stacks`), resolved relative to the active repository root (`<repo_root>`).

All code changes must strictly preserve these four architectural pillars:
1. **Zero Dependencies & No Build Step:** The website is built exclusively with semantic **HTML5**, modern **CSS3** (`assets/css/site.css`), and progressive-enhancement **vanilla JavaScript**. Never introduce frontend frameworks (React, Vue, Tailwind, etc.), bundlers, or external runtime libraries.
2. **Privacy-First & Self-Hosted Assets:** Respect user privacy by design. Never add third-party analytics, telemetry scripts, tracking pixels, or external font/CSS CDNs (such as Google Fonts or jsDelivr). All fonts (`assets/fonts/*.woff2`, `assets/fonts/fonts-local.css`) and icons/images (`assets/images/`) must be self-hosted inside the repository.
3. **Offline-Resilient Progressive Enhancement:** Every page must render complete, readable content even when JavaScript is disabled or remote network requests fail. Specifically, `tools/index.html` must maintain a complete static HTML tool catalog inside `[data-catalog]` as a fallback alongside its dynamic fetch of `ogs-frozen-stacks/repository.json`.
4. **Defensive DOM & Link Security:** Treat fetched JSON data (`repository.json`) as untrusted input. Always construct DOM nodes with `document.createElement()` and assign text via `.textContent` (never `.innerHTML`). All external links (`target="_blank"`) must include `rel="noopener noreferrer"`.

---

## 2. Cross-Repository Synchronization Rules

This website sits alongside two sibling repositories in the workspace and must stay synchronized with them (resolved relative to `<repo_root>` as `../ogs-launcher` and `../ogs-frozen-stacks`, or `../../../ogs-launcher` and `../../../ogs-frozen-stacks` when running inside `.worktrees/issue-<number>`):
- **OGS Launcher (`../ogs-launcher`):**
  - Landing page (`index.html`) and dedicated launcher page (`launcher/index.html`) download links and release notes must reference the current published release tag and asset names from `OpenGameStack-Launcher/ogs-launcher` (for example, `v0.3.0` and the current Godot engine target `Godot 4.7.2`).
  - References to OGS project manifest files in documentation or landing copy must use the canonical filenames (`ogs_stack.json` and `ogs_config.json`).
- **OGS Frozen Stacks (`../ogs-frozen-stacks`):**
  - The tool catalog page (`tools/index.html`) dynamically fetches `https://raw.githubusercontent.com/OpenGameStack-Launcher/ogs-frozen-stacks/main/repository.json`.
  - Whenever tools, categories (such as `Engine`, `2D`, `3D`, `Audio`, `Level Design`, `Code`), or versions are added or updated in sibling `../ogs-frozen-stacks/repository.json`, `content/tools.json`, `tools/index.html`, and generated Tier-1 profile pages (`tools/<id>/index.html` via `scripts/build_content.py`) must be synchronized across:
    1. The canonical metadata catalog in `content/tools.json` and generated profile pages (`tools/<id>/index.html`).
    2. The static HTML fallback cards inside `<section class="catalog" ... data-catalog>` in `tools/index.html`.
    3. The inline JS `categoryOrder`, `categoryDescriptions`, and `toolDetails` maps in `tools/index.html`.
    4. Tool icon assets in `assets/images/` (all catalog tools require verified official SVG or PNG images; avoid `.tool-mark` monogram fallbacks).

---

## 3. Environment & Shell Rules

- **Dual-OS Host Detection:** Detect and follow the active host operating system and shell reported by your runtime environment:
  - **Ubuntu 26.04 LTS (Bash):** Use `python3` and standard POSIX/Bash syntax (`&&` or `;`, `export VAR=...`, `rm -f`, `rm -rf`, `pkill`). Ensure shell, Python, and workflow files retain strict LF (`\n`) line endings.
  - **Windows 11 (PowerShell 5.1+):** Use `python` and proper PowerShell syntax (`;` instead of `&&`, `Remove-Item`, `Stop-Process`). Never use POSIX utilities (`grep`, `ls`, `cat`, `sed`, `awk`) in PowerShell, and never pass PowerShell parameters (such as `-ErrorAction SilentlyContinue`) to external CLI commands like `git` or `gh`.
- **Workspace & Sibling Path Resolution:** Resolve sibling repositories (`../ogs-launcher` and `../ogs-frozen-stacks`) relative to the active repository root (`<repo_root>`), never assuming hardcoded absolute workspace paths. When working inside `.worktrees/issue-<number>`, `scripts/build_content.py` and `tests/validate_site.py` automatically resolve sibling repositories relative to `<repo_root>` (`../../../ogs-frozen-stacks/repository.json`).
- **Repository Scanning Exclusions:** Always exclude `.venv/`, `.git/`, and `.worktrees/` directories when recursively scanning or listing repository files so virtual environments, Git metadata, and isolated worktrees are never inspected or modified inadvertently.
- **Native File & Search Tools (Both OSes):** Never generate `.html`, `.css`, `.js`, `.json`, `.py`, or `.md` files using shell redirection (`>`, `Out-File`, or `Set-Content` without UTF-8 encoding), as UTF-16 LE, unexpected BOMs, or CRLF mismatches can corrupt web assets. Always use your native agent file/search tools (`read_file`, `write_file`, `edit_file`).
- **Writing Style (No Em-Dashes or En-Dashes):** Never use em-dashes (`U+2014`) or en-dashes (`U+2013`, when used as parenthetical dashes) in website copy, documentation, comments, commit messages, issue bodies, or PR descriptions. Use commas, colons, parentheses, or separate sentences instead.
- **GitHub CLI (`gh`) Token Scope Guardrail:** Never run bare `gh issue view <id>` or `gh pr view <id>` commands, as they can fail with `read:project` token scope errors. Always pass explicit `--json` fields:
  - `gh issue view <id> --json number,title,body,state,labels,assignees`
  - `gh pr view <id> --json number,title,body,state,baseRefName,headRefName,commits,files`

---

## 4. Tech Stack, Validation & Visual QA Conventions

- **HTML5 & Accessibility (`index.html`, `launcher/index.html`, `mission/index.html`, `tools/index.html`, `tools/<id>/index.html`, `examples/index.html`):**
  - Every page must include `<!DOCTYPE html>`, `<html lang="en">`, `<meta charset="UTF-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1.0">`, a descriptive `<meta name="description">`, and a `<title>`.
  - Maintain consistent `<header class="site-header">`, `<main class="container" id="main">`, and `<footer class="site-footer">` landmarks across all pages.
  - Every `<img>` must have a non-empty `alt` attribute.
  - Preserve keyboard focus visibility (`:focus-visible`) and reduced-motion support (`@media (prefers-reduced-motion: reduce)`).
- **Shared Stylesheet (`assets/css/site.css`):**
  - Keep shared layout, studio dark surface tokens (`:root` CSS custom properties), semantic category accents, glassmorphism cards, and responsive breakpoints (`850px`, `768px`) in `assets/css/site.css`. Avoid inline `style=""` attributes in HTML files.
- **Automated Site Validation Suite (`tests/validate_site.py`):**
  - All structural, link, asset, accessibility, metadata parity, and privacy/security checks live in `tests/validate_site.py` (zero-dependency Python 3 script, paired with `scripts/build_content.py`).
  - Run the automated test suite from the repository or worktree root:
    ```bash
    # Ubuntu 26.04 LTS (Bash)
    python3 tests/validate_site.py
    python3 scripts/build_content.py --check
    ```
    ```powershell
    # Windows 11 (PowerShell)
    python tests/validate_site.py
    python scripts/build_content.py --check
    ```
  - All checks must pass (`tests failed: 0`, exit code `0`) before opening or merging any Pull Request.
- **Local Preview & Visual QA:**
  - To inspect layout, responsive behavior, or dynamic catalog rendering locally, serve the repository or worktree over HTTP:
    ```bash
    # Ubuntu 26.04 LTS (Bash)
    python3 -m http.server 8000 --bind 127.0.0.1
    ```
    ```powershell
    # Windows 11 (PowerShell)
    python -m http.server 8000 --bind 127.0.0.1
    ```
  - Always stop any background local HTTP server process once visual inspection is complete (`pkill -f "http.server" || true` or `manage_task` `kill` on Linux Bash; `Stop-Process` or `manage_task` `kill` on Windows PowerShell) so ports and worktree directories are released cleanly.

---

## 5. Workflows, Skills & Canonical Documentation

This repository uses the same structured multi-agent workflow as `ogs-launcher` for issue creation, resolution, and PR review:

### Agent Skills (`.agents/skills/`)
- **Issue Orchestration (`.agents/skills/issue-orchestration/SKILL.md`):** Defines how the primary orchestrator spawns and manages single-task `issue_creator`, `issue_resolver`, and `pr_reviewer` subagents sequentially with 10-minute liveness timers and strict user authorization gates.
- **Code Review (`.agents/skills/code-review/SKILL.md`):** Structured checklist for reviewing HTML5, CSS3, vanilla JS, asset, and documentation diffs against Open Game Stack web standards.

### Agent Rules (`.agents/rules/`)
- **Git Worktree Workflow (`.agents/rules/git_workflow.md`):** Enforces isolated worktrees under `.worktrees/` and complete branch/worktree cleanup.
- **Issue Resolution Workflow (`.agents/rules/issue_resolution_workflow.md`):** Step-by-step instructions for triaging, implementing, testing, and submitting PRs.
- **PR Review Workflow (`.agents/rules/pr_review_workflow.md`):** Step-by-step instructions for reviewing PRs, running `tests/validate_site.py`, synchronizing docs, dispatching `ci.yml`, and merging.
- **Security & Privacy Rules (`.agents/rules/security_privacy.md`):** Zero-tracker, self-hosted asset, and safe DOM rendering guardrails.

### Canonical Workflow Guides (`docs/`)
- **Creating Issues:** [docs/CREATING_ISSUES.md](docs/CREATING_ISSUES.md)
- **Resolving Issues:** [docs/RESOLVING_ISSUES.md](docs/RESOLVING_ISSUES.md)
- **Reviewing & Merging PRs:** [docs/REVIEWING_AND_MERGING_PRS.md](docs/REVIEWING_AND_MERGING_PRS.md)
- **Automated Testing Guide:** [docs/TESTING.md](docs/TESTING.md)
- **Manual Testing Guide:** [docs/MANUAL_TESTING.md](docs/MANUAL_TESTING.md)
