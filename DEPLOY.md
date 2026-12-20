# Deploying Nadi for free (AWS) - and keeping it hard to hack

Short version: one small EC2 instance, Nadi bound to localhost
behind Caddy, which gives free automatic HTTPS. Read the cost
section first - "free tier" changed in July 2025 and most
tutorials online describe a deal that no longer exists for new
accounts.

Nothing is literally hack-proof. The goal here is defence in
depth: every common attack class hits a specific mitigation,
and the residual risks are written down at the end instead of
pretended away.

## What "free" actually means on AWS right now

Checked December 2026. Terms change; verify in your own AWS
Billing console before relying on any number here.

- **New accounts (created on/after 15 July 2025):** no more
  12-month free EC2. You get $100 in credits at sign-up plus up
  to $100 more for onboarding activities. On the Free plan the
  account cannot bill you; it ends after 6 months or when the
  credits run out, whichever is first, unless you upgrade.
  EC2 usage draws down those credits. A t3.micro is roughly
  $7.59/month on demand, plus about $3.60/month for a public
  IPv4 address ($0.005/hour, billed since Feb 2024). So the
  credits cover this setup for the Free plan's 6 months with
  plenty to spare, but it is not free forever.
- **Legacy accounts (before 15 July 2025):** 750 hours/month of
  t2.micro/t3.micro for 12 months from sign-up, public IPv4
  included in that window. After month 12 it bills normally.
- **Always free, both account types:** Lambda (1M requests and
  400,000 GB-seconds per month) and DynamoDB (25 GB). API
  Gateway's free allowance is a 12-month legacy offer; a Lambda
  Function URL has no added cost.

### Why EC2 and not Lambda for Nadi

Lambda + Function URL + DynamoDB could run at $0 indefinitely
inside always-free limits, and it is the only genuinely
permanent free AWS path. But Nadi is stateful: a SQLite queue
file and a long-running dashboard. On Lambda that means
rewriting storage to DynamoDB and the dashboard to a function
handler. Doable, and listed as future work, but it is a
rewrite, not a deploy. EC2 runs the code as-is today.

Honest fallback outside AWS: Oracle Cloud's Always Free tier
still offers small ARM VMs with no expiry, which suit this app
well. Same steps below, different console.

## Step by step (EC2 + Caddy)

You need a domain name for HTTPS (any cheap registrar, or a
free subdomain service). Browsers will not trust a certificate
for a bare IP, and HSTS needs a domain.

1. **Billing alarm first.** AWS Console -> Billing -> Budgets
   -> create a $1 monthly budget with an email alert, and a
   second alert at $0.01 actual spend if you want to know the
   moment anything bills. Do this before launching anything.
2. **Launch the instance.** EC2 -> Launch instance. Ubuntu
   24.04 LTS, t3.micro (or t4g.micro, ARM, usually cheaper),
   8-16 GB gp3 disk. Create a key pair and keep the .pem file
   private - it is the only way in.
3. **Security group (the firewall).** Inbound rules, only:
   - 443/tcp from 0.0.0.0/0 (HTTPS)
   - 80/tcp from 0.0.0.0/0 (only so Caddy can prove domain
     ownership and redirect to HTTPS)
   - 22/tcp from *your IP only* (My IP), never 0.0.0.0/0
   Nothing else. In particular, port 8000 must NOT be open -
   Nadi binds localhost and only Caddy talks to it.
4. **Point DNS** at the instance: an A record for
   nadi.yourdomain -> the instance public IP. An Elastic IP
   keeps the address stable across restarts; note it bills
   hourly while attached on new accounts (it is the public
   IPv4 charge above), so it is not extra, just predictable.
5. **Install and copy the app:**
   ```bash
   ssh -i key.pem ubuntu@<instance-ip>
   sudo apt update && sudo apt install -y python3 caddy unattended-upgrades
   sudo useradd --system --home /var/lib/nadi nadi
   sudo mkdir -p /opt/nadi /var/lib/nadi
   # copy this repo to /opt/nadi (git clone or scp), then:
   sudo chown -R nadi:nadi /var/lib/nadi
   ```
6. **systemd service:** copy `deploy/nadi.service` to
   `/etc/systemd/system/nadi.service`, set a real
   `NADI_DASHBOARD_PASSWORD` in it (the dashboard shows patient
   names - it must never be public without a password), then
   `sudo chmod 600` the unit file and
   `sudo systemctl enable --now nadi`.
7. **Caddy:** copy `deploy/Caddyfile` to `/etc/caddy/Caddyfile`,
   replace the domain, `sudo systemctl reload caddy`. Caddy
   fetches a free Let's Encrypt certificate, redirects HTTP to
   HTTPS, and renews the cert forever on its own. (Prefer
   nginx? `deploy/nginx.conf` + certbot does the same job.)
8. **Verify:** open https://nadi.yourdomain - padlock, login
   prompt, queue page. Check http:// redirects to https://.
   `curl -I https://nadi.yourdomain/healthz` should show the
   security headers. Try reaching port 8000 from outside; it
   must time out.
9. **Automatic updates:** `sudo dpkg-reconfigure -plow unattended-upgrades`
   so security patches install themselves.
10. **Backups:** the whole state is one file. Nightly cron:
    ```bash
    sqlite3 /var/lib/nadi/nadi.db ".backup /var/lib/nadi/backup-$(date +%F).db"
    ```
    Copy backups off the instance (S3 if you have allowance,
    or scp them home). Test a restore once.
11. **Logs/monitoring:** `journalctl -u nadi` and
    `journalctl -u caddy`. The `/healthz` endpoint exists for
    uptime checks; it returns no patient data.

## Security checklist

| Attack | Mitigation |
|---|---|
| SSL stripping / TLS downgrade (the viral "HTTPS cracking" class) | HTTPS everywhere via Caddy + Let's Encrypt, HTTP only redirects, HSTS header (app and proxy), TLS 1.2+ only. A downgrade attacker has no plain-HTTP version to strip to after the first visit. |
| Certificate / MITM tricks | Real CA certificate with auto-renewal; no self-signed certs, no `--insecure` anywhere. |
| Request smuggling | App rejects duplicate Content-Length and Content-Length + Transfer-Encoding together, caps request line and body size; proxy enforces its own body/header limits and timeouts. |
| Slowloris / connection floods | 10s socket timeout, capped concurrent connections (32), rate limits per IP (120/min reads, 30/min writes), proxy timeouts. |
| XSS | Every patient-supplied string is HTML-escaped before rendering; strict Content-Security-Policy (`default-src 'none'`), nosniff. Tested. |
| SQL injection | Parameterised queries everywhere, no string-built SQL. Tested with a DROP TABLE name. |
| CSRF | Per-server random token required on every POST form, compared in constant time. Tested. |
| Clickjacking | `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'`. |
| MIME sniffing | `X-Content-Type-Options: nosniff`, explicit content types. |
| Brute force / abuse | Optional dashboard password (constant-time compare), per-IP rate limits, SSH restricted to your IP, key-only login. |
| Open ports / direct app access | App binds 127.0.0.1 only; security group opens 80/443 and your-IP SSH, nothing else. |
| Patient data leaking via cache/referrer | `Cache-Control: no-store`, `Referrer-Policy: no-referrer` on every response. |
| Oversized / malformed input | 16 KB body cap, name/text length caps, control characters stripped, form field count capped, bad UTF-8 rejected. |
| Server fingerprinting | No version banners; plain error bodies. |
| Compromised app process | Runs as unprivileged `nadi` user under systemd sandboxing (NoNewPrivileges, ProtectSystem, only its db dir writable). |

Environment switches the app reads: `NADI_HOST` (default
127.0.0.1), `NADI_PORT` (8000), `NADI_DASHBOARD_PASSWORD`,
`NADI_TRUST_PROXY=1` (only when a proxy you control is the
only way in - it makes the app trust X-Forwarded-For/Proto),
`NADI_HTTPS=1` (send HSTS).

## Costs, plainly

- Free plan credits ($100-$200) cover a t3.micro + public IPv4
  (about $11/month combined) for the 6-month Free plan.
- Legacy accounts: free for 12 months within 750 hrs/month.
- After that: roughly $11/month, or move to the Oracle
  Always Free VM, or do the Lambda/DynamoDB rewrite for a
  permanent $0 AWS setup.
- The domain is the one thing that is never free on AWS;
  budget a few hundred rupees a year, or use a free subdomain.
- Surprise-bill traps: leaving extra instances/volumes
  running, data transfer out beyond the monthly allowance,
  and the public IPv4 charge. The $1 budget alarm catches all
  of these early.

## Residual risks (honest list)

- The dashboard password is a single shared secret, not user
  accounts. Fine for one clinic, not for a hospital network.
- Rate limiting is per-IP in memory; a distributed flood is
  the proxy/AWS layer's problem (add AWS WAF or Cloudflare in
  front if this ever gets real traffic - both have free tiers,
  WAF itself is not free).
- stdlib `http.server` is not a hardened production server.
  Behind Caddy on localhost, with the limits above, the risk
  is acceptable for this scale; it would not be for a public
  high-traffic service.
- Patient data sits in a SQLite file on one disk. Backups and
  disk encryption (EBS encryption is one checkbox at launch -
  tick it) are on you.
- No audit log of who marked a patient seen. If that matters,
  that is the next feature, not a config change.
