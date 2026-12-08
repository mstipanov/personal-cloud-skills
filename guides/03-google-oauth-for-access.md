# 3. Google OAuth for Cloudflare Access

Optional, but it turns the Access login from “check your email for a PIN” into one click with your
Google account. You do this in two browsers tabs: Google Cloud and Cloudflare Zero Trust.

**Prerequisite:** a Cloudflare Zero Trust team name (guide 1) and at least one Access application.

## 1. Google Cloud: project and consent screen

1. <https://console.cloud.google.com> → project selector → **New project** → name it
   `cloudflare-access` → Create.
2. **APIs & Services → OAuth consent screen**:
   - User type: **External** (Workspace users can choose Internal, but External works for everyone).
   - App name: `Cloudflare Access`; support email: yours; developer contact: yours.
   - Scopes: leave default (no scopes needed for login).
   - **Test users**: add your own Gmail address while the app is in *Testing*.
3. Save. You can stay in *Testing* forever for personal use — only the listed test users can log in,
   which is exactly what a personal cloud wants.

## 2. Google Cloud: OAuth client

1. **APIs & Services → Credentials → Create credentials → OAuth client ID**.
2. Application type: **Web application**.
3. Name: `Cloudflare Access`.
4. **Authorized redirect URIs** — add exactly:

   ```
   https://<team>.cloudflareaccess.com/cdn-cgi/access/callback
   ```

   `<team>` is the name from guide 1. No trailing slash, no `www`, scheme must be `https`.
5. Create → copy **Client ID** and **Client secret**.

## 3. Cloudflare Zero Trust: add the login method

1. Zero Trust → **Settings → Authentication → Login methods → Add new**.
2. Choose **Google**, paste the Client ID and Client secret, save.
3. Open your Access application → **Authentication** (or edit the app) and make sure **Google** is
   allowed. Leave **One-time PIN** enabled too — it is the fallback when Google breaks.
4. Optional: pin Google with `auto_redirect_to_identity` so users skip the chooser. Do this only if
   the Google client is stable; otherwise keep both methods visible.

## 4. Verify in the browser, not with curl

1. Open the application in a private window: `https://app.example.com`.
2. You should see **“Sign in with Google”**.
3. Click it; after consent you land back on the app.
4. If it fails, read the error **in the page**, not the status code:

| Error | Meaning | Fix |
| --- | --- | --- |
| `deleted_client` / “OAuth client was deleted” | client removed or wrong project | create a new client, update the IdP |
| `redirect_uri_mismatch` | URI differs by a character | copy the exact callback URL from Cloudflare into Google |
| “Access blocked: app not verified” | app in Testing, user not a test user | add the Gmail address to Test users |
| Login page shows only email PIN | Google IdP not allowed on the app | enable Google in the app's authentication settings |

## 5. When Google breaks

Existing Access sessions keep working for up to their session duration, so a broken IdP looks like
“only new logins fail”. Keep **One-time PIN** enabled: you can always sign in with an emailed code,
then repair the Google client.

## Notes

- The client secret is a secret: store it only in Cloudflare's IdP settings, never in `.env`, git or
  chat.
- Rotating the Google client means creating a new one and updating the IdP; old sessions survive.
- If the whole team uses Google Workspace, Internal user type + domain restriction is tighter.
