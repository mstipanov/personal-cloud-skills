---
name: personal-cloud-bootstrap
description: Use when bootstrapping a machine for self-hosting.
version: 1.0.0
author: Marko Stipanov
license: MIT
metadata:
  hermes:
    tags: [setup, homebrew, apt, winget, cloudflared, wsl]
---

# Personal cloud bootstrap

Install the small, boring toolchain the rest of the bundle assumes: `git`, Python 3, Node, `jq` and
`cloudflared`. No services, no config, no secrets.

## When to use

- First skill of the bundle; run it before `cloudflare-tunnel`, `web-service-hosting` or `hangar-android`.
- The user says “set up my personal cloud” on a fresh laptop / WSL distro.

## Inputs

- The OS: macOS, Debian/Ubuntu, Fedora, Arch, or Windows (native or WSL2). Detect it, do not ask if
  `uname`/`sw_vers` answers.
- Permission to install packages (may need `sudo`; the user types the password).

## Steps

1. **Detect the platform.** macOS → Homebrew path; Linux → `apt`/`dnf`/`pacman`; Windows → recommend
   WSL2 and run the Linux path inside it (`wsl --install -d Ubuntu`).

2. **macOS:**

   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   brew install git python@3.12 node jq cloudflared
   ```

3. **Debian/Ubuntu:**

   ```bash
   sudo apt update
   sudo apt install -y git python3 python3-venv nodejs npm jq lsb-release
   sudo mkdir -p --mode=0755 /usr/share/keyrings
   curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
   echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/cloudflared.list
   sudo apt update && sudo apt install -y cloudflared
   ```

   Fedora: `sudo dnf install -y git python3 nodejs jq` and Cloudflare's RPM repo for `cloudflared`.
   Arch: `sudo pacman -S git python nodejs npm jq cloudflared`.

4. **Windows native:** `winget install Git.Git Python.Python.3.12 OpenJS.NodeJS.LTS jqlang.jq Cloudflare.cloudflared`
   (PowerShell as Administrator). Prefer WSL2 for anything that will run as a server.

5. **Verify — every binary, not just the exit code:**

   ```bash
   git --version && python3 --version && node --version && jq --version && cloudflared --version
   ```

6. **Create the working directories** the other skills use:

   ```bash
   mkdir -p ~/services ~/backup
   ```

## Pitfalls

- **Do not install this on a locked-down work laptop.** Ask; corporate MDM may block Homebrew or
  flag `cloudflared`. A personal machine or a small VPS is the target.
- **The apt repo needs a real codename.** Cloudflare publishes per Ubuntu/Debian release; `any`
  is not a valid suite and `apt update` fails with 404.
- **`python3` may be the system Python.** For services, create a venv (`python3 -m venv`) instead of
  installing packages globally; never `sudo pip install`.
- **Windows native is fine for Hangar** (pure JVM) but not for the Hermes shell installer — use WSL2
  for the agent.

## Done when

All five `--version` checks print, and `~/services` + `~/backup` exist.
