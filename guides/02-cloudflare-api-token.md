# 2. Cloudflare API token

The agent can create tunnels, DNS records and Access apps — but only with a token **you** create in
the browser. This is a one-time step; the token is a secret and never goes into chat or git.

## 1. What the token needs

Create a **custom token** (not the Global API Key) with exactly these permissions:

| Scope | Permission | Why |
| --- | --- | --- |
| Account · Cloudflare Tunnel | **Edit** | create/configure tunnels, read connector status |
| Account · Access: Apps and Policies | **Edit** | Access applications and policies |
| Account · Access: Organizations, Identity Providers, and Groups | **Edit** *(optional)* | Google/OTP login methods; needed only if the agent configures IdPs |
| Zone · DNS | **Edit** | CNAME records for hostnames |
| Zone · Zone | **Read** | resolve the account id from the zone |

Do **not** add `Account Settings`, billing or Workers scopes. Least privilege is the point.

## 2. Create it

1. Dashboard → **My Profile** (top-right avatar) → **API Tokens** → **Create Token**.
2. Choose **Create Custom Token**.
3. Name: `personal-cloud-agent`.
4. Permissions: add the five rows above. For **Zone** rows, set *Zone Resources* to
   **Include → Specific zone → example.com** (not “All zones” unless you really need it).
5. TTL: leave “No expiry” or set 1 year; rotating later means repeating this guide.
6. **Continue → Create token** → copy the value **once**. It is shown only now.

## 3. Store it safely

On the machine that runs the agent:

```bash
read -s CF_TOKEN
echo "CLOUDFLARE_API_TOKEN=$CF_TOKEN" >> ~/.hermes/.env
unset CF_TOKEN
chmod 600 ~/.hermes/.env
```

Rules:

- never paste the token into Telegram, a GitHub issue or a commit;
- never put it in `apps.properties` or a plist;
- if it leaks, **Roll** it in the dashboard and update `.env`.

## 4. Verify it works

```bash
set -a; . ~/.hermes/.env; set +a
curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  https://api.cloudflare.com/client/v4/user/tokens/verify | jq .result.status
# "active"

curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  https://api.cloudflare.com/client/v4/zones | jq -r '.result[].name'
# your domain, and nothing you did not expect
```

Resolve the account id from the zone (the token intentionally cannot list `/accounts`):

```bash
ZONE_ID=$(curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones?name=example.com" | jq -r '.result[0].id')
curl -s -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID" | jq -r '.result.account.id'
```

## 5. What “good” looks like

- `/user/tokens/verify` → `active`
- `/zones` lists only your domain
- tunnel endpoints answer (no `1010 auth.forbidden`)

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `1010 auth.forbidden` | missing scope | add the exact permission; create a new token (scopes cannot be edited) |
| `/accounts` returns 403 | token has no Account:Read | expected — read the account id from the zone |
| Tunnel create fails with “account not found” | token restricted to another account | put the right account id in the request |
| 2FA prompt loops | browser session / clock | use a fresh private window, check system time |

Next: [3. Google OAuth for Access](03-google-oauth-for-access.md) — optional, nicer logins.
