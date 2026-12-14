# Issue Resolution Workflow & Standards

This document establishes the official standards, Git worktree workflow, and coding guidelines for anyone resolving issues in the **Open Game Stack Website** repository (`OpenGameStack-Launcher.github.io`), whether human contributor or autonomous agent.

---

## 0. Operational Rules
* **Dual-OS Shell Syntax:** Detect and follow the active host OS and shell (`bash` on Ubuntu 26.04 LTS vs. `powershell` on Windows 11). On Windows PowerShell 5.1, NEVER use `&&` to chain commands together (use `;` or separate tool calls), never use POSIX commands (`grep`, `ls`, `cat`, `sed`, `awk`), and never pass PowerShell parameters (such as `-ErrorAction SilentlyContinue`) to external CLI tools like `git` or `gh`. On Linux Bash, use `python3` and keep strict LF (`\n`) line endings on scripts and repository text files.
* **File Generation Encoding:** Generating text files via shell redirection (e.g., `>` or PowerShell `Set-Content` without explicit UTF-8 encoding) often creates UTF-16 LE encoding errors or unexpected BOMs. ALWAYS use your native agent file-writing and editing tools (`write_file` / `edit_file`) to generate or edit HTML, CSS, JSON, Python, or Markdown files.
* **Workspace Paths & Scanning Exclusions:** Resolve sibling repositories (`../ogs-launcher` and `../ogs-frozen-stacks`) relative to the repository root (`<repo_root>`), or `../../../ogs-launcher` and `../../../ogs-frozen-stacks` when running inside `.worktrees/issue-<number>`. Always exclude `.venv/`, `.git/`, and `.worktrees/` directories when recursively scanning repository files.
* **Writing Style (No Em-Dashes or En-Dashes):** Never use em-dashes (`U+2014`) or en-dashes (`U+2013`, when used as parenthetical dashes) in website copy, comments, commit messages, or documentation. Use commas, colons, parentheses, or separate sentences instead.
* **Documentation Redundancy:** Before requesting the PR Reviewer to document a feature or testing steps, always verify whether the documentation already exists in `docs/TESTING.md`, `docs/MANUAL_TESTING.md`, or `README.md`.

---

## 1. Role Overview & Core Boundaries

The **Issue Resolver** is responsible for taking an open issue from conception to an unmerged, thoroughly validated, and well-documented Pull Request.

### Primary Responsibilities
1. **Triage & Select:** Identify the next unblocked issue based on dependencies, priority, and issue number.
2. **Worktree Isolation:** Create and work within an isolated Git worktree under `.worktrees/`.
3. **Implement:** Write clean, semantic HTML5, modular CSS3 in `assets/css/site.css`, canonical content/builder updates in `content/tools.json` / `scripts/build_content.py`, and defensive vanilla JavaScript meeting all acceptance criteria.
4. **Validate:** Run the automated site validation suite (`tests/validate_site.py`) and metadata check (`scripts/build_content.py --check`), add new checks in `tests/validate_site.py` when appropriate, and verify visual/responsive layout cleanly.
5. **Detailed Pull Request:** Push the branch and submit a detailed PR against `main`.

### Explicit Boundaries (What the Issue Resolver Does NOT Do)
* **DO NOT merge into `main`:** The Issue Resolver must never merge the PR or push directly to `main`.
* **DO NOT update project documentation:** Updating `docs/TESTING.md`, `docs/MANUAL_TESTING.md`, or `README.md` is handled by the **PR Reviewer & Documentation Agent** (unless the issue itself is specifically a documentation-only issue). The resolver provides the necessary handoff details in the PR body so the reviewing agent can update documentation accurately on the branch prior to merge.

---

## 2. Issue Discovery & Triage Protocol

When tasked with resolving an issue, follow this triage procedure inside `<repo_root>`:

### 1. Inspect Open Issues
List open issues via the GitHub CLI:
```bash
# Ubuntu 26.04 LTS (Bash)
gh issue list --state open --limit 50 --json number,title,labels,body
```
```powershell
# Windows 11 (PowerShell)
gh issue list --state open --limit 50 --json number,title,labels,body
```

> [!WARNING]
> **NEVER run a bare `gh issue view <id>` command.** Repository token configurations can trigger a `read:project` scope error for bare view commands. You must ALWAYS pass the `--json` flag:

```bash
# Ubuntu 26.04 LTS (Bash)
gh issue view <issue_number> --json number,title,body,state,labels,assignees
```
```powershell
# Windows 11 (PowerShell)
gh issue view <issue_number> --json number,title,body,state,labels,assignees
```

### 2. Dependency Checking (`Depends on #X`)
* Read the issue description carefully.
* If the issue header or body contains **`Depends on #<number>`**, check the status of the dependency:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  gh issue view <dependency_number> --json state
  ```
  ```powershell
  # Windows 11 (PowerShell)
  gh issue view <dependency_number> --json state
  ```
* If the dependency issue is still `OPEN`, **do not begin work on this issue**. Move to the next unblocked issue or report the blocker.
* Only begin work if all dependencies are `CLOSED` and their pull requests are merged into `main`.

### 3. Issue Selection Strategy
Unless instructed to work on a specific issue:
1. Prioritize unblocked issues by severity (`severity: critical`, `severity: high`) and foundational scope (`type: catalog-sync`, `type: security-privacy`, shared `assets/css/site.css`, `tests/validate_site.py`) before localized copy tweaks.
2. Within the same priority tier, select the lowest-numbered open issue.

---

## 3. Git Worktree & Branching Workflow

All work must occur inside an isolated worktree under `.worktrees/` to keep the primary working tree clean.

### 1. Fetch Latest Remote Changes
```bash
# Ubuntu 26.04 LTS (Bash)
git fetch origin
```
```powershell
# Windows 11 (PowerShell)
git fetch origin
```

### 2. Create the Worktree
Create a new branch based on `origin/main` inside `.worktrees/issue-<number>`:
```bash
# Ubuntu 26.04 LTS (Bash)
git worktree add .worktrees/issue-<number> -b fix/issue-<number>-<short-description> origin/main
```
```powershell
# Windows 11 (PowerShell)
git worktree add .worktrees/issue-<number> -b fix/issue-<number>-<short-description> origin/main
```
*(Use `feature/issue-<number>-<short-description>` for new features or enhancements, or `docs/issue-<number>-<short-description>` for documentation issues).*

Run all validation commands, local HTTP previews, and commits inside `.worktrees/issue-<number>`.

### 3. Commit Guidelines & Clean Working Tree Check
* Use clear commit messages referencing the issue or [Conventional Commits](https://www.conventionalcommits.org/):
  * `fix: <description> (Fixes #<number>)`
  * `feat: <description> (Resolves #<number>)`
  * `test: <description>`
  * `docs: <description>`
* **CRITICAL:** After committing and BEFORE pushing or opening a PR, run `git status` inside the worktree. Ensure there are **no modified files** and **no untracked files** (such as temporary `pr_body.md` files or temporary screenshots). Delete temporary scratch files cleanly:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  rm -f pr_body.md screenshot* agent_screenshot*
  ```
  ```powershell
  # Windows 11 (PowerShell)
  Remove-Item -Path pr_body.md, screenshot*, agent_screenshot* -Force -ErrorAction SilentlyContinue
  ```

---

## 4. Coding & Architecture Standards

### 1. OGS Website Core Architectural Rules
* **Zero External Dependencies:** Pure HTML5, CSS3, and vanilla JavaScript. No frontend frameworks, build tools, or external runtime libraries.
* **Privacy-First & Self-Hosted Assets:** No external font CDNs (`fonts.googleapis.com`), CSS CDNs, analytics, or telemetry scripts. All fonts (`assets/fonts/*.woff2`) and images (`assets/images/*.png`, `assets/images/*.svg`) must live inside the repository.
* **Offline Fallback Resilience:** `tools/index.html` must always contain a complete static HTML tool catalog inside `<section class="catalog" ... data-catalog>` so users viewing the site offline or without JavaScript see the full catalog, synchronized with `content/tools.json`, `scripts/build_content.py`, and `tools/*/index.html`.
* **Safe DOM Construction:** Never use `.innerHTML`, `outerHTML`, or `insertAdjacentHTML` when rendering data from `repository.json`. Always use `document.createElement()` and `.textContent`.
* **External Link Hardening:** Every external link (`http://` or `https://`) with `target="_blank"` must include `rel="noopener noreferrer"`.

### 2. HTML5, CSS3 & Accessibility Standards
1. **Document Metadata & Landmarks:** Every HTML page must have `<!DOCTYPE html>`, `<html lang="en">`, `<meta charset="UTF-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1.0">`, non-empty `<meta name="description">`, `<title>`, `<header class="site-header">`, `<main class="container" id="main">`, and `<footer class="site-footer">`.
2. **Image Accessibility:** Every `<img>` element must have a descriptive, non-empty `alt` attribute.
3. **Shared Stylesheet (`assets/css/site.css`):** Use `:root` CSS custom properties (`--primary`, `--bg-dark`, `--bg-surface`, `--card-bg`, `--text-main`, `--text-muted`) and keep responsive rules aligned with the `850px` and `768px` media queries and `prefers-reduced-motion: reduce`.

---

## 5. Automated Validation Standards (`tests/validate_site.py`)

Every change must be verified with the zero-dependency Python validation suite in `tests/validate_site.py`.

### Running Automated Validation
From inside your worktree directory (`.worktrees/issue-<number>`):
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

### Local HTTP Preview & Server Cleanup
If you serve the worktree locally to visually verify layout or catalog behavior:
```bash
# Ubuntu 26.04 LTS (Bash)
python3 -m http.server 8000 --bind 127.0.0.1
```
```powershell
# Windows 11 (PowerShell)
python -m http.server 8000 --bind 127.0.0.1
```
Always stop any background local HTTP server process once visual inspection is complete so ports and worktree directories are not locked:
```bash
# Ubuntu 26.04 LTS (Bash)
pkill -f "http.server" || true
```
```powershell
# Windows 11 (PowerShell)
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'http\.server' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
```

### Verification Gate
* **Zero Failures:** All existing and newly added checks must pass (`tests failed: 0`, exit code `0`).
* When adding new pages, assets, or catalog requirements, add corresponding assertions in `tests/validate_site.py`.

---

## 6. Submitting the Pull Request

Once the fix is implemented, validated, and committed with a clean working tree:

### 1. Push Feature Branch
```bash
# Ubuntu 26.04 LTS (Bash)
git push -u origin HEAD
```
```powershell
# Windows 11 (PowerShell)
git push -u origin HEAD
```

### 2. Create the Pull Request
Submit the PR targeting `main` using the GitHub CLI. Write the PR description to `pr_body.md` using `write_file`, pass `--body-file`, and immediately remove `pr_body.md`:

```bash
# Ubuntu 26.04 LTS (Bash)
gh pr create --title "<type>: <concise description> (Resolves #<number>)" --body-file pr_body.md --base main
rm -f pr_body.md
```
```powershell
# Windows 11 (PowerShell)
gh pr create --title "<type>: <concise description> (Resolves #<number>)" --body-file pr_body.md --base main
Remove-Item -Path pr_body.md -Force -ErrorAction SilentlyContinue
```

### Required PR Body Structure
Every PR submitted by an Issue Resolver must follow `.github/pull_request_template.md` and include:
1. **Closes / Resolves Link:** `Resolves #<number>`
2. **Summary & Context:** Summary of the issue being addressed and design rationale.
3. **Key Changes & Technical Scope:** Detailed breakdown of modified, added, or deleted files.
4. **Automated Validation & Verification:** Confirmation of `tests/validate_site.py` execution (`tests passed: X, tests failed: 0`).
5. **Handoff for PR Reviewer & Documentation Agent:**
   * Specific updates needed for `docs/TESTING.md` or `docs/MANUAL_TESTING.md`.
   * Any `README.md` updates if repository structure, pages, or workflows changed.

### 3. Stop and Stand Down
After opening the PR:
* **Do not merge the pull request.**
* **Do not delete the worktree yet** (the PR Reviewer agent will reuse `.worktrees/issue-<number>` to run validation checks and commit documentation updates, and will remove the worktree upon merge).
* Report the PR URL and summary back to the orchestrator or user.
