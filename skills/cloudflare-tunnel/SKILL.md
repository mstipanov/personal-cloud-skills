---
name: cloudflare-tunnel
description: Use when exposing a local service via Cloudflare.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [cloudflare, tunnel, dns, cloudflared, publishing]
---

# Cloudflare Tunnel for a local service

Publish `https://app.example.com` for a service listening on `127.0.0.1:PORT` — without opening a
router port. The tunnel is the only door; Access (next skill) is the lock. A hostname is not published until an
Access app exists for it — only paths that must be public (APK feed, webhooks, share links) get a
bypass, and that list is explicit.

## When to use

- A web app runs locally and must be reachable from a phone or another network.
- A new hostname is needed under a domain already on Cloudflare.
- Not for throwaway `*.trycloudflare.com` demos.

## Inputs

- Domain on Cloudflare (nameservers already moved).
- Hostname (`app.example.com`) and the local port.
- Where the connector runs: **same machine as the service** (then `127.0.0.1:PORT` is correct) or
  another machine on the LAN (then use its LAN IP).
- Either dashboard access, or an API token with **Account · Cloudflare Tunnel · Edit** and
  **Zone · DNS · Edit**.

## Steps — dashboard-managed (simplest, recommended for beginners)

1. Zero Trust dashboard → **Networks → Tunnels → Create a tunnel** → *Cloudflared* → name it
   (e.g. `laptop`).
2. Choose the OS and run the install command it shows. It installs the connector as a service:
   - macOS: `sudo cloudflared service install <token>`
   - Linux: `sudo cloudflared service install <token>` (systemd unit created)
   - Windows: `cloudflared.exe service install <token>`
3. **Public Hostnames → Add**: subdomain `app`, domain `example.com`, service
   `http://127.0.0.1:PORT` (or `http://LAN-IP:PORT` if the connector is not on the app's machine).
   DNS is created automatically.
4. Verify from outside: `curl -sI https://app.example.com` — a status (or an Access 302) means the
   tunnel reaches the origin.

## Steps — CLI / local config

```bash
cloudflared tunnel login
cloudflared tunnel create laptop
cloudflared tunnel list          # copy the UUID
```

`~/.cloudflared/config.yml`:

```yaml
tunnel: laptop
credentials-file: /Users/YOU/.cloudflared/<UUID>.json
ingress:
  - hostname: app.example.com
    service: http://127.0.0.1:8100
  - service: http_status:404
```

```bash
cloudflared tunnel route dns laptop app.example.com
cloudflared tunnel run laptop          # test in the foreground
sudo cloudflared service install       # then run it as a service
```

## Verify

```bash
cloudflared tunnel info laptop          # connector(s) connected
curl -s http://127.0.0.1:8100/health    # origin is alive
curl -sI https://app.example.com        # 200 / 302 / 403 — not 502/530
```

- **502/530** = connector down or wrong `service` URL/port.
- **403 without a login page** = the origin requires an Access JWT but the request has none (see
  `cloudflare-access`); usually a path rule ordering problem.

## Pitfalls

- **A remotely-managed tunnel ignores `config.yml`.** If the tunnel was created in the dashboard,
  ingress lives there; editing the local file does nothing.
- **`PUT /configurations` replaces the whole config.** When using the API: GET, edit in memory,
  PUT everything back, keep the `http_status:404` catch-all last.
- **Rules are first-match.** Specific path rules (e.g. public `/apk/*`) go *above* the hostname rule.
- **Connector location decides the origin address.** On the same machine use `127.0.0.1`; from
  another machine use the LAN IP — `localhost` there fails with 502.
- **Never expose a port-forward instead.** If the workload needs raw TCP/UDP the tunnel cannot carry,
  say so and pick a private overlay; do not silently open the router.

## Done when

`curl` to the public hostname reaches the service (or its Access login), and `cloudflared tunnel
info` shows a connected connector.
