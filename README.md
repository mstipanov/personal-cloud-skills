# personal-cloud-skills

A small bundle of [Hermes](https://hermes-agent.nousresearch.com) skills that let an agent build a
private “personal cloud” on a laptop: Cloudflare Tunnel + Access in front of local services, a
systemd/launchd-managed web app, and a self-hosted APK distribution feed for Android apps.

They are the companion to the guide **“How to build your own personal cloud — from a laptop to an
Android phone”** and are written to be executed by an agent, not read as prose: each skill has
inputs, ordered steps, a verification command and the pitfalls that actually bite.

**Read the guide online:** https://mstipanov.github.io/personal-cloud-skills/

## What's inside

| skill | purpose |
| --- | --- |
| `personal-cloud-bootstrap` | installs git, Python, Node, jq and `cloudflared` on macOS/Linux/WSL |
| `cloudflare-bootstrap` | token in → tunnel, ingress, DNS, Access app, connector and verification |
| `cloudflare-tunnel` | creates a tunnel, ingress rules and DNS for `app.example.com` |
| `cloudflare-access` | puts an Access app + policy in front (email, Google, OTP, bypass paths) |
| `web-service-hosting` | runs an app on `127.0.0.1:PORT` under launchd / systemd / Task Scheduler |
| `hangar-android` | serves Android APKs with [Hangar](https://github.com/mstipanov/Hangar) |
| `hermes-assistant` | builds the Android client and connects it to a gateway |
| `backup-and-health` | schedules backups and health checks that actually alert |

## Human-only guides

Some steps need a browser and 2FA; these guides walk you through them once:

- [Cloudflare account and domain](guides/01-cloudflare-account-and-domain.md)
- [Cloudflare API token](guides/02-cloudflare-api-token.md)
- [Google OAuth for Access](guides/03-google-oauth-for-access.md)
- [Manual install (macOS/Linux/Windows)](guides/manual-install.md)
- [Cloudflare by hand (tunnel, ingress, DNS, Access)](guides/cloudflare-by-hand.md)
- [Web service templates (launchd/systemd/NSSM)](guides/web-service-templates.md)
- [Android build & distribution templates](guides/android-build-templates.md)

## Site

`docs/` is a GitHub Pages site built from the Markdown in `docs/src/`:

```bash
python3 build_docs.py     # requires: pip install markdown
```

On Marko's machine the sources live in `~/library/articles/`; `sync_docs.py` copies them into
`docs/src/` and rebuilds in one step:

```bash
python3 sync_docs.py            # sync + build
python3 sync_docs.py --no-build # only copy
python3 sync_docs.py --publish  # sync + build + commit/push (GitHub Pages)
```

The article is `docs/index.html`; the manual pages are `manual-install.html`,
`manual-cloudflare.html`, `manual-web-service.html` and `manual-android.html`.

## Install

```bash
git clone https://github.com/mstipanov/personal-cloud-skills.git /tmp/pcs
mkdir -p ~/.hermes/skills
cp -R /tmp/pcs/skills/* ~/.hermes/skills/
hermes skills list      # verify they are installed and enabled
```

Then start a session and ask: *“set up my personal cloud”*.

## What the agent cannot do for you

- Cloudflare, Google and Telegram logins / 2FA — you approve them in a browser.
- Your `sudo` password — you type it when asked.
- OAuth consent screens in Google Cloud.
- Secrets: they belong in `.env` or `chmod 600` files, never in chat or git.

## Design rules

- Everything listens on `127.0.0.1`; the tunnel is the only door.
- Access is on by default; only `/apk/*`, `/version`, share links and health checks are public.
- Services are supervised (launchd / systemd / Task Scheduler), never bare terminals.
- Every step ends with a verification command; an unverified step is not done.

## License

MIT — see [LICENSE](LICENSE).
