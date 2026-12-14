# Issue Resolution Workflow

When tasked with resolving GitHub issues in `OpenGameStack-Launcher.github.io`, follow the canonical specifications in [docs/RESOLVING_ISSUES.md](../../docs/RESOLVING_ISSUES.md). When asked to orchestrate multi-issue creation, resolution, and PR review using subagents, activate the `issue-orchestration` skill (`.agents/skills/issue-orchestration/SKILL.md`).

## 0. Dual-OS Shell & Environment Rules
- Detect and follow the active host OS and shell reported by your runtime environment:
  - **Ubuntu 26.04 LTS (Bash):** Use `python3`, standard POSIX/Bash chaining (`&&` or `;`), and preserve strict LF line endings.
  - **Windows 11 (PowerShell 5.1+):** Use `python`, use `;` instead of `&&` (Windows PowerShell 5.1 does not support `&&`), never use POSIX utilities (`grep`, `ls`, `cat`, `sed`, `awk`), and never pass PowerShell flags such as `-ErrorAction SilentlyContinue` to external `git` or `gh` CLI commands.
- Always use native file tools (`write_file`, `edit_file`) rather than shell redirection to prevent UTF-16/BOM errors.
- Resolve sibling repositories relative to `<repo_root>` (`../ogs-launcher`, `../ogs-frozen-stacks`) and exclude `.venv/`, `.git/`, and `.worktrees/` when scanning files.
- Never use em-dashes (`U+2014`) or en-dashes (`U+2013`, when used as parenthetical dashes) in website copy, comments, commit messages, or documentation.

## 1. Triage & Select an Issue
- Fetch open issues using:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  gh issue list --state open --limit 50 --json number,title,labels,body
  ```
  ```powershell
  # Windows 11 (PowerShell)
  gh issue list --state open --limit 50 --json number,title,labels,body
  ```
- **CRITICAL:** Never run a bare `gh issue view <id>` command without `--json` (it can fail with `read:project` token scope errors). Always use:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  gh issue view <number> --json number,title,body,state,labels,assignees
  ```
  ```powershell
  # Windows 11 (PowerShell)
  gh issue view <number> --json number,title,body,state,labels,assignees
  ```
- Check for `Depends on #<number>` in the issue body. Only select an issue whose dependencies are `CLOSED` and merged into `main`.
- Work on issues **one at a time**, prioritizing critical/high severity and foundational or cross-repo synchronization issues (`type: catalog-sync`, `type: security-privacy`, shared `assets/css/site.css` or `tests/validate_site.py`) before localized copy or styling tweaks, starting with the lowest issue number in the top priority tier unless specified otherwise.

## 2. Create an Isolated Worktree Branch
- Follow `git_workflow.md`: always work inside `.worktrees/`, never directly on `main`:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  git fetch origin
  git worktree add .worktrees/issue-<number> -b fix/issue-<number>-<short-description> origin/main
  ```
  ```powershell
  # Windows 11 (PowerShell)
  git fetch origin
  git worktree add .worktrees/issue-<number> -b fix/issue-<number>-<short-description> origin/main
  ```
  *(Use `feature/issue-<number>-<short-description>` for enhancements, or `docs/issue-<number>-<short-description>` for documentation issues).*

## 3. Implement the Fix
- Write clean, semantic HTML5, modern CSS3, and defensive vanilla JS meeting every item in the issue's Acceptance Criteria.
- Preserve OGS Website architectural rules: zero external dependencies or build steps, self-hosted fonts and images, offline-resilient static HTML fallback in `tools/index.html`, metadata parity across `content/tools.json`, `scripts/build_content.py`, and `tools/*/index.html`, safe DOM creation (`textContent`, never `innerHTML`), and `rel="noopener noreferrer"` on external `target="_blank"` links.

## 4. Automated Validation & Testing
- Add or update validation checks in `tests/validate_site.py` when introducing new pages, structural invariants, or catalog requirements.
- Run the automated site validator (and `scripts/build_content.py --check` when tool metadata or profile pages are affected) inside the worktree:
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
- All checks **MUST** pass (`tests failed: 0`, exit code `0`) before proceeding.
- If you start a local HTTP preview server (`python3 -m http.server 8000 --bind 127.0.0.1` on Bash or `python -m http.server 8000 --bind 127.0.0.1` on PowerShell) for visual inspection, stop it cleanly (`pkill -f "http.server" || true` on Bash; `Stop-Process` or `manage_task` `kill` on PowerShell) and delete any temporary screenshots before committing.

## 5. Commit & Open Pull Request
- Run `git status` inside the worktree and ensure all modified and new files are staged and committed.
- Push the branch to origin (`git push -u origin HEAD`).
- Write the PR description to `pr_body.md` using `write_file` (following `.github/pull_request_template.md`, including `Resolves #<number>` and the **Handoff for PR Reviewer & Documentation Agent** section), create the PR, and immediately remove `pr_body.md`:
  ```bash
  # Ubuntu 26.04 LTS (Bash)
  gh pr create --title "<type>: <short description> (Resolves #<number>)" --body-file pr_body.md --base main
  rm -f pr_body.md
  ```
  ```powershell
  # Windows 11 (PowerShell)
  gh pr create --title "<type>: <short description> (Resolves #<number>)" --body-file pr_body.md --base main
  Remove-Item -Path pr_body.md -Force -ErrorAction SilentlyContinue
  ```

## 6. Handoff Boundaries
- **Do not update project documentation** (`docs/TESTING.md`, `docs/MANUAL_TESTING.md`, `README.md`) during the resolver step unless the issue itself is a documentation issue; provide handoff notes in the PR body for the PR Reviewer & Documentation Agent.
- **Do not merge the PR** from the resolver role. Either hand off to the `pr_reviewer` subagent (when running the authorized `issue-orchestration` pipeline) or report the PR URL to the user.
