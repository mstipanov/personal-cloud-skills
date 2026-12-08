---
name: web-service-hosting
description: Use when a local app must run as a service.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [launchd, systemd, nssm, uvicorn, services]
---

# Run a web service permanently

Take an app that works in a terminal and make it a supervised service on `127.0.0.1:PORT`, with
restart-on-crash and logs in a predictable place.

## When to use

- A Python/Node/JVM app is ready and must survive logout, reboot and crashes.
- Before wiring its tunnel hostname.

## Inputs

- Command that starts the app (and its working directory).
- Port; bind address **must be `127.0.0.1`** unless a connector on another machine needs it.
- Path to logs.

## Steps

1. **Prove the app runs in the foreground first:**

   ```bash
   cd ~/services/hello
   .venv/bin/uvicorn app:app --host 127.0.0.1 --port 8100
   curl -s http://127.0.0.1:8100/health
   ```

2. **macOS — LaunchAgent** `~/Library/LaunchAgents/com.you.hello.plist`:

   ```xml
   <?xml version="1.0" encoding="UTF-8"?>
   <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
   <plist version="1.0"><dict>
     <key>Label</key><string>com.you.hello</string>
     <key>ProgramArguments</key><array>
       <string>/Users/YOU/services/hello/.venv/bin/uvicorn</string>
       <string>app:app</string><string>--host</string><string>127.0.0.1</string>
       <string>--port</string><string>8100</string>
     </array>
     <key>WorkingDirectory</key><string>/Users/YOU/services/hello</string>
     <key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
     <key>StandardOutPath</key><string>/Users/YOU/Library/Logs/hello.log</string>
     <key>StandardErrorPath</key><string>/Users/YOU/Library/Logs/hello.log</string>
   </dict></plist>
   ```

   ```bash
   launchctl load -w ~/Library/LaunchAgents/com.you.hello.plist
   ```

3. **Linux / WSL2 — systemd** `/etc/systemd/system/hello.service`:

   ```ini
   [Unit]
   Description=Hello service
   After=network-online.target
   [Service]
   User=you
   WorkingDirectory=/home/you/services/hello
   ExecStart=/home/you/services/hello/.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8100
   Restart=always
   RestartSec=3
   [Install]
   WantedBy=multi-user.target
   ```

   ```bash
   sudo systemctl daemon-reload && sudo systemctl enable --now hello
   ```

4. **Windows** — Task Scheduler task at startup running `uvicorn.exe app:app --host 127.0.0.1
   --port 8100` with “Start in” set, or NSSM:

   ```powershell
   nssm install Hello "C:\path\to\uvicorn.exe" "app:app --host 127.0.0.1 --port 8100"
   nssm set Hello AppDirectory "C:\path\to\hello"
   nssm start Hello
   ```

5. **Verify the service, not the terminal:**

   ```bash
   lsof -nP -iTCP:8100 -sTCP:LISTEN        # or: ss -ltnp 'sport = :8100'
   curl -s http://127.0.0.1:8100/health
   ```

   Then kill the process once (`kill <pid>`) and confirm it comes back with a new PID — a
   `KeepAlive`/`Restart=always` unit that does not restart is not a service.

## Pitfalls

- **`--host 0.0.0.0` exposes the port on the LAN.** Use `127.0.0.1` unless the tunnel connector runs
  on another machine.
- **Relative paths break under launchd/systemd.** Set `WorkingDirectory`; never rely on the shell's
  current directory.
- **Shell environment is not inherited.** Put `JAVA_HOME`/`PATH` in the plist/unit explicitly.
- **Logs to `/dev/null` hide the only evidence.** Always write to a file and rotate it.
- **macOS: do not `launchctl bootstrap` from inside a running agent** — it can kill the session
  mid-command; writing the plist and asking the user to load it is safer.

## Done when

The service answers on `127.0.0.1:PORT`, restarts after a kill, and its log file receives output.
