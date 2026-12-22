#!/data/data/com.termux/files/usr/bin/bash
# Run the video kit on the phone itself (Termux). No host, no card, full speed.
set -e
pkg update -y
pkg install -y python ffmpeg libraqm libjpeg-turbo libpng freetype fontconfig
pip install --upgrade pip
pip install flask pillow
# Arabic fonts the renderer expects
mkdir -p "$PREFIX/share/fonts/noto" 2>/dev/null || true
echo "fonts: install Noto Kufi Arabic + Noto Sans Arabic + DejaVu if Arabic looks disconnected"
cd "$(dirname "$0")"
PORT=7860 python app.py
