# AI Dev Partner — Design Doc & Working Notes

This document captures how `laszershow.com` is built and maintained with an AI coding agent as a practical development partner — not a black-box code generator.

## Goals
1. **Plan upfront to spend fewer tokens later:** Turn ideas into concrete, scoped GitHub issues (context, checklist, file touchpoints, acceptance criteria, `Priority`, and `Size`) so future sessions can pick up a ticket and start coding immediately on lighter/faster models.
2. **Keep quality verifiable:** Every claim is backed by something read or executed (`manage.py check`, `makemigrations --check --dry-run`, tests, strict SVG XML checks, live `curl` checks).
3. **Eliminate repeated instructions:** Encode house rules in small, focused skills under `.agents/skills/` so they load automatically when relevant.
4. **Stay zero-slop and honest:** Direct, concise output that distinguishes verified facts from assumptions and unknowns.

## Workflow Loop
```text
Idea → Scoped GitHub Issue (Project #1 Priority + Size)
     → Feature branch off main
     → Minimal, scoped edits (guided by repo skills)
     → Local checks, migrations, and tests
     → Conventional Commit PR (auto SemVer release on merge)
     → Live verification when applicable
```

## Version-Controlled Skills (`.agents/skills/`)

| Skill | Purpose |
|---|---|
| `no-slop-truth` | Strips filler/hype and requires distinguishing verified facts, assumptions, and unknowns. |
| `laszershow-issue-to-pr` | Standardizes syncing `main`, branching, minimal edits, local verification, and Conventional Commit PR creation. |
| `laszershow-ui-and-a11y` | Encodes lowercase UI chrome vs. capitalized prose, color-blind redundant cues, strict XML SVG rules, and CSP-safe CSS. |
| `safe-django-migrations` | Protects the persistent PostgreSQL 16 database during unattended Lightsail deploys. |

## What We've Shipped Together So Far
- **`v1.6.0` (`laszer//cade`):** Dedicated retro arcade hub with 4 playable games and zero-PII daily/all-time leaderboards.
- **Backlog & GitHub Project #1:** 30+ detailed, implementation-ready issues synced with `Priority` (`P0`/`P1`/`P2`) and `Size` (`S`/`M`/`L`) fields.
- **`v1.7.0` (Cipher Shift):** 5th playable cabinet — a daily Cipher Score spin-off with column-wise shift clues (`▲`/`▼`/`=`), peak-word scoring, full-width newest-first lobby cards, and custom neon SVG previews.
- **`v1.8.0` (AdSense Readiness):** CLS-safe ad slot containers without inline `style=`, activation runbook (`docs/adsense.md`), and live `/ads.txt` verification.
- **`v1.8.1` (`laszer//focus`):** Deep refactor replacing the legacy blog app with `focus/` (`/focus/`), including a production-safe data & metadata migration.
- **`v1.9.0` (Foundational Posts):** Published the first 3 `laszer//focus` posts (including *The Currency of QA*) with custom neon SVG diagrams.
- **`v1.9.1` (SVG & Prose Polish):** Fixed an invalid XML HTML entity (`&rarr;`) in `currency-of-qa.svg`, added `StaticSvgValidityTests`, standardized prose capitalization across templates and DB records, and guarded non-numeric AdSense slot placeholders.

## Real Lessons Learned
- **Always test app-rename migrations against an existing DB:** Testing `focus.0002_migrate_legacy_blog_data` locally caught a real `auth_permission.content_type_id` foreign-key constraint failure before it ever reached production PostgreSQL.
- **Standalone SVGs are strict XML:** An HTML named entity (`&rarr;`) rendered fine mentally in HTML context but broke `<img>` loading in browsers. An automated XML parse test (`StaticSvgValidityTests`) prevents regressions.
- **Keep planning and execution separate:** Well-scoped GitHub issues let cheaper/faster model turns execute cleanly without re-deriving architecture every time.
- **Small, explicit skills beat giant prompt walls:** Four short, focused `SKILL.md` files stay readable, version-controlled, and load only when relevant.

## Next Ideas
- Track token/effort savings across `S`, `M`, and `L` issues picked up via `laszershow-issue-to-pr`.
- Add a lightweight Playwright smoke-test skill once `#68` lands.
- Write a `laszer//focus` post summarizing the lessons from building with an AI partner.
