#!/usr/bin/env bash
#
# Install the CivSwitch Bridge on-screen app onto a Cardputer Zero.
#
# Registers the app with the APPLaunch launcher (a .desktop + binary + icon
# under /usr/share/APPLaunch) and grants passwordless sudo for the toggle
# helper so the GUI can start/stop the bridge without running as root.
#
# Usage:  sudo ./install.sh
#
# Requires the bridge itself to already be installed (linux-bridge/setup.sh);
# this app only toggles its services.

set -euo pipefail

APP_BIN="/usr/share/APPLaunch/bin/M5CardputerZero-Bridge"
APP_DESKTOP="/usr/share/APPLaunch/applications/bridge.desktop"
APP_ICON="/usr/share/APPLaunch/share/images/bridge.png"
CTL_BIN="/usr/share/APPLaunch/bin/bridge-ctl"
SUDOERS="/etc/sudoers.d/civswitch-bridge"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ $EUID -ne 0 ]]; then
  echo "Run as root:  sudo ./install.sh" >&2
  exit 1
fi

echo "== Installing app binary + toggle helper =="
install -d /usr/share/APPLaunch/bin
install -m 0755 "$SCRIPT_DIR/bridge_app.py" "$APP_BIN"
install -m 0755 "$SCRIPT_DIR/bridge-ctl" "$CTL_BIN"

echo "== Installing icon + launcher entry =="
install -d /usr/share/APPLaunch/share/images /usr/share/APPLaunch/applications
if [[ -f "$SCRIPT_DIR/icon.png" ]]; then
  install -m 0644 "$SCRIPT_DIR/icon.png" "$APP_ICON"
fi
install -m 0644 "$SCRIPT_DIR/bridge.desktop" "$APP_DESKTOP"

echo "== Installing passwordless sudo for the toggle helper =="
install -d /etc/sudoers.d
install -m 0440 "$SCRIPT_DIR/sudoers.d/civswitch-bridge" "$SUDOERS"
# Validate only this file (a full `visudo -c` can fail on unrelated pre-existing
# files on the stock image, e.g. 010_wiz-nopasswd).
if ! visudo -cf "$SUDOERS" >/dev/null 2>&1; then
  echo "ERROR: sudoers syntax check failed — removing bad file." >&2
  rm -f "$SUDOERS"
  exit 1
fi

echo
echo "Done. The app appears in the launcher as 'CivSwitch Bridge'."
echo "If it doesn't show up immediately, restart the launcher:"
echo "  systemctl --user restart APPLaunch.service"
