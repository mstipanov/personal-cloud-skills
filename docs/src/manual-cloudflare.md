# Cloudflare by hand

The manual version of what the `cloudflare-bootstrap` skill does: every click and command, in order.
Use it when you want to see each step, when the agent is not available, or when something failed and
you need to compare.

**Before you start:** the domain must be an active Cloudflare zone (nameservers moved) and you need
a scoped API token if you plan to use the API instead of the dashboard — see
[account and domain](https://github.com/mstipanov/personal-cloud-skills/blob/main/guides/01-cloudflare-account-and-domain.md)
and [API token](https://github.com/mstipanov/personal-cloud-skills/blob/main/guides/02-cloudflare-api-token.md).
`cloudflared` must be installed (see the manual install page).

## 1. Tunnel

### Dashboard-managed (recommended for a first setup)

1. Zero Trust → **Networks → Tunnels → Create a tunnel** → *Cloudflared* → name it `laptop`.
2. Pick the OS and run the install command it shows. It installs the connector as a service:

   ```bash
   # macOS / Linux (the token is printed in the dashboard)
   sudo cloudflared service install <token>

   # Windows
   cloudflared.exe service install <token>
   ```

3. Still in the tunnel → **Public Hostnames → Add**: subdomain `app`, domain `example.com`, service
   `http://127.0.0.1:PORT` (or `http://LAN-IP:PORT` when the connector runs on another machine).
   Cloudflare creates the DNS record for you.
4. Verify: `curl -sI https://app.example.com` → any status means the tunnel reached the origin.

With this path you do **not** edit ingress files: the public hostnames you add in the dashboard
*are* the ingress.

### CLI / locally-managed tunnel

```bash
cloudflared tunnel login
cloudflared tunnel create laptop
cloudflared tunnel list        # copy the UUID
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
cloudflared tunnel route dns laptop app.example.com   # creates the CNAME
cloudflared tunnel run laptop                          # foreground test
sudo cloudflared service install                       # run it as a service
```

On macOS the service install creates a LaunchAgent; check it with
`launchctl print gui/$(id -u)/com.cloudflare.cloudflared`. On Linux it is a systemd unit:
`systemctl status cloudflared`.

## 2. Ingress rules (API / remote-managed tunnels)

A remotely-managed tunnel keeps its ingress in the API. Rules are evaluated **top to bottom**, and
the last one must be `http_status:404`:

```yaml
ingress:
  - hostname: notes.example.com
    service: http://127.0.0.1:8091
  - hostname: things.example.com
    service: http://127.0.0.1:8099
  - service: http_status:404
```

If you use the API, **PUT replaces the whole configuration** — GET it, edit it, send everything back:

```bash
curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/cfd_tunnel/$TUNNEL/configurations" \
  | jq '.result.config' > /tmp/cf.json
# edit /tmp/cf.json, then:
jq '{config: .}' /tmp/cf.json > /tmp/cf-put.json
curl -s -X PUT -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  -H 'Content-Type: application/json' --data @/tmp/cf-put.json \
  "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/cfd_tunnel/$TUNNEL/configurations"
```

Path-specific rules (a public `/apk/*`, `/version`, `/health`) go **above** the hostname rule and
carry no `originRequest.access`.

## 3. DNS

Dashboard → **DNS → Add record**:

- Type: `CNAME`
- Name: `app` (or `@` for the apex)
- Target: `<tunnel-UUID>.cfargotunnel.com`
- Proxy: **Proxied** (orange cloud)

Or with the CLI: `cloudflared tunnel route dns laptop app.example.com` (locally-managed tunnel), or
`POST /zones/$ZONE_ID/dns_records` with the same fields when using the API.

## 4. Access (who may enter)

Zero Trust → **Access → Applications → Add an application → Self-hosted**:

- Domain: `app.example.com`
- Session duration: 24 h for sensitive services, 730 h for a home dashboard
- Policy: **Allow**, Include → **Emails** → your email
- Save.

**An application without a policy is open.** Create the app and the policy in one pass, then verify:

```bash
curl -sI https://app.example.com | head -3
# 302 to https://<team>.cloudflareaccess.com/cdn-cgi/access/login/...
```

Public paths (APK feed): create a second app whose domain is `app.example.com/apk/*` with a
**bypass** policy for everyone; do the same for `/version`. Keep the main app on the hostname.

For services you only reach from your own computer you can skip Access entirely and keep them on
`127.0.0.1`.

## 5. Google OAuth (optional)

Access can log you in with your Google account instead of emailing a PIN:

1. Google Cloud Console → OAuth consent screen: **External**, add yourself as a test user.
2. Credentials → Create OAuth client → **Web application**; redirect URI exactly
   `https://<team>.cloudflareaccess.com/cdn-cgi/access/callback`.
3. Copy client ID/secret → Zero Trust → Settings → Authentication → Login methods → **Add new →
   Google**.
4. Keep **One-time PIN** enabled as a fallback; a deleted Google client only breaks *new* logins.
5. Optionally pin Google per application with `allowed_idps: ["<google-idp-id>"]` and
   `auto_redirect_to_identity: true`.

## 6. Defense in depth (recommended)

Add JWT validation to the hostname's ingress rule so cloudflared rejects unauthenticated requests
before the app:

```json
"originRequest": {
  "access": {
    "teamName": "<team>",
    "audTag": ["<main app AUD>", "<public app AUD>"],
    "required": true
  }
}
```

Include **every** Access app bound to that hostname in `audTag`; a missing AUD blocks the public
paths.

## Verify the whole chain

```bash
curl -s http://127.0.0.1:PORT/health          # origin
cloudflared tunnel info laptop                 # connector connected
curl -sI https://app.example.com | head -3      # Access 302 (or 200 for a public path)
curl -s https://app.example.com/apk/App-1.0.apk -o /dev/null -w '%{http_code}\n'  # 200 if public
```

| Symptom | Likely cause |
| --- | --- |
| 502 / 530 | connector down, or wrong service URL/port |
| 403, empty body, no login page | `originRequest.access` still required while the policy says bypass |
| 302 loop / “does not have access” | policy email mismatch, or wrong Google account |
| `deleted_client` | Google OAuth client removed; sign in with the PIN and repair the IdP |
