# Agent Skills Standardization (`laszershow` Org)

`laszershow.com` is the flagship reference for `.agents/skills/` across all `laszershow` repositories (`laszershow.com`, `laszergrid`, and future repos). Standardizing skills keeps git behavior, PR conventions, verification discipline, and writing tone consistent for maintainers and external contributors.

## 1. Skill Boundary: Shared vs. Repo-Specific

| Category | Ownership | Current Canonical Skills | Where They Live |
| --- | --- | --- | --- |
| **Org-wide shared skills** | Identical across all `laszershow` repos | `laszer-git-workflow`, `no-slop-truth` | Committed in each repo's `.agents/skills/` (flagship source of truth: `laszershow.com/.agents/skills/`) |
| **Repo-specific skills** | Tailored to one codebase's stack, UI, or database | `laszershow-issue-to-pr`, `laszershow-ui-and-a11y`, `safe-django-migrations` | Only in the owning repository's `.agents/skills/` |

### Canonical Shared Skills
1. **`laszer-git-workflow`** (`.agents/skills/laszer-git-workflow/SKILL.md`)
   - Enforces the `feature/* -> develop` (Squash & Merge) and `develop -> main` (Create a merge commit, user-approved, SemVer tag) workflow.
   - Enforces Conventional Commits, `just ci-dry-run`, `just clean-branches`, and staging hygiene.
2. **`no-slop-truth`** (`.agents/skills/no-slop-truth/SKILL.md`)
   - Enforces concise, zero-filler writing and strict separation of verified facts vs. assumptions or unrun checks.

### Audit of Existing `laszershow.com` Skills
- `no-slop-truth` -> **Shared** (org-wide, no repo-specific references required).
- `laszer-git-workflow` -> **Shared** (newly extracted from `laszershow-issue-to-pr`).
- `laszershow-issue-to-pr` -> **Repo-specific** (references `laszer-git-workflow` and adds Django/`just`/SVG/JS checks and `laszershow/laszershow.com` metadata).
- `laszershow-ui-and-a11y` -> **Repo-specific** (laszershow.com neon palette, all-lowercase UI, color-blind accessibility, strict XML SVGs, CSP-safe CSS).
- `safe-django-migrations` -> **Repo-specific** (Django + PostgreSQL 16 Lightsail migration rules).

## 2. Repo-Specific `<repo>-issue-to-pr` Template

Every `laszershow` repository should include a slim `<repo>-issue-to-pr/SKILL.md` that delegates branching/PR rules to `laszer-git-workflow` and declares only repo-local details:

```markdown
---
name: <repo>-issue-to-pr
description: Execute a scoped GitHub issue on <repo> end-to-end using laszer-git-workflow and <repo>-specific checks.
---

# Issue-to-PR Workflow (<repo>)

Follow `laszer-git-workflow` for branching (`feature/* -> develop` Squash & Merge, `develop -> main` merge commit), Conventional Commits, and PR reporting, and follow `no-slop-truth` for copy and status updates.

## Repo-Specific Settings
- **Repository:** `laszershow/<repo>`
- **Local verification:** `just ci-dry-run` (plus any stack-specific checks, e.g., `node --check`, Playwright E2E, or build checks)
- **Additional repo skills:** List stack-specific skills (e.g., UI/a11y, database migrations)
- **Do not commit:** List repo-specific untracked/secret files (e.g., `.env`, local DBs, build artifacts)
```

## 3. Distribution & Sync Strategy

- **Primary mechanism (committed in-repo):** Commit the canonical shared skills (`laszer-git-workflow`, `no-slop-truth`) directly inside each repository's `.agents/skills/` directory. This guarantees zero setup for external contributors, CI agents, and multi-machine environments.
- **Flagship source of truth:** Edit shared skills in `laszershow.com/.agents/skills/` first, then mirror updates into sibling repos (e.g., `laszergrid/.agents/skills/`) via a scoped `docs(agents): sync shared skills from laszershow.com` PR.
- **Optional personal/org plugin:** If shared skills grow beyond 4–5 skills or need hooks/MCP servers, package them into a single `laszer-org` Antigravity plugin while keeping `.agents/skills/` in each repo as the fallback for contributors who do not install the plugin.
