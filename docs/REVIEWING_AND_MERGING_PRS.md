# Pull Request Review, Documentation & Merge Standards

This document establishes the official standards and workflow for reviewing, documenting, and merging Pull Requests in the **Open Game Stack Website** repository (`OpenGameStack-Launcher.github.io`), whether handled by a human developer or an autonomous agent.

---

## 1. Role Overview & Responsibilities

The **PR Reviewer & Documentation Agent** acts as the quality gatekeeper and documentation steward for the repository.

### Primary Responsibilities
1. **Review Diff & Context:** Inspect the Pull Request description, code diff, and automated validation results provided by the Issue Resolver.
2. **Verify Acceptance Criteria:** Confirm that all criteria in the linked issue are satisfied.
3. **Verify Architecture, Privacy & Web Standards:** Audit the diff against semantic HTML5, shared CSS tokens in `assets/css/site.css`, zero external dependencies/CDNs/trackers, `rel="noopener noreferrer"`, image `alt` text, safe DOM methods (`textContent`), and offline fallback resilience (see `.agents/skills/code-review/SKILL.md`).
4. **Independent Validation Execution:** Run `tests/validate_site.py` (`python3` on Linux Bash, `python` on Windows PowerShell) inside the worktree and confirm zero failures (`tests failed: 0`).
5. **Synchronize Documentation:** Update `docs/TESTING.md`, `docs/MANUAL_TESTING.md`, and `README.md` as appropriate on the feature branch prior to merge.
6. **Pre-Merge CI Verification Gate:** Manually dispatch the CI workflow (`ci.yml`) on `<headRefName>`, monitor execution to completion, and gate merge approval on exit code 0.
7. **Merge to Main & Clean Up:** Perform a standard Git merge commit (`--merge --delete-branch`), terminate any background local HTTP preview servers, remove all local worktrees for the issue/PR, prune worktrees, and synchronize local `main`.

---

## 2. Review Checklist

Before approving or merging any Pull Request, verify the following:

### 1. Pre-Review & Dependency Check
* [ ] **Dependencies Resolved:** If the linked issue or PR mentions `Depends on #<number>`, confirm that all dependency issues are `CLOSED` and their PRs are already merged into `main`.
* [ ] **Reviewer Handoff Notes:** Check the PR description's **"Handoff for PR Reviewer & Documentation Agent"** section for specific documentation and testing notes provided by the resolver.

### 2. Code Quality, Architecture & Privacy
* [ ] **Zero External Dependencies & Trackers:** No external font CDNs (`fonts.googleapis.com`), JS/CSS CDNs, or analytics/telemetry scripts. All assets are self-hosted.
* [ ] **Semantic HTML5 & Landmarks:** All pages preserve `<!DOCTYPE html>`, `<html lang="en">`, `<meta charset="UTF-8">`, `<meta name="viewport">`, `<meta name="description">`, `<title>`, `<header class="site-header">`, `<main id="main">`, and `<footer class="site-footer">`.
* [ ] **Accessibility & Link Security:** Every `<img>` has a non-empty `alt` attribute; every external `target="_blank"` link includes `rel="noopener noreferrer"`.
* [ ] **Safe DOM & Offline Fallback:** Inline JS uses `document.createElement()` and `.textContent` (never `.innerHTML`), and `tools/index.html` preserves a complete static HTML tool catalog fallback.
* [ ] **Cross-Repo Accuracy:** Release links/notes in `index.html` and `launcher/index.html`, canonical tool metadata in `content/tools.json`, generated tool profiles (`tools/*/index.html` via `scripts/build_content.py`), and catalog items in `tools/index.html` match sibling `../ogs-launcher` and `../ogs-frozen-stacks/repository.json`.

### 3. Validation Verification
* [ ] **Automated Validation Report:** PR body includes evidence that `tests/validate_site.py` passes (`tests passed: X`, `tests failed: 0`).
* [ ] **Independent Validation Execution:** Reviewer independently runs `python3 tests/validate_site.py` (Linux Bash) or `python tests/validate_site.py` (Windows PowerShell) on the branch (plus `scripts/build_content.py --check` when tool metadata or profiles change) and confirms 0 failures.
* [ ] **Pre-Merge Manual CI Verification:** Dispatch CI workflow on the feature branch (`gh workflow run ci.yml --ref <headRefName>`), monitor with `gh run watch <run_id> --exit-status`, and confirm exit status 0 before merging.

---

## 3. PR Inspection & Local Validation Protocol

All review operations, including inspecting code, running validation scripts, and committing documentation updates, must take place within an isolated Git worktree under `.worktrees/`.

### 1. View PR Overview & Diff
Inspect the PR description and diff via the GitHub CLI inside `<repo_root>`:

> [!WARNING]
> **NEVER run a bare `gh pr view <pr_number>` command.** Repository token configurations can trigger a `read:project` scope error for the bare command. You must ALWAYS use the `--json` flag:

```bash
# Ubuntu 26.04 LTS (Bash)
gh pr view <pr_number> --json number,title,body,state,baseRefName,headRefName,commits,files
gh pr diff <pr_number>
```
```powershell
# Windows 11 (PowerShell)
gh pr view <pr_number> --json number,title,body,state,baseRefName,headRefName,commits,files
gh pr diff <pr_number>
```

### 2. Access or Create the Review Worktree
Determine whether a local worktree for this feature branch already exists (created by the Issue Resolver):
* **If the resolver's worktree already exists locally** (e.g., at `.worktrees/issue-<issue_number>` or `.worktrees/<headRefName>`):
  Perform your review, validation, and documentation commits directly inside that existing worktree directory so you do not create duplicate worktrees or orphan the resolver's worktree.
* **If no worktree exists locally for the branch**:
  Fetch the branch and create a dedicated review worktree:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  git fetch origin
  git worktree add .worktrees/review-pr-<pr_number> <headRefName>
  ```
  ```powershell
  # Windows 11 (PowerShell)
  git fetch origin
  git worktree add .worktrees/review-pr-<pr_number> <headRefName>
  ```

### 3. Run Automated Validation Locally
Inside the worktree, run the site validation script (and content builder check if metadata or profile pages changed):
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

If you start a local HTTP preview server (`python3 -m http.server 8000 --bind 127.0.0.1` on Bash or `python -m http.server 8000 --bind 127.0.0.1` on PowerShell) for manual visual checks, stop it cleanly afterward and delete any temporary screenshots:
```bash
# Ubuntu 26.04 LTS (Bash)
pkill -f "http.server" || true
rm -f screenshot* agent_screenshot*
```
```powershell
# Windows 11 (PowerShell)
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'http\.server' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Remove-Item -Path screenshot*, agent_screenshot* -Force -ErrorAction SilentlyContinue
```

---

## 4. Documentation Coordination (Mandatory Prior to Merge)

The reviewing agent is the documentation steward and is responsible for synchronizing project documentation with website changes before merging.

### 1. Check Documentation Targets
* **`docs/TESTING.md`:** Update automated check descriptions when new validation rules are added to `tests/validate_site.py`.
* **`docs/MANUAL_TESTING.md`:** Add or update manual browser verification steps when pages, navigation, or catalog interactions change.
* **`README.md`:** Update if repository structure, pages, or local preview instructions changed.

### 2. Commit Documentation Updates (If Needed)
If documentation updates or minor review fixes are needed, commit them directly to the feature branch **prior to merging**:
```bash
# Ubuntu 26.04 LTS (Bash)
git add -A
git commit -m "docs: synchronize documentation for PR #<pr_number>"
git push origin HEAD:<headRefName>
```
```powershell
# Windows 11 (PowerShell)
git add -A
git commit -m "docs: synchronize documentation for PR #<pr_number>"
git push origin HEAD:<headRefName>
```
Always run `git status` to verify the worktree is completely clean before proceeding to merge.

---

## 5. Review Decisions & Safe Merge Protocol

### Scenario A: Blocking Changes Required
If the PR fails `tests/validate_site.py`, violates zero-dependency/privacy rules, or misses core acceptance criteria that require substantial rework by the resolver, **do not merge**. Submit a review requesting changes:
```bash
# Ubuntu 26.04 LTS (Bash)
gh pr review <pr_number> --request-changes --body "<Detailed description of what needs to be fixed>"
```
```powershell
# Windows 11 (PowerShell)
gh pr review <pr_number> --request-changes --body "<Detailed description of what needs to be fixed>"
```

### Scenario B: Approved & Ready to Merge
Once all acceptance criteria are met, automated validation passes with 0 failures, and documentation is synchronized on the feature branch, proceed to merge.

#### 1. Pre-Merge Manual CI Verification Gate
After all documentation updates and review commits are pushed to `<headRefName>`, dispatch the CI workflow against the feature branch (wait ~8 seconds after dispatching before querying `gh run list`, or extract the run ID from the URL printed by `gh workflow run`):

```bash
# Ubuntu 26.04 LTS (Bash)
gh workflow run ci.yml --ref <headRefName>
sleep 8
RUN_ID=$(gh run list --workflow=ci.yml --branch <headRefName> --event workflow_dispatch --limit 1 --json databaseId --jq ".[0].databaseId")
gh run watch "$RUN_ID" --exit-status
```
```powershell
# Windows 11 (PowerShell)
gh workflow run ci.yml --ref <headRefName>
Start-Sleep -Seconds 8
$runId = gh run list --workflow=ci.yml --branch <headRefName> --event workflow_dispatch --limit 1 --json databaseId --jq ".[0].databaseId"
gh run watch $runId --exit-status
```

> [!IMPORTANT]
> The PR may ONLY be merged if the dispatched CI workflow run exits with status code 0 (`tests failed: 0`). If CI fails, investigate failures, push fixes to `<headRefName>`, and re-dispatch. *(Note: On a bootstrap PR introducing `workflow_dispatch`, verify the `pull_request` workflow run instead.)*

#### 2. Stop Preview Servers & Remove Worktrees Before Merging
Terminate any lingering local HTTP preview servers, return to `<repo_root>`, and remove any worktrees associated with the issue or PR. Never pass PowerShell flags (such as `-ErrorAction SilentlyContinue`) to external `git` CLI commands:

```bash
# Ubuntu 26.04 LTS (Bash)
pkill -f "http.server" || true
cd "$(git rev-parse --show-toplevel)"
git worktree remove .worktrees/issue-<issue_number> --force || true
git worktree remove .worktrees/review-pr-<pr_number> --force || true
rm -rf .worktrees/issue-<issue_number> .worktrees/review-pr-<pr_number>
git worktree prune
```
```powershell
# Windows 11 (PowerShell)
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'http\.server' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Set-Location (git rev-parse --show-toplevel)
git worktree remove .worktrees/issue-<issue_number> --force 2>$null
git worktree remove .worktrees/review-pr-<pr_number> --force 2>$null
if (Test-Path ".worktrees/issue-<issue_number>") { Remove-Item -Path ".worktrees/issue-<issue_number>" -Recurse -Force -ErrorAction SilentlyContinue }
if (Test-Path ".worktrees/review-pr-<pr_number>") { Remove-Item -Path ".worktrees/review-pr-<pr_number>" -Recurse -Force -ErrorAction SilentlyContinue }
if (Test-Path ".git/worktrees/issue-<issue_number>") { Remove-Item -Path ".git/worktrees/issue-<issue_number>" -Recurse -Force -ErrorAction SilentlyContinue }
if (Test-Path ".git/worktrees/review-pr-<pr_number>") { Remove-Item -Path ".git/worktrees/review-pr-<pr_number>" -Recurse -Force -ErrorAction SilentlyContinue }
git worktree prune
```
*(Note: On Windows, removing `.git/worktrees/issue-<issue_number>` or `review-pr-<pr_number>` clears stale worktree metadata if read-only locks prevent `git worktree remove`.)*

#### 3. Merge the Pull Request
Merge using the GitHub CLI with a **standard merge commit** (preserving complete Git history) and delete the remote branch:
```bash
# Ubuntu 26.04 LTS (Bash)
gh pr merge <pr_number> --merge --delete-branch
```
```powershell
# Windows 11 (PowerShell)
gh pr merge <pr_number> --merge --delete-branch
```
> [!IMPORTANT]
> **DO NOT squash** (`--squash`) or rebase (`--rebase`). Standard merge commits (`--merge`) preserve the detailed history of atomic commits in the repository.

#### 4. Verify Issue Closure
Confirm that the linked issue (`Resolves #<issue_number>`) has transitioned to `CLOSED`:
```bash
# Ubuntu 26.04 LTS (Bash)
gh issue view <issue_number> --json state
```
```powershell
# Windows 11 (PowerShell)
gh issue view <issue_number> --json state
```
If GitHub did not automatically close the issue, close it explicitly:
```bash
# Ubuntu 26.04 LTS (Bash)
gh issue close <issue_number> --comment "Resolved and merged via PR #<pr_number>."
```
```powershell
# Windows 11 (PowerShell)
gh issue close <issue_number> --comment "Resolved and merged via PR #<pr_number>."
```

#### 5. Local Repository Synchronization & Branch Cleanup
From `<repo_root>`:
```bash
# Ubuntu 26.04 LTS (Bash)
git checkout main
git pull origin main
git branch -D <headRefName> || true
python3 tests/validate_site.py
```
```powershell
# Windows 11 (PowerShell)
git checkout main
git pull origin main
git branch -D <headRefName> 2>$null
python tests/validate_site.py
```
