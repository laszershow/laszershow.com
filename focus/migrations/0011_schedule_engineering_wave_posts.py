"""Data migration scheduling the next 3 engineering/QA/game-design Wednesday posts (Jan 20 - Feb 3, 2027)."""
from datetime import date, datetime, timezone

from django.db import migrations

ENGINEERING_WAVE_POSTS = [
    {
        "category_slug": "engineering",
        "category_title": "Engineering",
        "slug": "from-5-to-50000-dau-on-a-7-dollar-server",
        "title": "from 5 to 50,000 dau on a $7/mo server",
        "summary": (
            "How Redis-buffered pageviews, zero-write middleware, edge Cache-Control, and a static "
            "asset budget let a single $7/mo AWS Lightsail box survive real traffic spikes."
        ),
        "hero_image": "laszershow/assets/focus/scaling-7-dollar.svg",
        "hero_alt": (
            "Scaling architecture diagram showing CloudFront edge caching, Redis buffered analytics, "
            "and PostgreSQL 16 keeping a $7/mo AWS Lightsail box fast from 5 to 50,000 DAU."
        ),
        # Wednesday, Jan 20, 2027 at 9:00 AM PST (UTC-8)
        "posted": date(2027, 1, 20),
        "published_at": datetime(2027, 1, 20, 17, 0, tzinfo=timezone.utc),
        "body": """Running a personal Django site for 5 visitors a day is easy. The interesting question is: **what breaks first if a game or blog post actually hits a real traffic spike?**

Instead of preemptively upgrading to a $100/mo multi-region cluster, I audited every synchronous bottleneck on our $7/mo Lightsail box and eliminated write amplification one layer at a time.

## 1. Stop Writing to Postgres on Every Pageview

The fastest way to melt a 1 GB VM is running an `INSERT` or `UPDATE` on every `GET` request.

Our zero-PII analytics middleware now buffers pageview increments and hashed daily visitor sets in **Redis** (`redis:7-alpine`), flushing aggregated totals to PostgreSQL periodically via `flush_analytics`. Read traffic stays completely off the database write path.

## 2. Let the Edge Absorb Repeated Reads

Read-heavy arcade endpoints (daily cipher metadata and top-N leaderboards) now ship with explicit `Cache-Control: public, max-age=30, s-maxage=60, stale-while-revalidate=120` headers, while authenticated and private routes are guarded by `PrivateNoStoreMiddleware` (`Cache-Control: private, no-store`).

## 3. Guard Static Weight in CI

Egress bills sneak up when a 2 MB unoptimized PNG slips into `static/`. A lightweight CI test (`StaticAssetBudgetTests`) enforces strict byte budgets per file extension (SVGs <= 60 KB, CSS/JS <= 100 KB, PNGs <= 350 KB) on every PR.

## 4. Measure Before Upgrading

With `just load-test`, we can benchmark real latency and error rates locally or against staging before spending a dollar on bigger hardware.

> Scaling isn't about buying expensive infrastructure early — it's about removing silly bottlenecks so cheap infrastructure punches way above its weight.""",
    },
    {
        "category_slug": "qa",
        "category_title": "QA",
        "slug": "building-laszer-pulse-public-qa-telemetry",
        "title": "building laszer//pulse: public qa telemetry in the open",
        "summary": (
            "CI logs usually disappear into a private Actions tab nobody checks. Here's how we turned "
            "unit tests, coverage, and nightly Playwright smoke runs into a public QA dashboard."
        ),
        "hero_image": "laszershow/assets/focus/laszer-pulse-qa.svg",
        "hero_alt": (
            "Pipeline diagram showing GitHub Actions unit tests, coverage reports, and nightly "
            "Playwright E2E smoke tests feeding into the public laszer//pulse QA dashboard."
        ),
        # Wednesday, Jan 27, 2027 at 9:00 AM PST (UTC-8)
        "posted": date(2027, 1, 27),
        "published_at": datetime(2027, 1, 27, 17, 0, tzinfo=timezone.utc),
        "body": """Most test suites live in the dark. Tests run in GitHub Actions, turn green (or red), and the history vanishes into pages of workflow logs nobody ever scrolls back through.

I wanted quality to be a **first-class visible artifact** on the site itself — so I built [`laszer//pulse`](/metrics/qa/).

## How the Telemetry Loop Works

Every promotion PR and nightly production smoke run executes three steps:

1. **Run the suite** (`pytest` with JUnit XML + coverage JSON, or headless Chromium Playwright E2E).
2. **POST a tiny summary payload** to `/api/test-runs/` authenticated via a Bearer token (`TEST_TELEMETRY_TOKEN`).
3. **Render the history publicly** on `/metrics/qa/`: a 30-run pass/fail strip (paired with `✓`/`✗` symbols for color-blind accessibility), a 7-day daily-averaged coverage trend, and a 90-day failure hotspot list.

## Zero-PII & Easy Local Parity

`TestRun` stores zero user data — just suite name, pass/fail counts, duration, coverage percentage, commit SHA, and failing test names (auto-pruned after 90 days).

Even better: running `just sync-qa-data` pulls the latest public runs from `/metrics/qa/export/` straight into local SQLite (with an offline `--seed` fallback), so working on dashboard charts never means staring at an empty local screen.

> If quality matters enough to automate, it matters enough to make visible.""",
    },
    {
        "category_slug": "game-design",
        "category_title": "Game Design",
        "slug": "inside-cipher-shift-deterministic-daily-ciphers",
        "title": "inside cipher shift: deterministic daily ciphers & locked champions",
        "summary": (
            "How Cipher Shift generates the exact same 1–26 daily letter cipher for every player "
            "without a cron job, tracks deduced letter hierarchies, and locks Live-Day Champions."
        ),
        "hero_image": "laszershow/assets/focus/cipher-shift-engine.svg",
        "hero_alt": (
            "Diagram of the Cipher Shift game engine showing deterministic SHA-256 daily 1-to-26 "
            "letter permutations, column shift comparisons, and locked live-day champions."
        ),
        # Wednesday, Feb 3, 2027 at 9:00 AM PST (UTC-8)
        "posted": date(2027, 2, 3),
        "published_at": datetime(2027, 2, 3, 17, 0, tzinfo=timezone.utc),
        "body": """Daily puzzle games have a fun engineering constraint: **every player on Earth needs the exact same puzzle for a given Pacific calendar day**, ideally without running fragile midnight cron jobs to pre-populate a database table.

## Deterministic SHA-256 Permutations

In **Cipher Shift**, a puzzle's 1–26 letter point table is derived purely from:

```python
seed = hashlib.sha256(f"{puzzle_date.isoformat()}:{difficulty}:{seed_revision}".encode()).digest()
```

Feed that deterministic seed into a Fisher-Yates shuffle over `1..26`, and every worker process computes the identical cipher in microseconds with **zero database queries**. Need to manually reroll a day's letters? Bump `daily_seed_revision` via `just refresh-puzzles`.

## Column Shifts & Live Hierarchy Tracking

From guess #2 onward, each tile compares column-wise against the tile directly above it (`▲` higher, `▼` lower, `=` equal). Every comparison adds a directed edge (`S > C`, `T > N`), which the client folds into a live **discovered hierarchy** chain right below the input box.

## Archive Replays Without Stealing Yesterday's Crown

Once midnight Pacific rolls over, players can browse [Previous Puzzles](/laszercade/cipher-shift/archive/) and replay any past date. Archive submissions are flagged `is_archive_run=True` so you still get your score and full reveal — while the **Live-Day Champion** crowned during the actual live day stays permanently locked.

> Deterministic math keeps daily games simple, reproducible, and infinitely replayable.""",
    },
]


def schedule_engineering_wave(apps, schema_editor):
    FocusCategory = apps.get_model("focus", "FocusCategory")
    FocusEntry = apps.get_model("focus", "FocusEntry")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    ContentType = apps.get_model("contenttypes", "ContentType")

    entry_ct = ContentType.objects.get_for_model(FocusEntry)

    for item in ENGINEERING_WAVE_POSTS:
        cat, _ = FocusCategory.objects.get_or_create(
            slug=item["category_slug"],
            defaults={"title": item["category_title"]},
        )
        entry, created = FocusEntry.objects.get_or_create(
            slug=item["slug"],
            defaults={
                "title": item["title"],
                "summary": item["summary"],
                "hero_image": item["hero_image"],
                "hero_alt": item["hero_alt"],
                "body": item["body"],
                "category": cat,
                "is_published": True,
                "published_at": item["published_at"],
            },
        )
        if created:
            FocusEntry.objects.filter(pk=entry.pk).update(posted=item["posted"])

        SiteUpdate.objects.get_or_create(
            content_type_id=entry_ct.pk,
            object_id=entry.pk,
            defaults={
                "title": item["title"],
                "summary": item["summary"],
                "category": "blog",
                "significance": "major",
                "url": f"/focus/{item['slug']}/",
                "link_label": "read in laszer//focus",
                "is_published": True,
                "is_pinned": False,
                "published_at": item["published_at"],
            },
        )


def unschedule_engineering_wave(apps, schema_editor):
    FocusEntry = apps.get_model("focus", "FocusEntry")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    ContentType = apps.get_model("contenttypes", "ContentType")

    slugs = [item["slug"] for item in ENGINEERING_WAVE_POSTS]
    entry_ct = ContentType.objects.get_for_model(FocusEntry)
    entry_ids = list(FocusEntry.objects.filter(slug__in=slugs).values_list("pk", flat=True))
    if entry_ids:
        SiteUpdate.objects.filter(content_type_id=entry_ct.pk, object_id__in=entry_ids).delete()
        FocusEntry.objects.filter(pk__in=entry_ids).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("focus", "0010_focus_admin_media_uploads"),
        ("home", "0006_contactsubmission"),
    ]

    operations = [
        migrations.RunPython(
            schedule_engineering_wave,
            reverse_code=unschedule_engineering_wave,
        ),
    ]
