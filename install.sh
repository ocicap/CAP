#!/bin/sh
set -eu
prefix="${XDG_DATA_HOME:-$HOME/.local/share}/cap-agent"
bindir="${HOME}/.local/bin"
py=${CAP_PYTHON:-python3}
if ! "$py" -c 'import tkinter,venv,ctypes.util,sys; assert (3,10)<=sys.version_info[:2]<(3,14) and ctypes.util.find_library("portaudio")' 2>/dev/null || ! "$py" -c 'import ensurepip' 2>/dev/null; then
    if command -v apt-get >/dev/null; then
        sudo apt-get update
        sudo apt-get install -y python3 python3-tk python3-venv libportaudio2 poppler-utils
    elif command -v dnf >/dev/null; then
        sudo dnf install -y python3 python3-tkinter python3-pip portaudio poppler-utils
    else
        echo 'Install Python 3.10–3.13 with Tk, venv and PortAudio, then rerun.' >&2
        exit 1
    fi
fi
"$py" -c 'import sys; assert (3,10)<=sys.version_info[:2]<(3,14), "CAP requires Python 3.10–3.13; set CAP_PYTHON to a supported interpreter."'
mkdir -p "$prefix" "$bindir" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fLsS https://raw.githubusercontent.com/ocicap/CAP/downloads-v0.2.1/CAP-desktop.zip -o "$tmp/CAP.zip"
"$py" -m zipfile -e "$tmp/CAP.zip" "$tmp/src"
"$py" -m venv "$prefix/venv"
"$prefix/venv/bin/python" -m pip install "$tmp/src/CAP"
ln -sf "$prefix/venv/bin/cap" "$bindir/cap"
cp "$tmp/src/CAP/spider.svg" "$prefix/spider.svg"
cat > "${XDG_DATA_HOME:-$HOME/.local/share}/applications/ocicap.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=CAP
Exec="$prefix/venv/bin/cap"
Icon=$prefix/spider.svg
Terminal=false
Categories=Utility;
EOF
echo "CAP installed. Open CAP from your applications menu or run $bindir/cap"
