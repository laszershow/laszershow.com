"""Data migration seeding 3 foundational published laszer//focus posts with neon SVG graphics."""
from datetime import date, datetime, timezone
from django.db import migrations

POSTS = [
    {
        "category_slug": "game-design",
        "category_title": "Game Design",
        "slug": "designing-color-blind-friendly-browser-games",
        "title": "designing color-blind friendly browser games",
        "summary": (
            "i'm color-blind, so when i built laszer//cade i made one simple rule: "
            "never let color be the only clue. here's how shapes, arrows, borders, and audio do the heavy lifting."
        ),
        "hero_image": "laszershow/assets/focus/colorblind-games.svg",
        "hero_alt": "Diagram showing redundant visual encoding in Bug Zapper, Cipher Shift, and Signal Lock using shapes, borders, arrows, and labels.",
        "posted": date(2026, 12, 21),
        "feed_at": datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc),
        "body": "\n\n".join([
            "if you check the about page, you'll see a quick note: color-blind, but making do.",
            "that sounds fine until you try to build a fast neon arcade where half the fun is reading game state in a split second. red vs. green enemies? awful idea. subtle yellow vs. lime tiles? basically a guessing game for me. so when laszer//cade started coming together, i borrowed a simple rule from good qa and accessibility work: never let color be the only clue.",
            "instead of picking 'better' colors and hoping for the best, every cabinet layers at least two or three independent signals.",
            "bug zapper uses distinct silhouettes. standard bugs are circles (1 hit). flaky zig-zag bugs are diamonds. p0 blockers are chunky hexagons with 'P0' stamped right on them (2 hits). even if you stripped all the color out of the canvas and played in black and white, you'd still know exactly what's coming at you.",
            "cipher shift pairs arrows with border patterns. row 2 onward compares each letter column-wise against the tile directly above it. higher gets a solid cyan border and an up triangle (▲). lower gets a dashed pink border and a down triangle (▼). equal gets a neutral frame and an equals sign (=). plus every tile carries a plain-text aria-label for screen readers.",
            "signal lock mixes shape, position, number, and sound. a classic memory game usually relies on four colored pads. here, pad 1 is a cyan circle, pad 2 is a pink triangle, pad 3 is a yellow square, and pad 4 is a lime diamond — each wired to keys 1–4 and its own optional web audio pitch. color is just the bonus.",
            "the best part about designing this way? it doesn't just help color-blind players. it makes games clearer on dim phones in bright sunlight, faster to scan at high speed, and way easier to test. turns out good accessibility is just good design.",
        ]),
    },
    {
        "category_slug": "engineering",
        "category_title": "Engineering",
        "slug": "running-a-full-stack-django-site-on-aws-for-7-dollars",
        "title": "running a full-stack django site on aws for ~$7/mo",
        "summary": (
            "you don't need a pile of managed services or a surprise cloud bill to run django, "
            "postgresql, automatic https, a cdn, and ci/cd. here's the lean setup behind laszershow.com."
        ),
        "hero_image": "laszershow/assets/focus/seven-dollar-stack.svg",
        "hero_alt": "Architecture and monthly cost breakdown showing AWS Lightsail at $7/mo with Caddy, Django, PostgreSQL, S3 + CloudFront, and GitHub Actions at $0/mo.",
        "posted": date(2026, 12, 22),
        "feed_at": datetime(2026, 12, 22, 16, 0, tzinfo=timezone.utc),
        "body": "\n\n".join([
            "there's a weird habit in web dev where a tiny personal site ends up with a $60/mo architecture diagram. managed database here, load balancer there, separate container service, paid analytics script, and suddenly your portfolio costs more than your streaming apps.",
            "i wanted the opposite for laszershow.com: a real, persistent full-stack setup that survives redeploys, teaches me useful infra stuff, and stays cheap enough that i never worry about leaving it running 24/7.",
            "the whole site sits on a single $7/mo aws lightsail linux instance (1 gb ram, 2 vcpu, 40 gb ssd) running docker compose with three containers: caddy 2 for automatic let's encrypt https and /media serving, django + gunicorn inside a slim python image, and postgresql 16 backed by a persistent named volume so data never disappears when the app container updates.",
            "everything else leans on free tiers. static files (css, js, svgs) get synced to s3 and served globally through cloudfront (always free tier covers way more traffic than a personal sandbox needs). container images build and live on github container registry (ghcr.io). dns sits inside lightsail's free dns zone. ci/cd runs on github actions — merge to main, run tests, push image, sync cdn, ssh restart, run migrations, and auto-tag a semver release.",
            "analytics? built a tiny zero-pii daily counter table in django instead of bolting on a heavy third-party tracker. it only records a date, a generic event name (like pageview or game_start), and a count. no ips, no user agents, no cookies, no creepy fingerprinting.",
            "is it built to handle a million concurrent users? definitely not — and that's the point. by matching the stack to reality instead of hypothetical scale, the site stays fast, easy to reason about, and roughly seven bucks a month.",
        ]),
    },
    {
        "category_slug": "qa",
        "category_title": "QA",
        "slug": "the-currency-of-qa",
        "title": "the currency of qa",
        "summary": (
            "qa deals in information first and foremost. testing is just one tool in the bag — "
            "limiting qa to 'just testers' cuts out half the value they bring to the sdlc."
        ),
        "hero_image": "laszershow/assets/focus/currency-of-qa.svg",
        "hero_alt": "Information flow diagram showing raw stakeholder, requirement, task, and dev signals transformed through analysis, curation, aggregation, and testing into actionable information for the SDLC.",
        "posted": date(2026, 12, 23),
        "feed_at": datetime(2026, 12, 23, 21, 0, tzinfo=timezone.utc),
        "body": "\n\n".join([
            "after over a decade in software and games qa, the biggest shift in how i think about the job comes down to one idea: qa deals in information first and foremost.",
            "we take raw information in — from stakeholders, requirements, tickets, tasks, devs, designers, and live users. it's usually scattered, incomplete, or slightly contradictory. then we do work on that information and hand better information back.",
            "sometimes that work is testing. you click the buttons, run the automated suite, break the edge case, and report what happened. testing is a great tool, and it's definitely in the bag.",
            "but testing is only one tool in the bag.",
            "a lot of the time, the highest-value thing qa does happens before a single build even exists. it's analysis — reading a requirement and spotting the gap nobody noticed yet. it's curation — separating the noise from the three risks that actually matter before release. it's aggregation — connecting patterns across bug reports, dev comments, and stakeholder expectations so the whole team is finally looking at the same picture.",
            "when teams shrink qa down to 'just the testers' at the end of the pipeline, they leave most of that value on the table. you don't just lose early bug catching — you lose the translator, the pattern-spotter, and the person asking the awkward questions while changes are still cheap to make.",
            "good qa doesn't own quality by rubber-stamping builds. good qa trades in clarity, context, and honest risk signals across the entire sdlc — so the team can make smarter decisions faster.",
            "testing finds out what the software does. qa helps everyone figure out what that actually means.",
        ]),
    },
]


def seed_initial_focus_posts(apps, schema_editor):
    FocusCategory = apps.get_model("focus", "FocusCategory")
    FocusEntry = apps.get_model("focus", "FocusEntry")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    ContentType = apps.get_model("contenttypes", "ContentType")

    entry_ct = ContentType.objects.get_for_model(FocusEntry)

    for item in POSTS:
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
                "published_at": item["feed_at"],
            },
        )


def unseed_initial_focus_posts(apps, schema_editor):
    FocusEntry = apps.get_model("focus", "FocusEntry")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    slugs = [item["slug"] for item in POSTS]
    SiteUpdate.objects.filter(url__in=[f"/focus/{s}/" for s in slugs]).delete()
    FocusEntry.objects.filter(slug__in=slugs).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("focus", "0003_focusentry_hero_alt_focusentry_hero_image"),
        ("home", "0005_rename_blog_copy_to_focus"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(seed_initial_focus_posts, unseed_initial_focus_posts),
    ]
