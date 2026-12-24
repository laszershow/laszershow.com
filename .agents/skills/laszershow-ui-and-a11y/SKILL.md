---
name: laszershow-ui-and-a11y
description: Apply laszershow.com's visual style, casing rules, color-blind accessibility standards, SVG XML rules, and CSP-friendly CSS conventions when editing templates, static assets, or games.
---

# UI & Accessibility Standards (laszershow.com)

Apply these rules whenever editing Django templates, CSS, JavaScript, SVG assets, or database-seeded copy.

## 1. Casing & Copy Convention
- **All-lowercase:** Navigation links, page titles (`<h1>`), section headers (`<h2>`), badges/pills, buttons, and action links.
- **Proper sentence capitalization & grammar:** All prose — paragraphs, taglines, list items, legal copy, blog summaries and bodies, project descriptions, arcade descriptions, and feed summaries.

## 2. Color-Blind Friendly Design
- **Never let color be the only clue.** Always pair color with at least one redundant cue:
  - Distinct silhouette/shape (e.g., circle, triangle, square, diamond, hexagon)
  - Border style (solid vs. dashed)
  - Symbol/arrow (`▲`, `▼`, `=`, `★`, `P0`)
  - Plain-text label and/or `aria-label`
- Maintain strong contrast over translucent dark glass panes and `base.png`.

## 3. Standalone SVG Rules
- Standalone `.svg` files loaded via `<img>` are parsed as **strict XML**.
- **Never** use HTML named entities such as `&rarr;`, `&middot;`, or `&nbsp;` inside `.svg` files — use literal Unicode (`→`, `·`) or numeric entities (`&#8594;`).
- Include `role="img"` and a descriptive `aria-label` on standalone SVG graphics.
- Run `laszershow.tests.StaticSvgValidityTests` to confirm every `.svg` parses cleanly.

## 4. CSP & Cache Hygiene
- Avoid inline `style="..."` attributes and inline `onclick="..."` handlers; put rules in `site.css` or `arcade.css`.
- Bump the `?v=` query parameter when editing `site.css` or `arcade.css` until automated asset hashing (#57) lands.
- Check responsive behavior conceptually for both narrow mobile (`375px`) and desktop (`1440px`).
