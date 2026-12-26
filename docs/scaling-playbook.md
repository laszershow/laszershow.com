# Scaling Playbook: 5 → 50,000 DAU (`laszershow.com`)

Practical runbook for scaling `laszershow.com` from launch (5 DAU) to viral traffic (50,000 DAU) while keeping hosting lean and self-funding.

---

## 1. Current Baseline Architecture (\$7/mo)

- **Compute:** AWS Lightsail Ubuntu 24.04 LTS — **1 GB RAM, 2 vCPU, 40 GB SSD (\$7/mo)** + 1 GB swap.
- **App stack:** Caddy 2 (TLS + reverse proxy) → Gunicorn (`--workers 2 --threads 2` = 4 concurrent requests) → PostgreSQL 16 + Redis 7 (`64 MB` LRU).
- **Optimizations already live:**
  - `PageViewMiddleware` buffers pageviews and DAU/MAU/YAU hashes in Redis (`ANALYTICS_BUFFER_ENABLED=true`) — **zero synchronous DB writes** on HTML `GET` requests.
  - Shared Redis cache for rate limiters and 30-second leaderboard read caching.
  - `Cache-Control: public, max-age=30, s-maxage=60, stale-while-revalidate=120` on read-only arcade APIs.
  - Auto-versioned static assets (`STATIC_ASSET_VERSION`) synced to S3 + CloudFront (1 TB/mo Always Free transfer).

### Running a Local or Staging Baseline

```bash
# Against local dev server or Docker Compose (:8080)
inv local.load-test --base-url=http://127.0.0.1:8080 --requests=120 --concurrency=12
```

*(Note: the load-test user agent includes `monitoring`, so it never inflates public `/metrics/` counts.)*

---

## 2. Scaling Triggers & Upgrade Path

| Stage | Traffic Band | Infra Tier | Monthly Cost | What to Change |
| --- | --- | --- | ---: | --- |
| **Tier 0 (Current)** | 5 – 2,500 DAU | Lightsail 1 GB / 2 vCPU + Cloudflare DNS-only | **\$7/mo** | No changes needed. Redis + buffered analytics + CloudFront handle steady load easily. |
| **Tier 1 (Edge Offload)** | 2,500 – 15,000 DAU (or HN/Reddit spikes) | Same \$7/mo box + **Cloudflare Proxy (Orange Cloud)** | **\$7/mo** | Execute `#133`: install Cloudflare Origin CA cert in Caddy, switch SSL to **Full (Strict)**, flip `@`/`www` to Proxied, enable Cache Rules honoring `s-maxage=60` on `/laszercade/api/*`. Absorbs 80%+ of read bursts at the edge for \$0. |
| **Tier 2 (Vertical Bump 1)** | 15,000 – 30,000 DAU | Lightsail **2 GB RAM / 2 vCPU** | **\$12/mo** | Snapshot Lightsail instance → restore to 2 GB plan → reattach Static IP (~5 min maintenance). Bump Gunicorn to `--workers 3 --threads 4` and Redis `--maxmemory 128mb`. |
| **Tier 3 (Vertical Bump 2)** | 30,000 – 50,000+ DAU | Lightsail **4 GB RAM / 2 vCPU** | **\$24/mo** | Snapshot → restore to 4 GB plan → reattach Static IP. Bump Gunicorn to `--workers 4 --threads 4`, Redis `--maxmemory 256mb`, and Postgres `shared_buffers=512MB`. |

### Watchlist Thresholds (When to Act)
- **Upgrade to Tier 1 (Cloudflare Proxy)** as soon as sustained traffic exceeds **~1,500 DAU** or `p95` latency on `/laszercade/` exceeds **350 ms**.
- **Upgrade Lightsail RAM (Tier 2/3)** when `free -m` shows swap usage sustained **> 40%** or Gunicorn worker timeouts appear in `docker compose logs web`.

---

## 3. Self-Funding Break-Even Math

Assuming conservative tech/puzzle AdSense RPM (\$1.50–\$4.00 per 1,000 pageviews after 40–60% ad-blocker rates) and ~2 pageviews/DAU/day:

| DAU | Est. Monthly Pageviews | Conservative AdSense | Supporter Tips (`#128`) | Infra Cost | Net Margin |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | ~6,000 | \$9 – \$24 | 2 supporters (~\$10) | \$7/mo | **+\$12 to +\$27/mo** |
| 1,000 | ~60,000 | \$90 – \$240 | 5 supporters (~\$25) | \$7/mo | **+\$108 to +\$258/mo** |
| 5,000 | ~300,000 | \$450 – \$1,200 | + native sponsor | \$7–\$12/mo | **+\$440+/mo** |
| 50,000 | ~3,000,000 | \$4,500 – \$12,000 | + sponsors / QA kits | \$24/mo | **+\$4,475+/mo** |
