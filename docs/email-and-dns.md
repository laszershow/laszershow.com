# Email & DNS Architecture (`laszershow.com`)

Reference runbook for how DNS, inbound `contact@laszershow.com` mail, outbound replies from Gmail, and Django transactional emails (`#112`) fit together at **$0/month**.

---

## Overview

```mermaid
flowchart LR
    Sender(["External Sender"]) -->|To: contact@laszershow.com| CF["Cloudflare Email Routing\n(Free · MX + Root SPF)"]
    CF -->|Forwards to| Gmail["Dedicated Gmail Inbox\n(Android / Web)"]
    Gmail -->|Send mail as contact@laszershow.com| Resend["Resend SMTP\n(smtp.resend.com:587 · Free 3k/mo)"]
    Django["Django on Lightsail\n(Password Resets)"] -->|EMAIL_HOST=smtp.resend.com| Resend
    Resend -->|DKIM + send.laszershow.com| Recipient(["Recipient Inbox"])
```

- **Inbound (`contact@laszershow.com`):** Handled by **Cloudflare Email Routing** → forwarded to the dedicated Gmail inbox.
- **Outbound personal replies:** Sent from the dedicated Gmail inbox via **Send mail as** using **Resend SMTP** (`smtp.resend.com:587`).
- **Outbound app emails (password resets):** Sent by Django via **Resend SMTP** using GitHub Actions Secrets written to `/opt/laszershow/.env`. Local dev and CI automatically fall back to Django's console/in-memory backend.

---

## DNS Configuration (Cloudflare Free Plan)

1. **Web traffic (`laszershow.com`, `www.laszershow.com`, `admin.laszershow.com`):**
   - Point `A` records for `@`, `www`, and `admin` to the Lightsail Static IP with **Proxy Status = Proxied (orange cloud)**.
   - Set **SSL/TLS → Overview** to **Full (strict)** and enable **Always Use HTTPS** + **Automatic HTTPS Rewrites**.
   - Production Caddy (`Caddyfile` + `docker-compose.yml`) terminates origin TLS using a free 15-year **Cloudflare Origin CA** wildcard certificate (`laszershow.com`, `*.laszershow.com`) stored on Lightsail at `/opt/laszershow/certs/origin.pem` and `/opt/laszershow/certs/origin.key` (`chmod 600` on `origin.key`). Local dev uses `Caddyfile.local` via `docker-compose.local.yml` so HTTP `:8080` works with no certificates.
2. **Edge caching for public arcade read APIs:**
   - Under **Caching → Cache Rules**, add a rule matching `URI Path starts with /laszercade/api/` AND `Request Method equals GET` → **Eligible for cache** → **Use cache-control header if present, bypass cache if not**.
   - `/accounts/` and `admin.laszershow.com` send `Cache-Control: private, no-store` via `PrivateNoStoreMiddleware` and are never cached at the edge.
3. **Zero Trust Access for `admin.laszershow.com`:**
   - Under **Zero Trust → Access → Applications → Add an application → Self-hosted**, protect `admin.laszershow.com` with an **Allow** policy restricted to owner email(s) via one-time email PIN (free up to 50 users).
4. **Inbound email (Cloudflare Email Routing):**
   - Managed automatically under **Cloudflare → Email → Email Routing** (keep all `MX`, `TXT`, and email `CNAME` records **DNS only / grey cloud**).
   - Owns the root `MX` records and root `TXT` SPF record (`include:_spf.mx.cloudflare.net`).
5. **Outbound email (Resend):**
   - Verified under **Resend → Domains → `laszershow.com`**.
   - Resend uses the `send.laszershow.com` subdomain for its bounce `MX` and `SPF` records plus a `DKIM` `TXT` record (`resend._domainkey`), so it does **not** conflict with Cloudflare Email Routing's root `MX` records.

### Rollback (Reverting to DNS-Only / Let's Encrypt)

If you ever need to pause Cloudflare Proxy (orange cloud → grey cloud):
1. Remove the `tls /etc/caddy/certs/origin.pem /etc/caddy/certs/origin.key` line from `Caddyfile` (browsers do not trust Cloudflare Origin CA directly without Cloudflare Proxy).
2. Switch `@`, `www`, and `admin` `A` records back to **DNS only (grey cloud)** and reload Caddy (`docker compose up -d caddy`) so Caddy automatically issues public Let's Encrypt certs again.

---

## GitHub Actions Secrets (Django Transactional Email)

Configured in **GitHub → Settings → Secrets and variables → Actions** and deployed to `/opt/laszershow/.env` by `.github/workflows/merge_into_main.yaml`:

| Secret | Value |
| --- | --- |
| `EMAIL_HOST` | `smtp.resend.com` |
| `EMAIL_PORT` | `587` |
| `EMAIL_USE_TLS` | `true` |
| `EMAIL_HOST_USER` | `resend` |
| `EMAIL_HOST_PASSWORD` | `<Resend API key>` |
| `DEFAULT_FROM_EMAIL` | `laszershow.com <noreply@laszershow.com>` |

### Verifying Live Delivery on Lightsail

```bash
ssh -i /path/to/lightsail.pem ubuntu@<STATIC_IP>
cd /opt/laszershow
docker compose exec web python manage.py send_test_email contact@laszershow.com
```

---

## Rotating the Resend API Key

If you ever revoke or rotate the Resend API key:
1. Update `EMAIL_HOST_PASSWORD` in **GitHub → Settings → Secrets and variables → Actions** and re-run **Deploy laszershow.com** (or merge a PR).
2. In the dedicated Gmail account (desktop web) → **Settings → Accounts and Import → Send mail as → `contact@laszershow.com` → edit info** → paste the new Resend API key as the SMTP password for `smtp.resend.com:587`.
