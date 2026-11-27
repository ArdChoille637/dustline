#!/bin/sh
# Copy Dustline onto the PicoCalc SD card (volume PICOCALC) and eject it.
set -e
SD=/Volumes/PICOCALC
[ -d "$SD/picoware/apps" ] || { echo "SD card $SD not mounted (or no picoware/apps on it)"; exit 1; }
cd "$(dirname "$0")/.."
rsync -rt --exclude='__pycache__' --exclude='.DS_Store' apps/Dustline.py apps/dust "$SD/picoware/apps/"
find "$SD/picoware/apps/dust" -name '._*' -delete
diff -rq -x __pycache__ apps/dust "$SD/picoware/apps/dust" && cmp apps/Dustline.py "$SD/picoware/apps/Dustline.py"
sync && diskutil eject "$SD" && echo "Dustline installed - card ejected"
