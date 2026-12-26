# Google AdSense Activation Checklist

`laszershow.com` ships with dormant, environment-driven Google AdSense support. No ad scripts or slot containers render until `ADSENSE_CLIENT_ID` is configured in production.

## 1. Portal Settings (Recommended for `laszershow.com`)

- **Auto ads:** **OFF** (keeps unpredictable anchor/vignette overlays away from `laszer//cade` canvas touch targets and the dark glass layout).
- **Auto-optimization:** **OFF** at launch (revisit only after steady traffic if you want to A/B test).
- **Ad units:** Create 4 manual **Responsive Display** ad units in AdSense:
  1. `laszershow-home` → bottom of `/`
  2. `laszershow-blog` → bottom of `/focus/<slug>/`
  3. `laszershow-projects` → bottom of `/projects/`
  4. `laszershow-arcade` → bottom of `/laszercade/` and `/laszercade/<slug>/`
- **Privacy & messaging (CMP):** Configure Google's certified consent message for EEA, UK, and Switzerland visitors before enabling personalized ads.

## 2. Configure GitHub Secrets

In **GitHub → Settings → Secrets and variables → Actions**, add these 6 repository secrets:

| Secret | Example Value | Purpose |
|---|---|---|
| `ADSENSE_CLIENT_ID` | `ca-pub-1234567890123456` | Enables the AdSense meta tag, loader script, and slots |
| `ADSENSE_PUBLISHER_ID` | `pub-1234567890123456` | Serves `/ads.txt` (falls back to stripping `ca-` from client ID) |
| `ADSENSE_SLOT_BASE` | `1234567890` | Slot ID for the `base` homepage bottom ad |
| `ADSENSE_SLOT_CADE` | `4567890123` | Slot ID for `laszer//cade` lobby & cabinet bottom ads |
| `ADSENSE_SLOT_FOCUS` | `2345678901` | Slot ID for `laszer//focus` article bottom ads |
| `ADSENSE_SLOT_LAB` | `3456789012` | Slot ID for the `laszer//lab` index bottom ad |

> Adding these secrets in GitHub also clears the IDE warning `Context access might be invalid: ADSENSE_*` inside `.github/workflows/merge_into_main.yaml` once the GitHub Actions extension refreshes.

## 3. Deploy & Verify

1. Push to `main` (or trigger **Actions → Deploy laszershow.com → Run workflow**) so the Lightsail `.env` picks up the new secrets.
2. Verify `https://laszershow.com/ads.txt` returns HTTP `200` with `google.com, pub-..., DIRECT, f08c47fec0942fa0`.
3. Confirm desktop & mobile layout stability (CLS) on `/`, `/laszercade/`, `/projects/`, and a `/focus/` post.
4. For local smoke testing, set `ADSENSE_CLIENT_ID`, slot IDs, and `ADSENSE_ENABLE_IN_DEBUG=true` in your local `.env` (never commit `.env`).
