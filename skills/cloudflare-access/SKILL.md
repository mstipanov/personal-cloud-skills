---
name: cloudflare-access
description: Use when a hostname needs a login in front.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [cloudflare, access, zero-trust, oauth, google, otp]
---

# Cloudflare Access in front of a hostname

Put a login in front of `https://app.example.com`: an Access application with an allow policy for
the owner's email, optionally Google OAuth and a one-time PIN fallback, plus bypass rules for the
few paths that must stay public.

## When to use

- A tunneled service is up but should not be open to the internet.
- An Android client or script must reach one path without a browser session (`/apk/*`, `/version`).

## Inputs

- Hostname and its tunnel (from `cloudflare-tunnel`).
- Owner email (the only identity that needs access).
- Public paths, if any.

## Steps

1. **Create the Zero Trust organization once.** Dashboard → **Zero Trust**. Pick a team name — this
   becomes `<team>.cloudflareaccess.com`. All later `curl` checks point there.

2. **Create the application and its policy in one go:** Access → Applications → *Add an
   application* → **Self-hosted**:
   - Application name: `app`
   - Session duration: 24 h for sensitive things, 730 h for home dashboards
   - Policy: **Allow**, Include → **Emails** → `owner@example.com`
   - Save.

   An application **without** a policy is open, not closed — never leave the gap.

3. **(Optional) Google login.** Google Cloud Console → OAuth consent screen (External, add yourself
   as a test user) → Credentials → Create OAuth client → **Web application**, redirect URI:

   ```
   https://<team>.cloudflareaccess.com/cdn-cgi/access/callback
   ```

   Then Zero Trust → Settings → Authentication → Login methods → **Add new → Google**, paste the
   client ID and secret. Keep **One-time PIN** enabled as the fallback.

4. **Bypass the public paths** (APK feed etc.). Either add a second Access application whose domain
   is `app.example.com/apk/*` (and another for `/version`) with a **bypass** policy for everyone, or
   route those paths with a separate ingress rule that has no `originRequest.access`. Both must be
   reflected in the tunnel's `audTag` list if origin validation is on.

5. **Verify from the outside:**

   ```bash
   curl -sI https://app.example.com | head -3
   # 302 to https://<team>.cloudflareaccess.com/cdn-cgi/access/login/...

   curl -s https://app.example.com/apk/App-1.0.apk -o /dev/null -w '%{http_code}\n'
   # 200 for a bypassed path
   ```

## Pitfalls

- **`deleted_client` on the Google page** means the OAuth client was removed or the redirect URI is
  wrong — existing sessions keep working, so only fresh logins fail. Fix the IdP; the PIN path gets
  you back in.
- **403 with an empty body** (no login page) is cloudflared rejecting the request: an ingress rule
  still has `originRequest.access {required: true}` while the Access policy says bypass.
- **A bypass policy alone is not enough** if the ingress rule validates the JWT; remove the
  `originRequest` block for that path or add its AUD.
- **Adding a second account** (family, tester): add their email to the *allow* policy; do not share
  your session. If they sign in with the wrong Google account they see “does not have access” —
  that is the policy email, not a broken IdP.

## Done when

Unauthenticated `curl` returns a 302 to the Access login, the owner can sign in, and every declared
public path returns 200 without a session.
