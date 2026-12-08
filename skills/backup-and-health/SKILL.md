---
name: backup-and-health
description: Use when backups and uptime checks are needed.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [backup, health, launchd, systemd, cron, telegram]
---

# Backups and health checks

A personal cloud is only as good as its restore. This skill schedules a nightly backup of the
irreplaceable state, an encrypted off-site copy, and a health check that actually alerts.

## When to use

- After the first service runs under launchd/systemd.
- Before adding more services (each new one adds state worth keeping).

## Inputs

- Paths that hold state: `~/.hermes` (sessions, skills, `.env`), each service's data dir, config
  files, `apps.properties` for Hangar.
- A destination: an external disk, a NAS, or an object store (`rclone`).
- An alert channel: Telegram bot token + chat id (or email).

## Steps

1. **Write a backup script** `~/bin/backup-personal-cloud.sh`:

   ```bash
   #!/usr/bin/env bash
   set -euo pipefail
   STAMP=$(date +%Y%m%d-%H%M)
   DEST="$HOME/backup"
   mkdir -p "$DEST"
   tar -czf "$DEST/hermes-$STAMP.tar.gz" -C "$HOME" .hermes
   tar -czf "$DEST/services-$STAMP.tar.gz" -C "$HOME" services
   # keep 14 days
   find "$DEST" -name '*.tar.gz' -mtime +14 -delete
   ```

   `chmod +x` it. **Exclude** caches, `node_modules`, build outputs; include `.env` but keep the
   archive mode `600`.

2. **Encrypt before it leaves the machine** (optional but recommended):

   ```bash
   age -p -o "$DEST/hermes-$STAMP.tar.gz.age" "$DEST/hermes-$STAMP.tar.gz"
   rm "$DEST/hermes-$STAMP.tar.gz"
   ```

3. **Schedule it:**
   - macOS: LaunchAgent with `StartCalendarInterval` (03:30) running the script.
   - Linux/WSL2: `systemd` timer (`OnCalendar=*-*-* 03:30:00`) or cron.
   - Windows: Task Scheduler daily task.

   Then **run it once by hand** and check the archive opens (`tar -tzf … | head`).

4. **Health check** `~/bin/health-check.sh`:

   ```bash
   #!/usr/bin/env bash
   set -uo pipefail
   fail=0
   for url in http://127.0.0.1:8095/health http://127.0.0.1:8100/health; do
     code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' "$url" || echo 000)
     [ "$code" = "200" ] || { echo "DOWN $url ($code)"; fail=1; }
   done
   [ "$fail" = 0 ] || curl -s -m 10 "https://api.telegram.org/bot$TG_TOKEN/sendMessage" \
     -d chat_id="$TG_CHAT" -d text="personal cloud: health check failed"
   ```

   Keep `TG_TOKEN`/`TG_CHAT` in a `600` env file, not in the script. Schedule it every 5–15 minutes.

5. **Prove the alert works:** stop one service, run the check, confirm the message arrives, start
   the service again. An alerting path that was never triggered is not a health check.

6. **Prove the restore works:** unpack yesterday's archive into `/tmp/restore-test` and compare a
   known file (`shasum`). Do this once now, not during an outage.

## Pitfalls

- **Backing up only the database misses `.env` and configs** — without them the restore cannot run.
- **A backup on the same disk is not a backup.** Copy off-site (external disk / rclone) at least
  weekly.
- **World-readable archives leak secrets.** `chmod 600` the files; encrypt if they leave the machine.
- **Silent cron jobs fail silently.** Redirect output to a log and alert on non-zero exit.
- **Health checks that hit Access get a 302 and look “down”.** Check the origin on `127.0.0.1`, or
  accept 302 as alive for protected hostnames.

## Done when

A nightly archive exists, an off-site copy is configured, the health check has fired a real alert at
least once, and a restore was tested.
