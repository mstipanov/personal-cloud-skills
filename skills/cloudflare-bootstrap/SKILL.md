---
name: cloudflare-bootstrap
description: Use when a domain and API token exist and a hostname must go live.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [cloudflare, tunnel, dns, access, api, bootstrap]
---

# Cloudflare bootstrap: token in, hostname live

The one-shot flow behind “I bought a domain, made an account and an API token — set it up”: create
the tunnel, its ingress, the DNS record and the Access application for one hostname, then verify it.

This skill orchestrates; the details and failure modes live in `cloudflare-tunnel` and
`cloudflare-access`.

**Private by default.** Every new hostname gets an Access application with an allow policy for the
owner. Public paths (`/apk/*`, `/version`, `/health`, webhooks, share links) are the exception and
must be listed explicitly; a hostname with no Access app is a mistake, not a shortcut.

## When to use

- The user has a domain on Cloudflare and a token in `CLOUDFLARE_API_TOKEN`.
- A local service already answers on `127.0.0.1:PORT` (if not, run `web-service-hosting` first).
- The user says “set up app.example.com” / “publish this”.

## Inputs (ask once, then proceed)

1. Hostname (`app.example.com`) and the local port.
2. Owner email for Access — reuse the email from an existing policy in the zone; ask only if there
   is none.
3. Whether any path must be public (`/apk/*`, `/version`, `/health`, share links) — default: none.
4. Connector location: this machine (`127.0.0.1`) or another (`LAN IP`).

## Preflight — do not skip

```bash
set -a; . ~/.hermes/.env; set +a

curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  https://api.cloudflare.com/client/v4/user/tokens/verify | jq -r '.result.status'   # active

ZONE_ID=$(curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones?name=example.com" | jq -r '.result[0].id')
ACCOUNT_ID=$(curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID" | jq -r '.result.account.id')
```

- Token inactive / `1010` → stop; the user must create a token with the scopes in guide 02.
- No zone → the domain is not on this Cloudflare account (or nameservers not active yet).
- `ACCOUNT_ID` empty → read it from the zone (never from `/accounts`, the token may lack that scope).

## Steps

1. **Tunnel** (remote-managed, so ingress lives in the API):

   ```bash
   TUNNEL=$(curl -s -X POST -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
     -H 'Content-Type: application/json' \
     "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/cfd_tunnel" \
     -d '{"name":"laptop","config_src":"cloudflare"}' | jq -r '.result.id')
   ```

   If a tunnel with that name exists, reuse it (`GET /accounts/$ACCOUNT_ID/cfd_tunnel?name=laptop`).

2. **Ingress** — GET the current config, insert the hostname rule **before** the `http_status:404`
   catch-all, PUT the whole thing back:

   ```bash
   curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
     "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/cfd_tunnel/$TUNNEL/configurations" \
     | jq '.result.config' > /tmp/cf-config.json
   # edit ingress in /tmp/cf-config.json: add {"hostname":"app.example.com","service":"http://127.0.0.1:PORT"}
   jq '{config: .}' /tmp/cf-config.json > /tmp/cf-put.json
   curl -s -X PUT -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
     -H 'Content-Type: application/json' --data @/tmp/cf-put.json \
     "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/cfd_tunnel/$TUNNEL/configurations"
   ```

   Public paths get their **own rule above** the hostname rule, without `originRequest.access`.

3. **DNS**:

   ```bash
   curl -s -X POST -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
     -H 'Content-Type: application/json' \
     "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
     -d "{\"type\":\"CNAME\",\"name\":\"app\",\"content\":\"$TUNNEL.cfargotunnel.com\",\"proxied\":true}"
   ```

4. **Access application + policy in one call** (an app without a policy is open):

   ```bash
   curl -s -X POST -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
     -H 'Content-Type: application/json' \
     "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/access/apps" \
     -d '{"name":"app","domain":"app.example.com","type":"self_hosted",
          "session_duration":"720h",
          "policies":[{"name":"owner","decision":"allow",
                       "include":[{"email":{"email":"owner@example.com"}}]}]}'
   ```

   Save `result.id` and `result.aud`. Public paths: a second app whose domain is
   `app.example.com/apk/*` (and another for `/version`) with `decision: bypass`, then add its AUD to
   the ingress rule's `audTag` list.

5. **Connector** — the tunnel needs a running connector on the machine that can reach the origin:

   ```bash
   TOKEN=$(curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
     "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/cfd_tunnel/$TUNNEL/token" | jq -r '.result')
   # on that machine:
   sudo cloudflared service install "$TOKEN"
   ```

   Verify: `cloudflared tunnel info <name-or-id>` shows a connected connector.

6. **Verify end to end:**

   ```bash
   curl -s http://127.0.0.1:PORT/health          # origin alive
   curl -sI https://app.example.com | head -3     # 302 to <team>.cloudflareaccess.com
   curl -s https://app.example.com/health -o /dev/null -w '%{http_code}\n'   # if public
   ```

## Pitfalls

- **`PUT /configurations` replaces everything.** Always GET first and send all rules back; dropping
  another hostname's rule takes that site down.
- **The last rule must be `http_status:404`.** Anything after it is dead.
- **An Access app with no policy is public.** Send the policy inside the same POST.
- **`/accounts` may 403** while the token works for tunnels/DNS — resolve the account id from the
  zone instead.
- **The connector decides the origin address**: same machine → `127.0.0.1`, another machine → LAN IP.
- **A bypass policy alone isn't enough** if the ingress rule still has `originRequest.access` with
  `required: true`; remove that block for the public rule or include its AUD.
- **Do not open router ports as a fallback.** If the protocol cannot go through the tunnel, stop and
  report why; do not silently port-forward.

## Done when

`/version`-style public endpoints answer without a session, the page returns a 302 to Access, and a
connector is connected.
