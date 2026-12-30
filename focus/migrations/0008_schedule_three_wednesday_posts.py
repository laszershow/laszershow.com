"""Data migration scheduling 3 new laszer//focus posts for the next three Wednesdays (9:00 AM PT)."""
from datetime import date, datetime, timezone

from django.db import migrations

SCHEDULED_POSTS = [
    {
        "category_slug": "engineering",
        "category_title": "Engineering",
        "slug": "why-simple-solutions-are-hard",
        "title": "why simple solutions are hard",
        "summary": (
            "Complexity happens by default; simplicity takes ruthless editing. "
            "Why adding one more flag feels cheap in the moment and expensive forever after."
        ),
        "hero_image": "laszershow/assets/focus/simple-solutions.svg",
        "hero_alt": (
            "Diagram comparing additive complexity—piling on flags, workarounds, and parallel "
            "systems—against subtractive simplicity that strips away noise to reveal a clear core."
        ),
        # Wednesday, Dec 30, 2026 at 9:00 AM PST (UTC-8)
        "posted": date(2026, 12, 30),
        "published_at": datetime(2026, 12, 30, 17, 0, tzinfo=timezone.utc),
        "body": """In software engineering and product design, everybody praises simplicity. We quote Leonardo da Vinci (*"Simplicity is the ultimate sophistication"*) and nod along when someone asks for a cleaner interface or a leaner architecture.

Yet shipping something genuinely simple is way harder than shipping something complex. Why is the messy path always the path of least resistance?

## Complexity Is Additive, Simplicity Is Subtractive

Complexity happens automatically. Requirements shift, edge cases show up in production, and teams grow. Every new request quietly adds another layer: one more conditional branch, one more feature flag, one more configuration knob.

Simplicity works in the opposite direction. It requires **ruthless editing**:

- Saying "no" to good-sounding extras so the core behavior stays obvious.
- Understanding the problem space deeply enough to know what can safely be deleted.
- Resisting the urge to solve hypothetical future requirements that don't exist yet.

## The Cost of Easy Answers

Under deadline pressure, additive fixes feel fast and pragmatic:

- Adding another optional parameter instead of rethinking a clumsy API.
- Bolting on a one-off workaround instead of fixing the underlying abstraction.
- Leaving legacy code untouched while spinning up a "temporary" parallel system next to it.

Those shortcuts save an afternoon today, then charge interest on every future user, tester, and developer who has to figure out which path actually runs.

## Designing for Clarity

Simple solutions don't show up on the first pass. Getting there takes time, empathy, and a bit of stubbornness:

1. **Invest in understanding:** Slow down enough to find the root problem instead of patching symptoms.
2. **Embrace constraints:** Treat limits (budget, screen size, scope) as forcing functions that cut out noise.
3. **Refine relentlessly:** Treat the first working version as a rough draft, not the finished build.

> True simplicity isn't a starting point — it's the reward for doing the hard work of simplification.""",
    },
    {
        "category_slug": "craft",
        "category_title": "Craft & Process",
        "slug": "the-value-of-analog-friction-in-a-digital-world",
        "title": "the value of analog friction in a digital world",
        "summary": (
            "Digital tools eliminated friction—and accidentally made it too easy to mistake speed "
            "for depth. Why paper notebooks and slow thinking still earn their place."
        ),
        "hero_image": "laszershow/assets/focus/analog-friction.svg",
        "hero_alt": (
            "Comparison of frictionless digital tools and intentional analog friction, showing "
            "analog excels at generation and contemplation while digital excels at editing and shipping."
        ),
        # Wednesday, Jan 6, 2027 at 9:00 AM PST (UTC-8)
        "posted": date(2027, 1, 6),
        "published_at": datetime(2027, 1, 6, 17, 0, tzinfo=timezone.utc),
        "body": """In the chase for maximum efficiency, we digitized almost every step of creative work. Ideas go straight into blank docs, notes sync across every screen in seconds, and every mistake disappears behind an infinite undo stack.

We removed almost all the friction. And yet plenty of engineers, writers, and designers keep drifting back to paper notebooks, pens, and index cards. It's not nostalgia — it's because **friction actually does useful cognitive work**.

## The Problem with Infinite Speed

Digital tools are built to stay out of the way. Words hit the screen at the speed of thought. That's awesome for firing off an email or capturing meeting notes, but it can work against deeper thinking.

When writing costs zero effort, it's easy to mistake **speed of output** for **depth of thought**. You dump the first half-baked idea onto the page because deleting it later is free. Frictionless tools reward accumulation instead of curation.

## How Friction Fosters Intentionality

Physical tools put deliberate resistance back into the loop:

- **The physical cost of writing:** Handwriting is slower than typing. That bottleneck forces your brain to summarize, filter, and pick sharper words *before* ink hits paper.
- **Spatial memory:** Paper gives ideas a physical address. You remember that a sketch lived in the top-left corner of a page three flips back, which helps recall and mental mapping in a way an endless scrolling doc rarely does.
- **Zero competing tabs:** A notebook has no notifications, no Slack badges, and no background sync. It asks for undivided attention by default.

## Picking the Right Environment

| Stage | Best Environment | Why It Works |
| --- | --- | --- |
| **Generation & ambiguity** | Analog (paper, pen, index cards) | Slows the loop enough to synthesize and think clearly |
| **Editing & distribution** | Digital (editor, version control, web) | Fast restructuring, search, collaboration, and publishing |

Using analog tools isn't about rejecting technology. It's about noticing that different stages of creative work thrive under different constraints.

> Introduce a little thoughtful friction early, and you slow down just enough to let better, more original ideas take root.""",
    },
    {
        "category_slug": "qa",
        "category_title": "QA",
        "slug": "qa-as-advocacy-speaking-up-with-empathy",
        "title": "qa as advocacy: speaking up with empathy",
        "summary": (
            "QA isn't about tearing work down—it's about speaking up for the users who aren't "
            "in the room, and delivering polite friction that turns good drafts into great releases."
        ),
        "hero_image": "laszershow/assets/focus/qa-as-advocacy.svg",
        "hero_alt": (
            "Three-stage diagram showing QA as polite, empathetic advocacy bridging silent end "
            "users and engineering teams to turn rough drafts into polished releases."
        ),
        # Wednesday, Jan 13, 2027 at 9:00 AM PST (UTC-8)
        "posted": date(2027, 1, 13),
        "published_at": datetime(2027, 1, 13, 17, 0, tzinfo=timezone.utc),
        "body": """Quality assurance gets misunderstood as the job of finding fault. When a QA engineer flags a weird edge case, questions a confusing flow, or pushes back on a release date, it can easily land as friction or criticism.

In practice, the best part of QA isn't tearing work down — it's **advocating for people who aren't in the room to speak up for themselves**.

## Giving a Voice to the User

The people who will actually rely on what we ship aren't sitting in sprint planning, code review, or bug triage. They don't have a Slack channel to flag a vague button label or a broken mobile layout before launch day.

QA steps into that gap. Speaking up for those users — especially when the clock is ticking and everybody just wants to merge — is a core part of the craft.

## The Art of Polite Friction

Even well-intentioned feedback can sting if it lands like a drive-by critique. How you deliver the message is what separates real advocacy from nitpicking:

- **Focus on the outcome, not the person:** Frame issues around what a user will hit rather than who wrote the code.
- **Acknowledge the intent:** Good ideas still have rough edges. Calling out what works makes it much easier to collaborate on what doesn't.
- **Bring context, not just complaints:** Clear reproduction steps, screenshots, and concrete suggestions turn a bug report into a partnership instead of a roadblock.

## Refinement Takes Time

At the end of the day, QA isn't saying someone's work or ideas are bad. It's saying they need polish and refinement — and both of those take time.

> When we treat QA as polite, persistent advocacy, the room shifts: instead of defending work against criticism, the whole team pulls together to give good ideas the care they need to shine.""",
    },
]


def schedule_three_wednesday_posts(apps, schema_editor):
    FocusCategory = apps.get_model("focus", "FocusCategory")
    FocusEntry = apps.get_model("focus", "FocusEntry")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    ContentType = apps.get_model("contenttypes", "ContentType")

    entry_ct = ContentType.objects.get_for_model(FocusEntry)

    for item in SCHEDULED_POSTS:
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


def unschedule_three_wednesday_posts(apps, schema_editor):
    FocusEntry = apps.get_model("focus", "FocusEntry")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    ContentType = apps.get_model("contenttypes", "ContentType")

    slugs = [item["slug"] for item in SCHEDULED_POSTS]
    entry_ct = ContentType.objects.get_for_model(FocusEntry)
    entry_ids = list(FocusEntry.objects.filter(slug__in=slugs).values_list("pk", flat=True))
    if entry_ids:
        SiteUpdate.objects.filter(content_type_id=entry_ct.pk, object_id__in=entry_ids).delete()
        FocusEntry.objects.filter(pk__in=entry_ids).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("focus", "0007_focusentry_published_at"),
        ("home", "0005_rename_blog_copy_to_focus"),
    ]

    operations = [
        migrations.RunPython(
            schedule_three_wednesday_posts,
            reverse_code=unschedule_three_wednesday_posts,
        ),
    ]
