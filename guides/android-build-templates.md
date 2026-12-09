The guide's main path has Hermes create, build and publish the app. This page is the same result by
hand: project settings, Gradle, Hangar and the APK feed.

# Android build & distribution (manual)

## 1. Project

Android Studio → New Project (Empty Compose Activity). In `app/build.gradle.kts`:

```kotlin
defaultConfig {
    applicationId = "com.you.app"
    versionCode = 1
    versionName = "1.0"
}
```

Rules that save me every time:

- **versionCode always goes up** on every release; the same code means two APKs nobody can tell apart.
- **The file name carries the version**: `MyApp-1.2.apk`, never `app-debug.apk`.
- **A debug APK cannot update a release APK** (different signatures). Pick a channel and stick to it.

## 2. Build

```bash
./gradlew :app:assembleDebug
# → app/build/outputs/apk/debug/MyApp-1.2.apk
```

For release: sign with a keystore (`keystore.properties`, outside git) and `assembleRelease`.

## 3. Distribution: Hangar

[Hangar](https://github.com/mstipanov/Hangar) is a small open-source Kotlin/JVM server that does
exactly this job: one process publishes any number of apps, routed by the HTTP `Host` header. It
serves the download page, the public `/version` feed, APKs, changelogs, feedback and per-app
download stats. It runs on macOS, Linux and Windows (native or WSL2); the repo ships launchd and
systemd templates.

```sh
git clone https://github.com/mstipanov/Hangar.git
cd Hangar
cp apps.example.properties apps.properties
./local/run-server.sh          # macOS/Linux/WSL;  local\run-server.cmd on Windows
```

`apps.properties` points at each app's build output:

```properties
port=8095
bind=0.0.0.0
ownerEmail=you@example.com
dataDir=data

app.my-app.name=My App
app.my-app.hostnames=my-app.example.com
app.my-app.apkDir=~/IdeaProjects/MyApp/app/build/outputs/apk
app.my-app.changelog=~/IdeaProjects/MyApp/CHANGELOG.md
app.my-app.plugins=feedback,stats
```

Hangar re-scans the APK directory on every request, so `./gradlew assembleDebug` publishes itself —
no restart. For a permanent install use `deploy/com.example.hangar.plist` (macOS) or
`deploy/hangar.service` (Linux/WSL2, `systemctl enable --now hangar`); on native Windows, run
`local\run-server.cmd` from Task Scheduler or wrap it with [NSSM](https://nssm.cc/).

If you would rather not use a third-party tool, a ~30-line Python server is enough for a single
app — but you will re-implement `/version`, stats and multi-app routing yourself.

## 4. Cloudflare for the APK feed

- `/version` and `/apk/*` **must be public** (otherwise the phone downloads the Access login HTML
  instead of the APK).
- Create an Access application with a `bypass` policy for `myapp.yourdomain.com/apk/*` and another
  for `/version`, or — simpler — one hostname Access application for the page and path rules for
  the public parts in ingress.

Verify:

```bash
curl -s  https://myapp.yourdomain.com/version
curl -sI https://myapp.yourdomain.com/apk/MyApp-1.2.apk | head -3
curl -sI https://myapp.yourdomain.com/ | head -3   # 302 to Access
```

## 5. In-app auto-update

On start the app asks `/version`, compares `versionCode` with its own and offers the download.
**Verify the APK signature before installing** (`PackageManager.getPackageArchiveInfo` +
`GET_SIGNING_CERTIFICATES`) — the server sends no checksum, and the signature is what actually
protects you from a swapped build.

---