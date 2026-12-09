# How to build your own personal cloud — from a laptop to an Android phone

This is a guide to the system I use every day: one laptop that is both my development machine and a
small personal server, a Hermes agent living on it and answering over Telegram, a handful of web
services behind a Cloudflare Tunnel (no open ports), and Android apps that distribute themselves
through their own download page. Everything is private by default; only what you explicitly open
is public.

The goal is not “copy my settings” but “understand each layer and assemble your own”. When something
breaks, almost every problem is diagnosed with three things: is the port listening, does `curl` to
`127.0.0.1:PORT` answer, and what does the service log say (`~/Library/Logs` on macOS,
`journalctl -u <service>` on Linux, the Task Scheduler history on Windows).

---

## Start here

1. Install Hermes, connect Telegram, send your first message.
2. Add a domain to Cloudflare, create a tunnel, publish one “hello” service behind Access.
3. Build your first APK and bring up the APK server; install it on the phone.
4. Only then add the optional pieces at the end of this guide (opencode, Hermes Assistant) — each by
   the same pattern.

Once the system stands, the rest is repetition: new service = new hostname = the same four steps.

---

## 1. Architecture in one picture

```
Phone (Telegram / Hermes Assistant)
        │  HTTPS / WSS
        ▼
Cloudflare (DNS + Access + Tunnel)
        │  tunnel, no open ports
        ▼
Your computer (127.0.0.1:PORT)
  ├─ Hermes gateway (agent, Telegram, tools)
  ├─ opencode (AI coding, optional)
  ├─ web services (notes, things, APIs…)
  └─ Hangar (:8095) — APK feed
```

Key rules:

- **Everything listens on `127.0.0.1` only.** No port is open to the internet; the Cloudflare
  Tunnel is the only way in.
- **Cloudflare Access is the door, not decoration.** Every hostname has an Access application with
  a rule for who may enter (your email, optionally Google/OTP).
- **Only what must be public is public**: the APK feed (`/apk/*`, `/version`), share links, health
  checks. Everything else requires a login.
- **The laptop is the only “infrastructure”.** No VPS, no Kubernetes; launchd/systemd keeps processes alive
  and the backup is a plain copy of directories.

---

## 2. What you need (and what it costs)

Required (the Android phone only if you ship Android apps):

| Item | Why | Cost |
|---|---|---|
| A computer — macOS, Linux or Windows (WSL2) | host for everything | — |
| Domain | `name.yourdomain.com` for services | ~10–15 €/year |
| Cloudflare account (free plan) | DNS, Tunnel, Access | 0 € |
| LLM API key (Nous/Anthropic/OpenAI/DeepSeek…) | Hermes' brain | usage-based |
| Telegram account + bot *(optional)* | chat control from your phone; otherwise use the Hermes dashboard, desktop app or CLI | 0 € |
| Android phone *(optional)* | install and test your APKs | — |

For Android development: Android Studio (free) and JDK 17+.
For Hermes Assistant: a Google account (FCM is optional).

**Free domain?** There is no reliable free *registrable* domain anymore — Freenom stopped taking
registrations in 2023 and its `.tk` names expire. What exists:

- **No domain at all:** `cloudflared tunnel --url http://127.0.0.1:8100` gives a random
  `*.trycloudflare.com` URL. Great for a five-minute demo, but the URL changes on every restart and
  there is no Access in front of it — not something to keep.
- **Free subdomain with your own nameservers:** [eu.org](https://nic.eu.org) hands out free domains
  that *can* be added to Cloudflare as a zone (manual approval, often weeks). It works with Tunnel +
  Access, but it is a volunteer service, not a home for anything you depend on.
- **Free subdomains that cannot be Cloudflare zones** (DuckDNS, `is-a.dev`, afraid.org): useful for a
  VPS or a hobby page, but Cloudflare Tunnel hostnames and Access require the domain to be a zone on
  your account, so this setup does not apply.

**Cheapest paid:** a `.com` at [Cloudflare Registrar](https://www.cloudflare.com/products/registrar/)
(sold at cost, no markup, renewals included) or Porkbun; promo TLDs (`.xyz`, `.top`, `.cyou`) cost
€1–3 for the first year but renew much higher. Compare live prices at
[tld-list.com](https://tld-list.com/). A domain is the only recurring cost of this whole setup —
€10–15 a year buys the entire system a stable name.

Time: 2–4 hours for the basic system (Hermes + tunnel + one service), plus about an hour per
additional app.

---

## 3. Hermes: the agent that lives on your computer

### 3.1 Installation

```bash
# macOS and Linux
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
hermes setup        # wizard: profile, model, provider
hermes doctor       # environment check
```

This is the only command you run before Hermes exists; from here on, you ask.

On Windows, run the same installer inside **WSL2** (Ubuntu). A native Windows shell works for
Hangar but not for the Hermes installer; WSL gives you the identical environment as Linux.

Running `hermes` with no arguments opens a chat. Useful surfaces:

```bash
hermes                 # CLI chat
hermes --tui           # TUI
hermes dashboard       # web admin (port 9119)
hermes desktop         # native app
```

### 3.2 Model and keys

Keys go **only** into `~/.hermes/.env`; settings go into `~/.hermes/config.yaml`:

```bash
hermes model                     # pick provider/model
hermes config get model
```

You can use a strong model for the “main” conversation and a cheaper one for auxiliary tasks;
Hermes supports that through configuration, but stick to one provider until the basics are stable.

**Subscription first, API as fallback.** For an agent that runs most of the day, a flat-rate relay is
far cheaper than pay-per-token. A setup that works well (prices checked December 2026):

| Role | Provider | Model | Cost |
| --- | --- | --- | --- |
| Primary | opencode **Go** subscription | `deepseek-v4.1-flash` | **$10/month** (Go Plus $40) |
| Fallback | DeepSeek API (direct) | `deepseek-flash` | ~$0.15 / $0.60 per 1M in/out (off-peak; 2× at peak) |

Go's monthly allowance is shared across its models and split into windows: **5 hours = 20 %** of the
monthly allowance, **weekly = 50 %** (resets Monday 00:00 UTC), monthly resets with the billing
period. DeepSeek V4.1 Flash is one of the cheapest models there — its Go allowance is roughly
equivalent to $100 of usage, i.e. ~43,000 requests per 5 hours by their estimate. Turn **Extra
Usage off** in the console so hitting a limit pauses you instead of quietly charging the card.

The break-even is simple: $10 of subscription buys about **66M input tokens** at the API price. If
your agent uses more than that per month (coding sessions get there quickly), the subscription wins;
if you use it a few times a week, the API alone is enough. Upgrade to **Go Plus ($40)** only when you
actually hit the 5-hour window, not pre-emptively.

Wire it in Hermes:

```bash
hermes config set model.provider opencode-go
hermes config set model.default deepseek-v4.1-flash

hermes config set fallback_providers \
  '[{"provider":"deepseek","model":"deepseek-flash","key_env":"DEEPSEEK_API_KEY"}]'

hermes fallback list          # primary + ordered fallback chain
hermes chat -q "Say OK"       # prove the primary route
```

The fallback fires on rate-limit, 5xx and connection errors and announces itself with a
“⚠️ Provider fallback” line, so a quota pause never leaves you without an agent. Take the model ids
from the provider's `/models` endpoint — relays rename them (the same family can be
`deepseek-v4.1-flash` on one and `deepseek-flash` on another).

### 3.3 Running it permanently

The gateway must survive closing the terminal. `hermes gateway install` registers it with the
platform's service manager, and `hermes gateway status` reports it everywhere:

```bash
hermes gateway status
hermes gateway install          # idempotent; creates/updates the service
```

| OS | Service manager | Check it |
| --- | --- | --- |
| macOS | launchd (`~/Library/LaunchAgents/ai.hermes.gateway.plist`) | `launchctl print gui/$(id -u)/ai.hermes.gateway` |
| Linux / WSL2 | systemd unit | `systemctl list-units 'hermes*'` |
| Windows (native) | Task Scheduler or NSSM | `Get-ScheduledTask *Hermes*` / `nssm status HermesGateway` |

Windows native has no launchd/systemd, so either run Hermes inside **WSL2** (then the Linux row
applies) or wrap it yourself:

```powershell
# Task Scheduler: trigger "At log on", action:
#   C:\path\to\hermes.exe  with arguments: gateway run
# or as a service with NSSM:
nssm install HermesGateway "C:\path\to\hermes.exe" "gateway run"
nssm start HermesGateway
```

The service must be enabled at boot (`RunAtLoad` + `KeepAlive` in the plist, `WantedBy=multi-user.target`
in the unit, “At log on” in Task Scheduler); Hermes' installer does this for you.
**Never restart the service from inside a running agent session** — it can kill the command
mid-flight; ask the user or use the service manager from a separate terminal.

### 3.4 Memory and skills

- `~/.hermes/state.db` — session history (SQLite+FTS5).
- `~/.hermes/skills/` — procedures the agent learns (each is a `SKILL.md` with frontmatter).
- `MEMORY.md` / `USER.md` — durable facts (small but valuable context).

Tip: when the agent learns something (e.g. “how APKs are published on your setup”), have it save a
skill, not a memory entry. Memory is for “who I am and what matters to me”; a skill is for “how
something is done”.

## 4. Your computer as a server: basic tools

You do **not** have to install the toolchain by hand. Hermes is already installed after section 3;
now it can install everything else — packages, `cloudflared`, services — from a skill.

### 4.1 Let Hermes do it (recommended)

Give Hermes the setup skills. A skill is just a folder with a `SKILL.md`; copy the bundle into
the skills directory (or install each skill from a URL/repo):

```bash
# a) from a bundle repo (one folder per skill)
git clone https://github.com/mstipanov/personal-cloud-skills.git /tmp/pcs
cp -R /tmp/pcs/skills/* ~/.hermes/skills/

# b) or one skill at a time from a direct SKILL.md URL
hermes skills install https://raw.githubusercontent.com/mstipanov/personal-cloud-skills/main/skills/hangar-android/SKILL.md --name hangar-android

hermes skills list          # verify they are installed and enabled
```

Then paste this into a Hermes session — it installs the bundle and stops before touching anything:

```text
Install the personal-cloud skill bundle from
https://github.com/mstipanov/personal-cloud-skills

Steps:
1. git clone it into /tmp/pcs
2. copy /tmp/pcs/skills/* into ~/.hermes/skills/
3. run `hermes skills list` and confirm the new skills are enabled
4. tell me which skills you loaded and what each one is for

Do not change any configuration, install packages or create tunnels yet — wait for my go-ahead.
```

After it confirms, say *“set up my personal cloud”*; Hermes sees the skill index, loads the matching
skill and follows it step by step (asking you for the logins and secrets it cannot do itself).

One skill per step:

| skill | what Hermes does |
| --- | --- |
| `personal-cloud-bootstrap` | installs git, Python, Node, jq, `cloudflared` with the right package manager |
| `cloudflare-bootstrap` | token in → tunnel, ingress, DNS, Access app, connector, verification |
| `cloudflare-tunnel` | tunnel, ingress and DNS details (used by `cloudflare-bootstrap`) |
| `cloudflare-access` | Access apps + policies (email/Google/OTP) details |
| `web-service-hosting` | writes the launchd plist (macOS) or systemd unit (Linux/WSL) and starts it |
| `hangar-android` | clones Hangar, writes `apps.properties`, publishes the APK feed |
| `hermes-assistant` | builds/installs the Android client and connects it to the gateway |
| `backup-and-health` | schedules backups and health checks |

What Hermes **cannot** do for you (it needs a human):

- Cloudflare/Google browser logins and 2FA — you approve once, paste the API token;
- your `sudo` password (it will ask before privileged installs);
- Telegram BotFather — you create the bot and hand over the token;
- OAuth consent screens (Google Cloud) — you click through them;
- secrets: they go into `.env`/600 files, never into chat.

### 4.2 Manual install

If you prefer to install the toolchain yourself, the macOS, Linux and Windows commands (plus the
sleep and service-manager notes) live on their own page:
**[Manual install →](manual-install.html)**

## 5. Cloudflare: tunnel, DNS and Access

### 5.1 From nothing to a live hostname

The order that works, and the only parts a human must do:

1. **Buy a domain** at any registrar (`example.com`).
2. **Create a Cloudflare account, add the site, move the nameservers** and turn on Zero Trust —
   step-by-step in [guide 01](https://github.com/mstipanov/personal-cloud-skills/blob/main/guides/01-cloudflare-account-and-domain.md).
3. **Create a scoped API token** — the exact five permissions (Tunnel, Access apps, optional IdPs,
   DNS, Zone Read), where to paste it, and how to verify it: [guide 02](https://github.com/mstipanov/personal-cloud-skills/blob/main/guides/02-cloudflare-api-token.md).
4. **Tell Hermes to set it up:** “set up `app.example.com` for the service on port 8100”. With the
   companion bundle installed it loads `cloudflare-bootstrap`, checks the token, creates the tunnel,
   ingress, DNS and Access app, installs the connector and verifies the hostname end to end.

   Doing it by hand? The same steps with explicit commands are on their own page:
   **[Cloudflare by hand →](manual-cloudflare.html)**

The token needs: **Account · Cloudflare Tunnel · Edit**, **Access: Apps and Policies · Edit**,
**Zone · DNS · Edit**, **Zone · Zone · Read** (plus **Access: Organizations, Identity Providers, and
Groups · Edit** only if you want the agent to manage Google/OTP login methods).

---

## 6. Development rules to make explicit

A few **rules** make the difference between an agent that ships and one that churns. Hermes already
ships skills that implement them (test-driven development, systematic debugging, pre-commit review,
long jobs) — but a skill is loaded *when relevant*, while these rules must hold on **every** change.
That is why they belong in the project's `AGENTS.md`, not only in a skill.

| Rule | What it prevents |
| --- | --- |
| **Version discipline** — releases are `<major>.<minor>`, betas `-betaN`; every published build bumps `versionCode`; stable only after the user tests it | two identical APKs nobody can tell apart, “I don't see the new build” |
| **Tests before code (TDD)** — write the failing test, make it pass, then refactor | code that compiles but never did what was asked |
| **Reproduce, then fix** — find the root cause before editing; keep the failing case as a test | patching symptoms, regressions returning |
| **Review gate before commit** — diff, security scan, changelog in the same pass | secrets in git, silent breaking changes |
| **Long jobs in their own session** — builds, migrations and scrapes run as jobs, not inside the chat turn | a blocked conversation and lost output |

Write your own skill only when the procedure is specific to your stack — and keep the bundle's
shape: inputs, steps, a verification command, and the pitfalls that actually bit you.

A **project context file** (`AGENTS.md` in the repo) is where the non-negotiable rules live — the
stack, the version scheme, “never commit `apps.properties`”. Skills handle procedures; `AGENTS.md`
handles invariants that must apply to every change.

---

## 7. Your first web service

The point is not to learn FastAPI — it is to watch the whole loop: the agent creates the service,
supervises it, and you test it.

### 7.1 Ask Hermes

Paste this into a session:

```text
Create a demo Python "Hello World" web service, then show me how to test it.
```

### 7.2 What happens behind that prompt

The `web-service-hosting` skill supplies the parts you did not ask for — and should not have to:

- binds `127.0.0.1` (never `0.0.0.0` unless a tunnel connector runs elsewhere);
- adds `/health` for checks and `/` for humans;
- installs it supervised, restarting after a crash or reboot (`KeepAlive` / `Restart=always`);
- writes logs where you can find them;
- picks a free port and tells you which one;
- publishes it at `hello.<your-domain>` behind Access — being reachable only on localhost is not
  “done”.

That is the point of encoding conventions in a skill: the request stays one sentence, the result is
still production-shaped.

### 7.3 Test it

The test that matters is the public one, because it exercises DNS, the tunnel, Access and the service
in one shot:

```bash
curl -sI https://hello.<your-domain> | head -3   # 302 → <team>.cloudflareaccess.com
```

Open the URL in a browser, pass Access, and you should see `{"service":"hello"}`. If `/health` is
behind Access too, the browser is the test; if you gave it a bypass policy, `curl` it directly.

#### Details: local checks

Only needed when the public URL fails and you want to know which layer broke.

```bash
curl -s http://127.0.0.1:8100/health          # {"ok":true}
curl -s http://127.0.0.1:8100/                 # {"service":"hello"}

# supervision: kill it and watch it come back with a new PID
PID=$(lsof -ti tcp:8100); kill "$PID"; sleep 3
curl -s http://127.0.0.1:8100/health

tail -n 5 ~/Library/Logs/hello.log             # macOS
journalctl -u hello -n 5                       # Linux / WSL2
```

On Windows: `Get-NetTCPConnection -LocalPort 8100`, `Get-Service Hello`,
`Get-Content C:\logs\hello.log -Tail 5`.

Prefer to wire the service yourself? Templates and checks:
**[Web service templates →](manual-web-service.html)**

## 8. Android apps: build and distribute without the Play Store

The point is not to learn Gradle — it is to watch the same loop as the web service: the agent
creates, builds, publishes, and you install from a public URL.

### 8.1 Ask Hermes

```text
Create a minimal Android app called Hello, build it, and publish it so I can install it on my
phone and get updates over the air.
```

Already have an app? Say *“build MyApp 1.2 and publish it”*.

### 8.2 What happens behind that prompt

- **`android-project`** scaffolds the Gradle project, package id and SDK levels;
- **`android-app-publishing`** builds the APK, names the file after the app and version
  (`Hello-1.0.apk`, never `app-debug.apk`), bumps `versionCode`, and copies it where Hangar serves it;
- **Hangar** publishes it at `hello.<your-domain>` with `/version`, `/apk/*`, changelog and stats;
- **Cloudflare** keeps the page behind Access while `/version` and `/apk/*` stay public — otherwise
  the phone downloads the login page instead of the APK;
- the app checks `/version` on start and offers the update, verifying the APK signature before
  installing.

### 8.3 Test it

```bash
curl -s  https://hello.<your-domain>/version
curl -sI https://hello.<your-domain>/apk/Hello-1.0.apk | head -3   # 200, Android package
```

Open `https://hello.<your-domain>` on the phone, install, then ask for a second build (`1.1`) —
the app should offer the update. That is the whole distribution loop.

#### Details: build and install by hand

```bash
cd Hello
./gradlew :app:assembleDebug
adb install -r app/build/outputs/apk/debug/Hello-1.0.apk
```

Hangar (`git clone https://github.com/mstipanov/Hangar`) maps hostnames to APK directories in
`apps.properties` and re-scans on every request, so a new build publishes itself. Full templates:
**[Android build & distribution →](manual-android.html)**

## 9. Security: the minimum you do not skip

- **Secrets in `.env`/600 files**, never in git, never in a plist, never in chat.
- **No open ports** on the router; the tunnel is the only path.
- **Access on everything** except explicitly public paths (APK feed, share links).
- **Least privilege**: a service that reads only its own directory does not need access to the
  whole home folder.
- **Backups**: `~/backup/` plus a copy on an external disk; periodic SQL dumps for HA/statistics.
- **Token rotation** when a laptop disappears or you suspect compromise: Cloudflare token, gateway
  token, bot token — rotate independently.

---

## 10. Maintenance and diagnostics

| Task | macOS | Linux / WSL2 | Windows |
| --- | --- | --- | --- |
| What is listening | `lsof -nP -iTCP:8095 -sTCP:LISTEN` | `ss -ltnp 'sport = :8095'` | `Get-NetTCPConnection -LocalPort 8095` |
| Service state | `launchctl print gui/$(id -u)/com.you.hello` | `systemctl status hello` | `Get-Service Hangar` |
| Follow logs | `tail -f ~/Library/Logs/hello.log` | `journalctl -u hello -f` | `Get-Content C:\logs\hello.log -Wait` |
| Tunnel status | `cloudflared tunnel info my-mac` | same | same |

When something is broken, ask Hermes *“why is hello.example.com down?”* — it runs exactly this
order, and the table above is what it checks:

1. **Port** — is the process listening? (`lsof`)
2. **Origin** — does it answer locally? (`curl 127.0.0.1:PORT`)
3. **Tunnel** — is ingress correct and is the connector alive? (`cloudflared tunnel info`)
4. **Access** — 302 to login or 403? (403 without a login page = origin JWT/`originRequest.access`)
5. **Application** — the client comes last.

---

## 11. Minimal vs full setup

**Minimal (works for 90% of people):**

- A laptop (macOS, Linux or WSL2) + package manager + Hermes + optional Telegram bot
- Cloudflare domain + one tunnel + Access
- one web service (e.g. notes) + one APK feed

**Full (my setup):**

- Hermes gateway + opencode + proxy
- ~20 hostnames behind Access (notes, things, smart-notify, kakuro API, HA…)
- Android: 5–10 apps served by Hangar, auto-update
- Hermes Assistant + FCM push (optional)
- Automation: cron/launchd jobs, health checks, backups

You don't need it all at once. Every new service follows the same pattern: **app on 127.0.0.1 →
LaunchAgent → ingress → DNS → Access → verify with three commands.**

---

## 12. Common traps (and how to avoid them)

- **“502 after login”** — the tunnel works, the origin does not. Check the port and `http://` vs `https://`.
- **“Access keeps logging me out”** — session duration too short or cookies blocked; extend to 730 h
  for home services.
- **“APK won't install”** — debug vs release signature; install the same channel or uninstall the old app.
- **“The app doesn't see the new version”** — same `versionCode`; bump it and rebuild.
- **“The tunnel works but every host is dead”** — the machine changed network/IP; if ingress points
  at a LAN IP, switch it to `127.0.0.1` (the connector runs on the same machine).
- **“The Telegram bot doesn't answer”** — the gateway is not running or the token isn't in `.env`.

---

## 13. Optional: Telegram — chat control from your phone

Telegram is only one front end. The Hermes gateway also serves the web dashboard (`hermes dashboard`),
the desktop app and the CLI, so you can skip Telegram entirely and still have the same agent. If you
want chat control from a phone:

1. In Telegram open `@BotFather`, `/newbot`, and copy the token — the only step that needs you.
2. Give the token to Hermes: *“store this Telegram bot token in `.env` and start the gateway”*. It
   writes the secret outside git, starts the gateway and verifies it.
3. Send the bot a message; if it does not answer, ask Hermes to check
   `~/.hermes/logs/gateway.log`.

The advantage of Telegram: the agent answers from your phone while everything executes on your computer.
No ports to open.

---

## 14. Optional: opencode — AI coding in the terminal

Hermes can do everything; opencode is a second pair of hands for code-heavy work. Like everything
else here, you ask and it installs.

### 14.1 Ask Hermes

```text
Install opencode and set it up as my coding agent: connect my model provider, add the skills I use,
and keep it reachable at opencode.<your-domain>.
```

### 14.2 What happens behind that prompt

- installs opencode with the platform package manager (Homebrew / apt / winget);
- connects your model provider — the one browser approval you still do yourself;
- writes the same rules you use with Hermes (`AGENTS.md`) and installs the project skills;
- puts a small proxy on `127.0.0.1:4096` in front of opencode on `:4097`, because the proxy is where
  the password and Access live;
- supervises it (LaunchAgent / systemd) and publishes `opencode.<your-domain>`.

### 14.3 Test it

```bash
opencode --version
curl -sI https://opencode.<your-domain> | head -3   # 302 → Access
```

Then open a terminal in any repo, run `opencode`, and ask it to explain a file. If the public URL
answers but live sessions drop, the proxy is missing the WebSocket upgrade.

#### Details: the parts that bite

- the proxy must support the **WebSocket upgrade**, otherwise sessions disconnect mid-answer;
- the password goes into a `chmod 600` file, **never** into the plist or the repo;
- keep the proxy and opencode as separate supervised services — one crash should not take both down.

opencode follows the same pattern as Hermes: a handful of project skills plus a context file. In my
setup it carries five — `android-project`, `android-app-publishing`, `cloudflare-tunnel`,
`development` (versioning and the release gate) and `file-creation` — with two small plugins for job
hand-off and notifications. Two lessons transfer directly:

- **Skills encode the current infrastructure.** After renaming the APK server and moving hostnames to
  the `mac` tunnel, every stale path in a skill was a future mistake; refresh them in the same change
  as the infrastructure.
- **Model ids come from the provider**, not from the skill: opencode Go serves `deepseek-v4.1-flash`,
  the direct DeepSeek API serves `deepseek-flash` for the same family.

If you run both agents, keep the rules in `AGENTS.md` and the procedures in skills, and let each tool
read the same files instead of maintaining two copies of the truth.

## 15. Optional: Hermes Assistant — Android client

A native Android front end for the same gateway (Kotlin/Compose):
`github.com/mstipanov/hermes-assistant`.

### 15.1 Ask Hermes

```text
Build the Hermes Assistant app from github.com/mstipanov/hermes-assistant and publish it on my APK
server, then give me the URL to install it.
```

### 15.2 What happens behind that prompt

- clones and builds the app (debug or release, with or without FCM/updater);
- checks the gateway is reachable from the phone — `hermes.<your-domain>` with a gateway token (the
  native client cannot complete a browser Access login, so Access is not used here);
- publishes the APK through Hangar next to your other apps;
- hands you one URL, not a build procedure.

### 15.3 Test it

Open the URL on the phone, install, then in **Settings → Connect** enter the server URL (`https://…`)
and the gateway token. Without the token `/api/ws` answers 403. Send a message; the answer comes from
the computer.

#### Details: build it yourself

```bash
./gradlew :app:assembleDebug
# without FCM/updater (your own build):
./gradlew :app:assembleDebug -PwithFcm=false -PwithUpdater=false
```
