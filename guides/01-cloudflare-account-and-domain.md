# 1. Cloudflare account and domain

Do this once, before any tunnel. It is the only part of the setup that cannot be automated: the
registrar and Cloudflare both require a human in a browser, with 2FA.

**Time:** 15 minutes + DNS propagation (usually under an hour).

## 1. Create the account

1. Go to <https://dash.cloudflare.com/sign-up> and sign up with your email.
2. Enable **2FA** immediately (My Profile → Authentication → Two-Factor Authentication). Everything
   else in this guide assumes the account is protected.
3. Pick the **Free** plan; Tunnel and Access (up to 50 users) are included.

## 2. Add your domain

1. Dashboard → **Add a site** → enter the apex domain (`example.com`) → Free plan.
2. Cloudflare scans existing DNS records. Review them; keep what you need (mail, website), delete
   what you do not.
3. Cloudflare shows **two nameservers** (e.g. `ada.ns.cloudflare.com`, `bob.ns.cloudflare.com`).

## 3. Move the nameservers at your registrar

1. Log in where you bought the domain (Namecheap, Porkbun, Registar.hr, …).
2. Find **Nameservers** / **DNS servers** and replace the registrar's defaults with the two
   Cloudflare nameservers.
3. Save. Some registrars take a few minutes, `.hr` domains can take a few hours.

## 4. Wait for “Active”

Dashboard → your domain → **Overview**. Status goes **Pending → Active** once Cloudflare sees the
new nameservers. Do not create tunnels before this — DNS records will not resolve.

Verify from a terminal:

```bash
dig +short NS example.com
# expected: ada.ns.cloudflare.com. bob.ns.cloudflare.com.
```

## 5. Turn on Zero Trust (needed later for Access)

1. Dashboard → **Zero Trust** (left sidebar).
2. Choose a **team name** — this becomes `<team>.cloudflareaccess.com` and is used in every Access
   redirect URI and in the API. Pick something short and permanent (`acme`, not `test123`).
3. Select the Free plan (50 users).

## Done when

- Domain status is **Active**.
- `dig NS` returns Cloudflare nameservers.
- Zero Trust has a team name and shows the dashboard.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Still “Pending” after a day | registrar did not save, or wrong nameservers | re-check at the registrar; some TLDs need 24 h |
| `dig NS` shows old servers | resolver cache | `dig @1.1.1.1 NS example.com` and wait |
| Zero Trust asks for a plan | org creation incomplete | finish onboarding; Free covers 50 users |
| Domain already on another Cloudflare account | domain is claimed | remove it there first, or use that account |

Next: [2. Cloudflare API token](02-cloudflare-api-token.md).
