#!/usr/bin/env bash
#
# Build a .deb for the CivSwitch Bridge Cardputer app.
#
# Produces m5cardputerzero-civswitch-bridge_<ver>_arm64.deb in ./dist/.
# Run on the Cardputer Zero itself (dpkg-deb is not present on macOS by
# default), or any Debian/arm64 box.
#
# Usage:  ./build-deb.sh [version]
set -euo pipefail

VERSION="${1:-1.0.0}"
PKG="m5cardputerzero-civswitch-bridge"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

# ---- Data tree (what dpkg extracts) ----
mkdir -p "$STAGE/usr/share/APPLaunch/bin" \
         "$STAGE/usr/share/APPLaunch/applications" \
         "$STAGE/usr/share/APPLaunch/share/images" \
         "$STAGE/etc/sudoers.d" \
         "$STAGE/DEBIAN"

install -m 0755 "$SCRIPT_DIR/bridge_app.py" "$STAGE/usr/share/APPLaunch/bin/M5CardputerZero-Bridge"
install -m 0755 "$SCRIPT_DIR/bridge-ctl"    "$STAGE/usr/share/APPLaunch/bin/bridge-ctl"
install -m 0644 "$SCRIPT_DIR/bridge.desktop" "$STAGE/usr/share/APPLaunch/applications/bridge.desktop"
install -m 0644 "$SCRIPT_DIR/icon.png"       "$STAGE/usr/share/APPLaunch/share/images/bridge.png"
install -m 0440 "$SCRIPT_DIR/sudoers.d/civswitch-bridge" "$STAGE/etc/sudoers.d/civswitch-bridge"

# ---- Control files ----
sed "s/^Version: .*/Version: $VERSION/" "$SCRIPT_DIR/debian/control" > "$STAGE/DEBIAN/control"
install -m 0755 "$SCRIPT_DIR/debian/postinst" "$STAGE/DEBIAN/postinst"

mkdir -p "$SCRIPT_DIR/dist"
OUT="$SCRIPT_DIR/dist/${PKG}_${VERSION}_arm64.deb"
dpkg-deb --root-owner-group --build "$STAGE" "$OUT"
echo "Built $OUT"
