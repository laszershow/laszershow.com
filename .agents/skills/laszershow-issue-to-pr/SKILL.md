---
name: laszershow-issue-to-pr
description: Execute a scoped GitHub issue on laszershow.com end-to-end using laszer-git-workflow and laszershow.com Django/UI verification checks.
---

# Issue-to-PR Workflow (laszershow.com)

Use this workflow when asked to implement or pick up a GitHub issue in `laszershow/laszershow.com`.

Follow **`laszer-git-workflow`** for branching (`feature/* -> develop` Squash & Merge without user approval, `develop -> main` merge commit with user approval), Conventional Commits, branch cleanup (`just clean-branches`), and truthful PR reporting. Follow **`no-slop-truth`** for all copy and status updates.

## Repo-Specific Settings

- **Repository:** `laszershow/laszershow.com`
- **Issue lookup:** `gh issue view <number> --repo laszershow/laszershow.com`
- **Additional repo skills:**
  - `laszershow-ui-and-a11y` when editing templates, CSS, SVGs, or games.
  - `safe-django-migrations` when adding or editing Django schema/data migrations.
- **Do not commit:** `.env`, `db.sqlite3`, `.coverage`, or scratch files.

## Repo-Specific Verification

Run before committing:

```bash
just ci-dry-run
# or for fast unit/lint/migration checks before running E2E separately:
just ci-dry-run --skip-e2e
just e2e
```

Additional checks when relevant:
- If you added or edited `.js` files, run `node --check <path>`.
- If you added or edited `.svg` files, verify strict XML parsing (`StaticSvgValidityTests`, included in `just ci-dry-run`).
- Remember `merge_into_main.yaml` computes automatic SemVer releases from `develop -> main` PR titles and merge commits.
