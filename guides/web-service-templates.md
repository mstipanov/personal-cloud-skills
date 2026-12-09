# Web service templates (manual)

The guide's main path has Hermes create and supervise the service. This page is the same result by
hand: the app, the service unit for each OS, and the checks.

## The app

```python
# ~/services/hello/app.py
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/")
def root():
    return {"service": "hello"}
```

```bash
python3 -m venv ~/services/hello/.venv
~/services/hello/.venv/bin/pip install fastapi uvicorn
~/services/hello/.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8100
```

## macOS — LaunchAgent

`~/Library/LaunchAgents/com.you.hello.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.you.hello</string>
  <key>ProgramArguments</key><array>
    <string>/Users/YOU/services/hello/.venv/bin/uvicorn</string>
    <string>app:app</string>
    <string>--host</string><string>127.0.0.1</string>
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

## Linux / WSL2 — systemd

`/etc/systemd/system/hello.service`:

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
sudo systemctl daemon-reload
sudo systemctl enable --now hello
```

## Windows — Task Scheduler or NSSM

Task Scheduler: trigger *At startup*, action `C:\path\to\uvicorn.exe` with arguments
`app:app --host 127.0.0.1 --port 8100`, “Start in” the project directory. With NSSM:

```powershell
nssm install Hello "C:\path\to\uvicorn.exe" "app:app --host 127.0.0.1 --port 8100"
nssm set Hello AppDirectory "C:\path\to\hello"
nssm start Hello
```

## Verify

```bash
lsof -nP -iTCP:8100 -sTCP:LISTEN        # or: ss -ltnp 'sport = :8100'
curl -s http://127.0.0.1:8100/health
```

Kill the process once and confirm it returns with a new PID — a unit that does not restart is not a
service.
