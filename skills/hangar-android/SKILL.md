---
name: hangar-android
description: Use when serving Android APKs and updates.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [android, apk, hangar, distribution, updates]
---

# Publish Android APKs with Hangar

[Hangar](https://github.com/mstipanov/Hangar) is a small JVM server that publishes any number of
Android apps from one process: download page, public `/version` update feed, APKs, changelogs,
feedback and download stats. Apps are routed by the HTTP `Host` header.

## When to use

- An APK must be installable from a browser link on a phone (no Play Store).
- An app checks for updates itself (`/version` → newer `versionCode`).
- Not for Play Store releases.

## Inputs

- JDK 17+ on the machine.
- For each app: display name, hostname (`app.example.com`), path to
  `app/build/outputs/apk`, optional `CHANGELOG.md`.

## Steps

1. **Clone and configure:**

   ```bash
   git clone https://github.com/mstipanov/Hangar.git ~/Hangar
   cd ~/Hangar
   cp apps.example.properties apps.properties
   ```

   ```properties
   port=8095
   bind=0.0.0.0
   ownerEmail=owner@example.com
   dataDir=data

   app.my-app.name=My App
   app.my-app.hostnames=my-app.example.com
   app.my-app.apkDir=~/IdeaProjects/MyApp/app/build/outputs/apk
   app.my-app.changelog=~/IdeaProjects/MyApp/CHANGELOG.md
   app.my-app.plugins=feedback,stats
   ```

2. **Run it:** `./local/run-server.sh` (macOS/Linux/WSL) or `local\run-server.cmd` (Windows).
   For a permanent install use `deploy/com.example.hangar.plist` or `deploy/hangar.service`
   (edit the paths first).

3. **Build the APK with a rising `versionCode`:**

   ```bash
   ./gradlew :app:assembleDebug
   # → app/build/outputs/apk/debug/MyApp-1.2.apk
   ```

   Hangar reads `output-metadata.json` next to the APK; a rebuild publishes itself, no restart.

4. **Cloudflare:** hostname + tunnel (see `cloudflare-tunnel`), then **two** Access pieces: an allow
   app for the page itself (owner email) and a **bypass** for `/apk/*` and `/version` — otherwise the
   phone downloads the Access login HTML instead of the APK.

5. **Verify:**

   ```bash
   curl -s  -H 'Host: my-app.example.com' http://127.0.0.1:8095/version
   curl -sI -H 'Host: my-app.example.com' http://127.0.0.1:8095/apk/MyApp-1.2.apk | head -3
   curl -sI https://my-app.example.com/ | head -3     # 302 to Access
   ```

## Pitfalls

- **Same `versionCode` = invisible update.** Bump both `versionCode` and `versionName` for anything
  a human will install; the file name must carry the new version.
- **Debug cannot update release.** Different signatures; pick a channel (debug or release) and stay
  on it, or uninstall the old app.
- **A throwaway variant build deletes the served APK.** AGP prunes other variants' output
  directories; rebuild the published variant right after any experimental build.
- **Never make the APK feed private.** `/apk/*` and `/version` must answer without a session.
- **Verify the APK signature in the app** before installing an update (`PackageManager` +
  `GET_SIGNING_CERTIFICATES`); the server sends no checksum, the signer is the trust anchor.

## Done when

`/version` returns the expected `versionCode`, the APK URL returns 200, and the page itself is
behind Access.
