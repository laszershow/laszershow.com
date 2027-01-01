"""Data migration upgrading the 3 original launch laszer//focus posts to rich Markdown formatting."""
from django.db import migrations

MARKDOWN_BODIES = {
    "designing-color-blind-friendly-browser-games": """If you check the [about page](/about/), you'll see a quick note: *color-blind, but making do.*

That sounds fine until you try to build a fast neon arcade where half the fun is reading game state in a split second. Red vs. green enemies? Awful idea. Subtle yellow vs. lime tiles? Basically a guessing game for me.

So when `laszer//cade` started coming together, I borrowed a simple rule from good QA and accessibility work:

> **Never let color be the only clue.**

Instead of picking "better" colors and hoping for the best, every cabinet layers at least two or three independent signals.

## How Each Cabinet Layers Redundant Cues

| Cabinet | Redundant Visual & Audio Signals |
| --- | --- |
| **Bug Zapper** | Distinct enemy silhouettes — circles (1-hit bugs), diamonds (flaky zig-zaggers), and chunky hexagons stamped `P0` (2-hit blockers) |
| **Cipher Shift** | Arrows + border patterns + `aria-label` — solid cyan + `▲` (higher), dashed pink + `▼` (lower), neutral frame + `=` (equal) |
| **Signal Lock** | Shape + position + key number + synth pitch — cyan circle (`1`), pink triangle (`2`), yellow square (`3`), lime diamond (`4`) |

## Bug Zapper: Silhouettes First

Even if you stripped all the color out of the canvas and played in black and white, you'd still know what's coming at you:

- **Standard bugs** are circles (1 hit).
- **Flaky zig-zag bugs** are diamonds with erratic movement.
- **P0 blockers** are chunky hexagons with `P0` stamped right on them (2 hits).

## Cipher Shift: Borders, Arrows, and Screen Readers

From row 2 onward, each tile compares column-wise against the tile directly above it:

- **Higher:** solid cyan border + up triangle (`▲`)
- **Lower:** dashed pink border + down triangle (`▼`)
- **Equal:** neutral frame + equals sign (`=`)

Every tile also carries a plain-text `aria-label` for screen readers.

## Signal Lock: Shape, Number, and Sound

Classic memory games usually lean on four colored pads. Here, pad `1` is a cyan circle, pad `2` is a pink triangle, pad `3` is a yellow square, and pad `4` is a lime diamond — each wired to keys `1–4` and its own optional Web Audio pitch. Color is just the bonus.

## Why It Pays Off for Everyone

Designing this way doesn't just help color-blind players. It makes games clearer on dim phones in bright sunlight, faster to scan at high speed, and way easier to test. Turns out good accessibility is just good design.""",
    "running-a-full-stack-django-site-on-aws-for-7-dollars": """There's a weird habit in web dev where a tiny personal site ends up with a $60/mo architecture diagram. Managed database here, load balancer there, separate container service, paid analytics script — and suddenly your portfolio costs more than your streaming apps.

I wanted the opposite for **laszershow.com**: a real, persistent full-stack setup that survives redeploys, teaches useful infra skills, and stays cheap enough that I never worry about leaving it running 24/7.

## The ~$7/mo Stack Breakdown

| Layer | Technology | Monthly Cost |
| --- | --- | ---: |
| **Compute & HTTPS** | 1 × AWS Lightsail Ubuntu VM (1 GB RAM, 2 vCPU, 40 GB SSD) + Caddy 2 | **$7.00** |
| **App & Database** | Django + Gunicorn + PostgreSQL 16 (persistent Docker volume) + Redis | $0.00 |
| **Static Assets & CDN** | AWS S3 + CloudFront (Always Free tier: 1 TB transfer / 10M requests) | ~$0.00 |
| **CI/CD & Registry** | GitHub Actions + GitHub Container Registry (`ghcr.io`) | $0.00 |
| **Email & DNS** | Cloudflare DNS + Email Routing + Resend SMTP free tier | $0.00 |

## Single-Box Docker Compose That Survives Redeploys

The whole site sits on one Lightsail Linux instance running Docker Compose:

- **Caddy 2** for automatic Let's Encrypt HTTPS and `/media/` serving.
- **Django + Gunicorn** inside a multi-stage slim Python container.
- **PostgreSQL 16** backed by a persistent named volume (`postgres_data`), plus nightly encrypted backups to a private S3 bucket so data never disappears when containers update.

## Leaning on Free Tiers Where They Actually Shine

Static assets (CSS, JS, SVGs) sync to S3 and serve globally through CloudFront. Container images live on `ghcr.io`. CI/CD runs on GitHub Actions: merge to `main`, run tests, build & push image, sync CDN, SSH restart, run migrations, verify `/health/`, and auto-tag a SemVer release.

## Zero-PII Analytics Without Third-Party Bloat

Instead of bolting on a heavy tracker, I built a tiny daily counter table in Django. It records a date, a generic event name (`pageview` or `game_start`), and a count — buffered in Redis and flushed cleanly. No IPs, no cookies, and no fingerprinting.

> Is it built to handle a million concurrent users? Definitely not — and that's the point. Matching the stack to reality instead of hypothetical scale keeps the site fast, understandable, and roughly seven bucks a month.""",
    "the-currency-of-qa": """After over a decade in software and games QA, the biggest shift in how I think about the job comes down to one idea:

> **QA deals in information first and foremost.**

We take raw information in — from stakeholders, requirements, tickets, tasks, devs, designers, and live users. It's usually scattered, incomplete, or slightly contradictory. Then we do work on that information and hand better information back.

## Testing Is Only One Tool in the Bag

Sometimes that work is testing: you click the buttons, run the automated suite, break the edge case, and report what happened. Testing is a great tool, and it's definitely in the bag.

**But testing is only one tool in the bag.**

A lot of the time, the highest-value thing QA does happens *before a single build even exists*:

- **Analysis:** Reading a requirement and spotting the gap nobody noticed yet.
- **Curation:** Separating background noise from the three risks that actually matter before release.
- **Aggregation:** Connecting patterns across bug reports, dev comments, and stakeholder expectations so the whole team is finally looking at the same picture.

## What Teams Lose When QA Is "Just the Testers"

When teams shrink QA down to end-of-pipeline button clickers, they leave most of that value on the table. You don't just lose early bug catching — you lose the translator, the pattern-spotter, and the person asking awkward questions while changes are still cheap to make.

Good QA doesn't own quality by rubber-stamping builds. Good QA trades in **clarity, context, and honest risk signals** across the entire SDLC so the team can make smarter decisions faster.

*Testing finds out what the software does. QA helps everyone figure out what that actually means.*""",
}

PREVIOUS_BODIES = {
    "designing-color-blind-friendly-browser-games": "\n\n".join([
        "If you check the about page, you'll see a quick note: color-blind, but making do.",
        "That sounds fine until you try to build a fast neon arcade where half the fun is reading game state in a split second. Red vs. green enemies? Awful idea. Subtle yellow vs. lime tiles? Basically a guessing game for me. So when laszer//cade started coming together, I borrowed a simple rule from good QA and accessibility work: never let color be the only clue.",
        'Instead of picking "better" colors and hoping for the best, every cabinet layers at least two or three independent signals.',
        'Bug Zapper uses distinct silhouettes. Standard bugs are circles (1 hit). Flaky zig-zag bugs are diamonds. P0 blockers are chunky hexagons with "P0" stamped right on them (2 hits). Even if you stripped all the color out of the canvas and played in black and white, you\'d still know exactly what\'s coming at you.',
        "Cipher Shift pairs arrows with border patterns. Row 2 onward compares each letter column-wise against the tile directly above it. Higher gets a solid cyan border and an up triangle (▲). Lower gets a dashed pink border and a down triangle (▼). Equal gets a neutral frame and an equals sign (=). Plus every tile carries a plain-text aria-label for screen readers.",
        "Signal Lock mixes shape, position, number, and sound. A classic memory game usually relies on four colored pads. Here, pad 1 is a cyan circle, pad 2 is a pink triangle, pad 3 is a yellow square, and pad 4 is a lime diamond — each wired to keys 1–4 and its own optional Web Audio pitch. Color is just the bonus.",
        "The best part about designing this way? It doesn't just help color-blind players. It makes games clearer on dim phones in bright sunlight, faster to scan at high speed, and way easier to test. Turns out good accessibility is just good design.",
    ]),
    "running-a-full-stack-django-site-on-aws-for-7-dollars": "\n\n".join([
        "There's a weird habit in web dev where a tiny personal site ends up with a $60/mo architecture diagram. Managed database here, load balancer there, separate container service, paid analytics script, and suddenly your portfolio costs more than your streaming apps.",
        "I wanted the opposite for laszershow.com: a real, persistent full-stack setup that survives redeploys, teaches me useful infra stuff, and stays cheap enough that I never worry about leaving it running 24/7.",
        "The whole site sits on a single $7/mo AWS Lightsail Linux instance (1 GB RAM, 2 vCPU, 40 GB SSD) running Docker Compose with three containers: Caddy 2 for automatic Let's Encrypt HTTPS and /media serving, Django + Gunicorn inside a slim Python image, and PostgreSQL 16 backed by a persistent named volume so data never disappears when the app container updates.",
        "Everything else leans on free tiers. Static files (CSS, JS, SVGs) get synced to S3 and served globally through CloudFront (Always Free tier covers way more traffic than a personal sandbox needs). Container images build and live on GitHub Container Registry (ghcr.io). DNS sits inside Lightsail's free DNS zone. CI/CD runs on GitHub Actions — merge to main, run tests, push image, sync CDN, SSH restart, run migrations, and auto-tag a SemVer release.",
        "Analytics? I built a tiny zero-PII daily counter table in Django instead of bolting on a heavy third-party tracker. It only records a date, a generic event name (like pageview or game_start), and a count. No IPs, no user agents, no cookies, and no creepy fingerprinting.",
        "Is it built to handle a million concurrent users? Definitely not — and that's the point. By matching the stack to reality instead of hypothetical scale, the site stays fast, easy to reason about, and roughly seven bucks a month.",
    ]),
    "the-currency-of-qa": "\n\n".join([
        "After over a decade in software and games QA, the biggest shift in how I think about the job comes down to one idea: QA deals in information first and foremost.",
        "We take raw information in — from stakeholders, requirements, tickets, tasks, devs, designers, and live users. It's usually scattered, incomplete, or slightly contradictory. Then we do work on that information and hand better information back.",
        "Sometimes that work is testing. You click the buttons, run the automated suite, break the edge case, and report what happened. Testing is a great tool, and it's definitely in the bag.",
        "But testing is only one tool in the bag.",
        "A lot of the time, the highest-value thing QA does happens before a single build even exists. It's analysis — reading a requirement and spotting the gap nobody noticed yet. It's curation — separating the noise from the three risks that actually matter before release. It's aggregation — connecting patterns across bug reports, dev comments, and stakeholder expectations so the whole team is finally looking at the same picture.",
        'When teams shrink QA down to "just the testers" at the end of the pipeline, they leave most of that value on the table. You don\'t just lose early bug catching — you lose the translator, the pattern-spotter, and the person asking the awkward questions while changes are still cheap to make.',
        "Good QA doesn't own quality by rubber-stamping builds. Good QA trades in clarity, context, and honest risk signals across the entire SDLC — so the team can make smarter decisions faster.",
        "Testing finds out what the software does. QA helps everyone figure out what that actually means.",
    ]),
}


def upgrade_to_markdown(apps, schema_editor):
    FocusEntry = apps.get_model("focus", "FocusEntry")
    for slug, body in MARKDOWN_BODIES.items():
        FocusEntry.objects.filter(slug=slug).update(body=body)


def revert_markdown(apps, schema_editor):
    FocusEntry = apps.get_model("focus", "FocusEntry")
    for slug, body in PREVIOUS_BODIES.items():
        FocusEntry.objects.filter(slug=slug).update(body=body)


class Migration(migrations.Migration):
    dependencies = [
        ("focus", "0008_schedule_three_wednesday_posts"),
    ]

    operations = [
        migrations.RunPython(upgrade_to_markdown, reverse_code=revert_markdown),
    ]
