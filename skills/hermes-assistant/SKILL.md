---
name: hermes-assistant
description: Use when building the Hermes Android client.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [android, hermes, client, gateway, fcm, self-hosting]
---

# Hermes Assistant (Android client)

Build the Kotlin/Compose client for a Hermes gateway and connect it to the user's own instance.
Repo: `github.com/mstipanov/hermes-assistant`.

## When to use

- The user wants chat/voice with their Hermes from a phone.
- Building a self-hosted APK without Firebase/updater.

## Inputs

- JDK 17+, Android SDK (Android Studio or command-line tools).
- Gateway reachable from the phone over **HTTPS** (a tunnel hostname), not a LAN IP.
- The gateway token the client must present on `/api/ws`.

## Steps

1. **Clone and build:**

   ```bash
   git clone https://github.com/mstipanov/hermes-assistant.git
   cd hermes-assistant
   ./gradlew :app:assembleDebug
   ```

   Self-hosted build without Firebase and without the in-app updater:

   ```bash
   ./gradlew :app:assembleDebug -PwithFcm=false -PwithUpdater=false
   ```

2. **Expose the gateway.** The gateway listens on `127.0.0.1:9119`; put it behind the tunnel
   (`cloudflare-tunnel`) at e.g. `hermes.example.com`. Access cannot be completed by the native
   client, so either:
   - give it a dedicated hostname protected by a token, or
   - use an Access **service token** on a `non_identity` policy and configure the client headers.

3. **Connect in the app:** Settings → Server URL `https://hermes.example.com`, plus the gateway
   token. Without a valid token `/api/ws` answers **403** — that is expected for an unauthenticated
   probe, not an outage.

4. **Distribute** the APK through Hangar (`hangar-android`) or by sending the file to the phone.
   Allow “install unknown apps” for the browser/file manager used.

5. **Verify from the machine first:**

   ```bash
   lsof -nP -iTCP:9119 -sTCP:LISTEN
   curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:9119/          # 302 is healthy
   curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:9119/api/ws    # 403 without a token
   curl -sI https://hermes.example.com/ | head -3                            # Access in front
   ```

   If all four look like that, the server side is fine; a failing client is the URL, the token or an
   Access login it cannot follow.

## Pitfalls

- **Never use a LAN IP in the app** — it works only at home and breaks on mobile data.
- **A beta channel is baked into the build** (`UPDATE_BASE_URL`); a beta APK never sees the stable
  feed. That is by design; tell the user which channel they installed.
- **FCM is optional but not free**: without `google-services.json` the build needs `-PwithFcm=false`.
- **Self-hosting needs the gateway patch and helper scripts** described in the repo's
  `SELF-HOSTING.md`; a stock Hermes gives chat but not job delegation.

## Done when

The app connects over `https://`, a message round-trips, and the APK is installable from the user's
chosen channel.
