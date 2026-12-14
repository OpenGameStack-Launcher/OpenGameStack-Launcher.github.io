# Pull Request Review and Merge Workflow

When reviewing and merging Pull Requests in `OpenGameStack-Launcher.github.io`, adhere to the canonical standards in [docs/REVIEWING_AND_MERGING_PRS.md](../../docs/REVIEWING_AND_MERGING_PRS.md) and `.agents/skills/code-review/SKILL.md`.

## 1. Discovery and Inspection
- Fetch open PRs using `gh pr list --state open --json number,title,headRefName,baseRefName`.
- **CRITICAL:** Never run a bare `gh pr view <ID>` command without `--json` (to avoid `read:project` token scope errors). Always inspect PR metadata and diffs using:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  gh pr view <PR_ID> --json number,title,body,state,baseRefName,headRefName,commits,files
  gh pr diff <PR_ID>
  ```
  ```powershell
  # Windows 11 (PowerShell)
  gh pr view <PR_ID> --json number,title,body,state,baseRefName,headRefName,commits,files
  gh pr diff <PR_ID>
  ```
- Audit the changes against:
  - **Acceptance Criteria & Dependencies:** All issue checklist items met; any `Depends on #X` issues closed and merged.
  - **OGS Website Standards:** Semantic HTML5, shared CSS tokens in `assets/css/site.css`, zero external dependencies/CDNs/trackers, `rel="noopener noreferrer"` on external `target="_blank"` links, non-empty `alt` text on images, safe DOM construction (`textContent` instead of `innerHTML`), static fallback parity in `tools/index.html`, metadata alignment across `content/tools.json`, `scripts/build_content.py`, and `tools/*/index.html`, and cross-repo alignment with sibling `../ogs-launcher` and `../ogs-frozen-stacks/repository.json`.
  - **Test Coverage:** Adequate validation checks in `tests/validate_site.py`.

## 2. Worktree Reuse or Creation
- First check if the resolver's worktree already exists locally (e.g., `.worktrees/issue-<issue_number>` or `.worktrees/<headRefName>`).
  - **If it exists locally:** Perform your review, test execution, and documentation commits directly inside that existing worktree so you do not orphan it.
  - **If it does not exist locally:** Fetch the branch and create `.worktrees/review-pr-<PR_ID>`:
    ```bash
    # Ubuntu 26.04 LTS (Bash)
    git fetch origin
    git worktree add .worktrees/review-pr-<PR_ID> <headRefName>
    ```
    ```powershell
    # Windows 11 (PowerShell)
    git fetch origin
    git worktree add .worktrees/review-pr-<PR_ID> <headRefName>
    ```

## 3. Independent Validation Execution
- Inside the worktree, run the automated static site validator (and `scripts/build_content.py --check` if tool metadata or profile pages changed):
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
- Confirm 0 failures (`tests failed: 0`, exit code `0`).
- If you start a local HTTP preview server (`python3 -m http.server 8000 --bind 127.0.0.1` or `python -m http.server 8000 --bind 127.0.0.1`), stop it cleanly afterward (`pkill -f "http.server" || true` on Bash; `Stop-Process` or `manage_task` `kill` on PowerShell) and remove any temporary screenshots (`rm -f screenshot* agent_screenshot*` vs `Remove-Item`).

## 4. Documentation Coordination & Fixes (Prior to Merge)
- As the **Documentation Steward**, review the PR's "Handoff for PR Reviewer & Documentation Agent" section and synchronize `docs/TESTING.md`, `docs/MANUAL_TESTING.md`, and `README.md` as needed.
- If the PR needs documentation updates or minor review fixes, apply them inside the worktree, re-run `tests/validate_site.py`, verify `git status` is clean, commit, and push to the PR branch:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  git add -A
  git commit -m "docs: synchronize documentation and review updates for PR #<PR_ID>"
  git push origin HEAD:<headRefName>
  ```
  ```powershell
  # Windows 11 (PowerShell)
  git add -A
  git commit -m "docs: synchronize documentation and review updates for PR #<PR_ID>"
  git push origin HEAD:<headRefName>
  ```

## 5. Safe Merge and Complete Cleanup
Once validation checks pass and documentation is pushed:
1. Dispatch and monitor the manual CI pre-merge gate against the feature branch (wait ~8 seconds after dispatching before querying `gh run list`, or extract the run ID from the URL printed by `gh workflow run`):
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
   Confirm the run exits with status code 0 before proceeding. *(Note: On a bootstrap PR introducing `workflow_dispatch`, verify the `pull_request` workflow run instead.)*
2. Stop any lingering local HTTP preview servers, return to `<repo_root>`, and remove any local worktrees for this issue/PR without passing PowerShell flags (`-ErrorAction`) to external `git` CLI commands:
   ```bash
   # Ubuntu 26.04 LTS (Bash)
   pkill -f "http.server" || true
   cd "$(git rev-parse --show-toplevel)"
   git worktree remove .worktrees/issue-<issue_number> --force || true
   git worktree remove .worktrees/review-pr-<PR_ID> --force || true
   rm -rf .worktrees/issue-<issue_number> .worktrees/review-pr-<PR_ID>
   git worktree prune
   ```
   ```powershell
   # Windows 11 (PowerShell)
   Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'http\.server' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
   Set-Location (git rev-parse --show-toplevel)
   git worktree remove .worktrees/issue-<issue_number> --force 2>$null
   git worktree remove .worktrees/review-pr-<PR_ID> --force 2>$null
   if (Test-Path ".worktrees/issue-<issue_number>") { Remove-Item -Path ".worktrees/issue-<issue_number>" -Recurse -Force -ErrorAction SilentlyContinue }
   if (Test-Path ".worktrees/review-pr-<PR_ID>") { Remove-Item -Path ".worktrees/review-pr-<PR_ID>" -Recurse -Force -ErrorAction SilentlyContinue }
   if (Test-Path ".git/worktrees/issue-<issue_number>") { Remove-Item -Path ".git/worktrees/issue-<issue_number>" -Recurse -Force -ErrorAction SilentlyContinue }
   if (Test-Path ".git/worktrees/review-pr-<PR_ID>") { Remove-Item -Path ".git/worktrees/review-pr-<PR_ID>" -Recurse -Force -ErrorAction SilentlyContinue }
   git worktree prune
   ```
3. Merge the PR using a standard merge commit (never squash or rebase):
   ```bash
   # Ubuntu 26.04 LTS (Bash)
   gh pr merge <PR_ID> --merge --delete-branch
   ```
   ```powershell
   # Windows 11 (PowerShell)
   gh pr merge <PR_ID> --merge --delete-branch
   ```
4. Synchronize `main`, delete the local feature branch, run `tests/validate_site.py` on `main`, and confirm the linked issue is `CLOSED`:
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
