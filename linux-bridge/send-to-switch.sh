#!/usr/bin/env bash
#
# Copy a file to the Switch SD through the bridge box, then clean up the
# intermediate copy on the box. One command from your Mac — the bridge's
# storage is only used transiently and never fills up.
#
#   scp -> bridge box -> switch-put (FTP to Switch, then delete the local copy)
#
# Usage: ./send-to-switch.sh <local-file> [sd-path]
#   sd-path is relative to the SD root, e.g. /switch/mgba.nro (default /<name>).
#
# Override the bridge target / SSH key:
#   BRIDGE_SSH=pi@10.0.0.36 BRIDGE_KEY=~/.ssh/switch2_linux ./send-to-switch.sh file /switch/file
set -euo pipefail

BRIDGE_SSH="${BRIDGE_SSH:-pi@10.0.0.36}"
BRIDGE_KEY="${BRIDGE_KEY:-$HOME/.ssh/switch2_linux}"

LOCAL="${1:?usage: send-to-switch.sh <local-file> [sd-path]}"
SD="${2:-}"

ssh_opts=()
[ -n "$BRIDGE_KEY" ] && ssh_opts+=(-i "$BRIDGE_KEY")

# Make sure the upload dir exists on the bridge, then copy the file over.
ssh "${ssh_opts[@]}" "$BRIDGE_SSH" 'mkdir -p ~/upload'
scp "${ssh_opts[@]}" "$LOCAL" "$BRIDGE_SSH:~/upload/"

# Upload to the Switch and delete the intermediate copy.
remote="switch-put ~/upload/$(basename "$LOCAL")"
[ -n "$SD" ] && remote="$remote \"$SD\""

ssh "${ssh_opts[@]}" "$BRIDGE_SSH" "$remote"
