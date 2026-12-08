# Manual install (macOS, Linux, Windows)

The guide's main path lets Hermes install everything. This page is for people who want to set up the
machine by hand — same result, explicit commands, no agent.

Hangar needs a JDK; Hermes needs Python. Both are plain JVM/Python programs with no native
dependencies.

## macOS (Homebrew)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install git python@3.12 node jq cloudflared
brew install --cask android-studio
```

## Linux (Debian/Ubuntu; Fedora uses `dnf`, Arch uses `pacman`)

```bash
sudo apt update
sudo apt install -y git python3 python3-venv nodejs npm jq lsb-release

# cloudflared (Cloudflare's apt repo)
sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/cloudflared.list
sudo apt update && sudo apt install -y cloudflared

# Android Studio (or download the tar.gz from developer.android.com/studio)
sudo snap install android-studio --classic
```

## Windows

```powershell
# Native (PowerShell as Administrator)
winget install Git.Git Python.Python.3.12 OpenJS.NodeJS.LTS jqlang.jq Cloudflare.cloudflared
winget install Google.AndroidStudio
```

For anything that will run as a server, **WSL2** is the better choice — inside the distro use the
Linux commands above:

```powershell
wsl --install -d Ubuntu
```

## Check the toolchain

```bash
git --version && python3 --version && node --version && jq --version && cloudflared --version
```

Create the directories the rest of the guide uses:

```bash
mkdir -p ~/services ~/backup
```

## Two things to tell the machine

1. **It will not wake itself.** Disable sleep:
   - macOS: System Settings → Energy → “Prevent automatic sleeping” (or `caffeinate -s` as a
     temporary patch);
   - Linux: `systemd-inhibit` for ad-hoc runs, or edit `logind.conf` (`HandleLidSwitch=ignore`);
   - Windows: Power settings → sleep = never (on AC).
2. **A service manager, not cron.** Anything that must run continuously goes through launchd
   (macOS), systemd (Linux/WSL2) or Task Scheduler (Windows), with automatic restart. Cron is for
   periodic tasks, not servers.

## Next

Return to the guide: Cloudflare tunnel and Access. If you want the agent to take over at any point,
install Hermes and hand it the companion skills — it can continue from whatever you have already
set up.
