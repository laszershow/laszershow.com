"""Data migration updating seeded prose fields to proper sentence capitalization and grammar."""
from django.db import migrations


FOCUS_PROSE = {
    "designing-color-blind-friendly-browser-games": {
        "summary": (
            "I'm color-blind, so when I built laszer//cade I made one simple rule: "
            "never let color be the only clue. Here's how shapes, arrows, borders, and audio do the heavy lifting."
        ),
        "body": "\n\n".join([
            "If you check the about page, you'll see a quick note: color-blind, but making do.",
            "That sounds fine until you try to build a fast neon arcade where half the fun is reading game state in a split second. Red vs. green enemies? Awful idea. Subtle yellow vs. lime tiles? Basically a guessing game for me. So when laszer//cade started coming together, I borrowed a simple rule from good QA and accessibility work: never let color be the only clue.",
            "Instead of picking \"better\" colors and hoping for the best, every cabinet layers at least two or three independent signals.",
            "Bug Zapper uses distinct silhouettes. Standard bugs are circles (1 hit). Flaky zig-zag bugs are diamonds. P0 blockers are chunky hexagons with \"P0\" stamped right on them (2 hits). Even if you stripped all the color out of the canvas and played in black and white, you'd still know exactly what's coming at you.",
            "Cipher Shift pairs arrows with border patterns. Row 2 onward compares each letter column-wise against the tile directly above it. Higher gets a solid cyan border and an up triangle (▲). Lower gets a dashed pink border and a down triangle (▼). Equal gets a neutral frame and an equals sign (=). Plus every tile carries a plain-text aria-label for screen readers.",
            "Signal Lock mixes shape, position, number, and sound. A classic memory game usually relies on four colored pads. Here, pad 1 is a cyan circle, pad 2 is a pink triangle, pad 3 is a yellow square, and pad 4 is a lime diamond — each wired to keys 1–4 and its own optional Web Audio pitch. Color is just the bonus.",
            "The best part about designing this way? It doesn't just help color-blind players. It makes games clearer on dim phones in bright sunlight, faster to scan at high speed, and way easier to test. Turns out good accessibility is just good design.",
        ]),
    },
    "running-a-full-stack-django-site-on-aws-for-7-dollars": {
        "summary": (
            "You don't need a pile of managed services or a surprise cloud bill to run Django, "
            "PostgreSQL, automatic HTTPS, a CDN, and CI/CD. Here's the lean setup behind laszershow.com."
        ),
        "body": "\n\n".join([
            "There's a weird habit in web dev where a tiny personal site ends up with a $60/mo architecture diagram. Managed database here, load balancer there, separate container service, paid analytics script, and suddenly your portfolio costs more than your streaming apps.",
            "I wanted the opposite for laszershow.com: a real, persistent full-stack setup that survives redeploys, teaches me useful infra stuff, and stays cheap enough that I never worry about leaving it running 24/7.",
            "The whole site sits on a single $7/mo AWS Lightsail Linux instance (1 GB RAM, 2 vCPU, 40 GB SSD) running Docker Compose with three containers: Caddy 2 for automatic Let's Encrypt HTTPS and /media serving, Django + Gunicorn inside a slim Python image, and PostgreSQL 16 backed by a persistent named volume so data never disappears when the app container updates.",
            "Everything else leans on free tiers. Static files (CSS, JS, SVGs) get synced to S3 and served globally through CloudFront (Always Free tier covers way more traffic than a personal sandbox needs). Container images build and live on GitHub Container Registry (ghcr.io). DNS sits inside Lightsail's free DNS zone. CI/CD runs on GitHub Actions — merge to main, run tests, push image, sync CDN, SSH restart, run migrations, and auto-tag a SemVer release.",
            "Analytics? I built a tiny zero-PII daily counter table in Django instead of bolting on a heavy third-party tracker. It only records a date, a generic event name (like pageview or game_start), and a count. No IPs, no user agents, no cookies, and no creepy fingerprinting.",
            "Is it built to handle a million concurrent users? Definitely not — and that's the point. By matching the stack to reality instead of hypothetical scale, the site stays fast, easy to reason about, and roughly seven bucks a month.",
        ]),
    },
    "the-currency-of-qa": {
        "summary": (
            "QA deals in information first and foremost. Testing is just one tool in the bag — "
            "limiting QA to \"just testers\" cuts out half the value they bring to the SDLC."
        ),
        "body": "\n\n".join([
            "After over a decade in software and games QA, the biggest shift in how I think about the job comes down to one idea: QA deals in information first and foremost.",
            "We take raw information in — from stakeholders, requirements, tickets, tasks, devs, designers, and live users. It's usually scattered, incomplete, or slightly contradictory. Then we do work on that information and hand better information back.",
            "Sometimes that work is testing. You click the buttons, run the automated suite, break the edge case, and report what happened. Testing is a great tool, and it's definitely in the bag.",
            "But testing is only one tool in the bag.",
            "A lot of the time, the highest-value thing QA does happens before a single build even exists. It's analysis — reading a requirement and spotting the gap nobody noticed yet. It's curation — separating the noise from the three risks that actually matter before release. It's aggregation — connecting patterns across bug reports, dev comments, and stakeholder expectations so the whole team is finally looking at the same picture.",
            "When teams shrink QA down to \"just the testers\" at the end of the pipeline, they leave most of that value on the table. You don't just lose early bug catching — you lose the translator, the pattern-spotter, and the person asking the awkward questions while changes are still cheap to make.",
            "Good QA doesn't own quality by rubber-stamping builds. Good QA trades in clarity, context, and honest risk signals across the entire SDLC — so the team can make smarter decisions faster.",
            "Testing finds out what the software does. QA helps everyone figure out what that actually means.",
        ]),
    },
}

ARCADE_PROSE = {
    "bug-zapper": {
        "tagline": "Zap incoming bugs, flaky zig-zaggers, and 2-hit P0 blockers before they breach your laser turret.",
        "description": (
            "A fast, touch-friendly HTML5 Canvas arcade game built with color-blind friendly silhouettes: "
            "circles for standard bugs, diamonds for flaky zig-zag bugs, and hexagons for 2-hit P0 blockers."
        ),
    },
    "cipher-score": {
        "tagline": (
            "Every day, letters A–Z get secret point values across 3 separate difficulty ciphers. "
            "Submit 5 unique 5-letter words to maximize your combined score — only word totals are shown until try #5."
        ),
        "description": (
            "Choose Easy (1–26 with 2 anchor hints), Normal (1–26 pure deduction), or Hard "
            "(-10 to +25 with hidden negative trap letters). Each difficulty generates its own separate daily cipher.\n"
            "Repeat words are disabled, while repeated letters inside a word are fair game — deduce the jackpot "
            "letters across your 5 tries, then unlock the full A–Z point table, share your card, and claim the daily leaderboard."
        ),
    },
    "cipher-shift": {
        "tagline": (
            "A Cipher Score spin-off where only your single highest-scoring word counts — "
            "every tile from row 2 onward reveals if it scored higher (▲), lower (▼), or equal (=) to the tile above it."
        ),
        "description": (
            "Like Cipher Score, letters A–Z get fresh daily secret point values across 3 separate difficulty ciphers "
            "(Easy 1–26 with 2 anchor hints, Normal 1–26 pure deduction, and Hard -10 to +25 with hidden trap letters).\n"
            "You get 5 unique 5-letter words: every row displays its word total, and from try #2 onward each tile compares "
            "column-wise against the tile directly above it (▲ higher, ▼ lower, = same). Instead of summing all 5 words, "
            "only your single highest-scoring peak word goes onto the daily leaderboard."
        ),
    },
    "signal-lock": {
        "tagline": (
            "Watch and repeat escalating geometric synth sequences across 4 distinct shapes "
            "and optional Web Audio tones — in Endless or Daily Signal mode."
        ),
        "description": (
            "Each pad combines a unique shape (circle, triangle, square, diamond), key number (1–4), "
            "and synth pitch so play stays crisp with or without sound or color.\n"
            "Tempo ramps up every 3 rounds in Endless mode, or test yourself on the shared Daily Signal."
        ),
    },
    "packet-rush": {
        "tagline": (
            "Steer a neon data packet across 3 high-speed lanes, dodging firewall X-blocks "
            "and scooping up bonus data bits as clock speed climbs."
        ),
        "description": (
            "Stay alive as long as possible while grabbing yellow diamond bits (+25 pts each). "
            "Every firewall wave leaves at least one open lane — react fast as the clock climbs toward 2.7x."
        ),
    },
}

PROJECT_PROSE = {
    "laszershow-com": {
        "tagline": (
            "This very site — a Django portfolio, laszer//focus blog, zero-PII analytics sandbox, and 5-cabinet neon arcade "
            "deployed with Docker Compose on AWS Lightsail and CloudFront."
        ),
        "goals": "\n".join([
            "Build a working portfolio and engineering sandbox from scratch using open-source tools.",
            "Run a lean, low-cost 24/7 AWS architecture without unnecessary managed-service overhead.",
            "Maintain a persistent PostgreSQL database that survives every Docker redeploy (ready for projects, blog posts, user accounts, and comments).",
            "Automate testing, container builds, static CDN syncing, deployments, and semantic versioning end-to-end.",
        ]),
        "architecture_notes": "\n".join([
            "Ubuntu AWS Lightsail instance running Docker Compose: multi-stage Python 3.11 Django + Gunicorn app, PostgreSQL 16 backed by a persistent named volume, and Caddy 2 for automatic Let's Encrypt HTTPS.",
            "Static assets synced to AWS S3 and distributed globally via CloudFront CDN with django-storages and AWS Shield Standard.",
            "CI/CD powered by GitHub Actions, GitHub Container Registry (ghcr.io), and GitHub Secrets with SSH-based rolling restarts and automated Django migrations.",
            "Conventional Commit PR titles validated in CI and used to automatically tag semantic versions and publish GitHub Releases after successful deploys.",
        ]),
        "learnings": "\n".join([
            "Docker & Docker Compose: writing lean multi-stage Python images with non-root users, container healthchecks, and named volumes so PostgreSQL and uploaded media persist cleanly across redeploys.",
            "Caddy 2 & Django security: configuring zero-maintenance automatic HTTPS reverse proxying alongside Django's proxy SSL headers, HSTS, and CSRF trusted origins.",
            "AWS Lightsail, S3 & CloudFront: pairing a single Lightsail Linux instance and DNS zone with S3 + CloudFront static asset delivery and tuning Cache-Control (s-maxage + must-revalidate) for instant updates.",
            "GitHub Actions & release automation: building end-to-end pipelines for pytest/Django checks, GHCR image publishing, S3 sync + CloudFront invalidation, SSH deploys, and Conventional Commit SemVer releases.",
            "Frontend & accessible canvas UI: crafting a responsive, touch-friendly HTML5 Canvas mini-game with devicePixelRatio scaling and color-blind friendly shape and contrast patterns.",
        ]),
    },
    "laszercade": {
        "tagline": (
            "An in-browser neon arcade housing 5 original playable cabinets — Bug Zapper, "
            "Cipher Score, Cipher Shift, Signal Lock, and Packet Rush — with daily and all-time leaderboards."
        ),
        "goals": "\n".join([
            "Build a dedicated arcade hub on laszershow.com for bite-sized, original browser games and daily word puzzles.",
            "Experiment with diverse frontend and backend game loops — HTML5 Canvas action, Web Audio memory synths, and server-verified daily ciphers.",
            "Design every cabinet for responsive desktop and mobile play with color-blind friendly shapes, arrows, and high-contrast outlines.",
            "Provide zero-PII daily and all-time high-score leaderboards using fun guest callsigns today and ready for user accounts tomorrow.",
        ]),
        "architecture_notes": "\n".join([
            "Dedicated Django arcade app backed by PostgreSQL models (ArcadeGame & ArcadeScore) with a retro cabinet lobby and per-game detail pages.",
            "Client-side cabinets run zero-dependency vanilla JavaScript: Bug Zapper and Packet Rush on devicePixelRatio-scaled HTML5 Canvas 2D, and Signal Lock on the Web Audio API.",
            "Daily word puzzles (Cipher Score & Cipher Shift) run deterministic SHA-256 seeded server-side engines across 3 separate difficulty ciphers per day so letter values stay secret until try #5.",
            "High-score leaderboards issue zero-PII retro callsigns (e.g., NEON-FOX-42) stored in localStorage and automatically switch to registered usernames once accounts launch.",
        ]),
        "learnings": "\n".join([
            "requestAnimationFrame delta-time loops keep canvas action games smooth and consistent across 60Hz and 120Hz displays.",
            "Pairing distinct shapes, arrows (▲/▼/=), and border patterns with high-contrast neon outlines makes fast games and word puzzles fully readable without relying on color alone.",
            "Deterministic date+game+difficulty hashing lets multiple daily puzzles share a dictionary while keeping completely independent daily ciphers without cron jobs.",
            "Server-side scoring for daily word puzzles prevents client inspection leaks while keeping API payloads tiny and fast.",
        ]),
    },
}

FEED_SUMMARIES_BY_URL = {
    "/laszercade/cipher-shift/": (
        "Cabinet #05 is live in laszer//cade! Cipher Shift is a daily Cipher Score spin-off "
        "where each tile compares higher (▲), lower (▼), or equal (=) to the tile above it — "
        "and only your single highest-scoring peak word counts on the daily board."
    ),
    "/laszercade/": (
        "laszer//cade now has its own retro arcade floor with playable cabinets: "
        "Bug Zapper, Cipher Score, Signal Lock, Packet Rush, and Cipher Shift!"
    ),
    "/focus/": (
        "Wired up the database-backed laszer//focus blog with category and tag filtering and draft support, "
        "refreshed the tinted glass panes, and opened up the repository with contributing and security docs."
    ),
    "/projects/": (
        "Added a full projects showcase with technology stack filters, screenshot lightboxes, "
        "goals, architecture notes, learnings, and per-project devlogs — kicking off with laszershow.com."
    ),
    "/#bug-zapper-canvas": (
        "Built a touch-friendly HTML5 Canvas laser arcade game right on the home page with "
        "color-blind friendly enemy shapes: standard bugs, zig-zagging flaky bugs, and 2-hit P0 blockers."
    ),
    "/about/": (
        "Moved site background and creator notes off the landing page onto their own dedicated page."
    ),
}


def update_prose_capitalization(apps, schema_editor):
    FocusEntry = apps.get_model("focus", "FocusEntry")
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    Project = apps.get_model("projects", "Project")
    SiteUpdate = apps.get_model("home", "SiteUpdate")

    for slug, fields in FOCUS_PROSE.items():
        FocusEntry.objects.filter(slug=slug).update(**fields)

    for slug, fields in ARCADE_PROSE.items():
        ArcadeGame.objects.filter(slug=slug).update(**fields)

    for slug, fields in PROJECT_PROSE.items():
        Project.objects.filter(slug=slug).update(**fields)

    for slug, fields in FOCUS_PROSE.items():
        SiteUpdate.objects.filter(url=f"/focus/{slug}/").update(summary=fields["summary"])

    for url, summary in FEED_SUMMARIES_BY_URL.items():
        SiteUpdate.objects.filter(url=url).update(summary=summary)

    # Standalone feed rows without unique URLs
    SiteUpdate.objects.filter(title='added the "what\'s new" site updates feed').update(
        summary=(
            "Launched a unified home-page activity feed for new blog posts, projects, "
            "games, site updates, and future photo galleries — with major cards, compact "
            "minor changelog rows, and load-more pagination."
        )
    )
    SiteUpdate.objects.filter(title__icontains="mobile backdrop lock").update(
        summary=(
            "Locked the laser backdrop to 100lvh to stop mobile address-bar jumps, boosted "
            "project title contrast, and added the rainbow chevron nav icon."
        )
    )
    SiteUpdate.objects.filter(title__icontains="tuned cdn cache headers").update(
        summary=(
            "Configured S3 + CloudFront cache headers for instant browser refreshes and aligned "
            "desktop hero and content grids."
        )
    )
    SiteUpdate.objects.filter(title__icontains="v1.0.0 relaunch").update(
        summary=(
            "Rebuilt the site from scratch on Django 4.2, Docker Compose, persistent PostgreSQL 16, "
            "Caddy 2 auto-HTTPS, AWS Lightsail, and S3 + CloudFront CDN — backed by automated CI/CD deploys."
        )
    )


class Migration(migrations.Migration):
    dependencies = [
        ("focus", "0004_seed_initial_focus_posts"),
        ("home", "0005_rename_blog_copy_to_focus"),
        ("projects", "0006_rename_blog_copy_to_focus"),
        ("arcade", "0005_seed_cipher_shift"),
    ]

    operations = [
        migrations.RunPython(update_prose_capitalization, migrations.RunPython.noop),
    ]
