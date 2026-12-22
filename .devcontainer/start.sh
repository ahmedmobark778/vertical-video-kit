#!/usr/bin/env bash
# Runs the video kit inside the codespace and leaves it on port 7860.
cd "$(dirname "$0")/../site" || exit 0
pkill -f "python app.py" >/dev/null 2>&1 || true
sleep 1
nohup python app.py > /tmp/videokit.log 2>&1 &
echo "video kit on 7860"
