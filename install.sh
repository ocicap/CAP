#!/bin/sh
set -eu
prefix="${XDG_DATA_HOME:-$HOME/.local/share}/cap-agent"
bindir="${XDG_BIN_HOME:-$HOME/.local/bin}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
usable_python() {
    "$1" -c 'import sys, tkinter, ensurepip, venv; sys.exit(0 if (3,10) <= sys.version_info[:2] < (3,14) else 1)' >/dev/null 2>&1
}

py=
for candidate in "${CAP_PYTHON:-python3}" python3 python3.12 python3.13 python3.11 python3.10 "$prefix/tools/python3.12"; do
    if usable_python "$candidate"; then
        py=$candidate
        break
    fi
done
if [ -z "$py" ]; then
    echo "Setting up Python 3.12 for CAP in $prefix/runtime…"
    uv_bin=$(command -v uv || true)
    if [ -z "$uv_bin" ]; then
        # The bootstrap tool is temporary. Keep the interpreter under CAP's own directory.
        curl -fLsS https://astral.sh/uv/0.9.18/install.sh -o "$tmp/install-uv.sh"
        UV_UNMANAGED_INSTALL="$tmp/tools" sh "$tmp/install-uv.sh"
        uv_bin="$tmp/tools/uv"
    fi
    export UV_PYTHON_INSTALL_DIR="$prefix/runtime" UV_PYTHON_BIN_DIR="$prefix/tools"
    "$uv_bin" python install 3.12
    py=$("$uv_bin" python find --managed-python 3.12)
    if ! usable_python "$py"; then
        echo "CAP's downloaded Python could not load Tk or venv. Details:" >&2
        "$py" -c 'import tkinter, ensurepip, venv' >&2
        exit 1
    fi
fi
echo "Installing CAP with $("$py" --version) ($py)"
if ! "$py" -c 'import ctypes; ctypes.CDLL("libportaudio.so.2")' 2>/dev/null; then
    if command -v apt-get >/dev/null; then
        sudo apt-get install -y libportaudio2 || { sudo apt-get update && sudo apt-get install -y libportaudio2; }
    elif command -v dnf >/dev/null; then
        sudo dnf install -y portaudio
    else
        echo "Install the PortAudio runtime for your distribution and rerun." >&2
        exit 1
    fi
fi
if ! /usr/bin/python3 -c 'import gi; gi.require_version("Atspi","2.0"); from gi.repository import Atspi' 2>/dev/null; then
    if command -v apt-get >/dev/null; then sudo apt-get install -y python3-gi gir1.2-atspi-2.0 || echo 'Install AT-SPI bindings for desktop controls.'; fi
    if command -v dnf >/dev/null; then sudo dnf install -y python3-gobject at-spi2-core || echo 'Install AT-SPI bindings for desktop controls.'; fi
fi
if [ "${XDG_SESSION_TYPE:-x11}" != wayland ] && ! command -v xdotool >/dev/null; then
    if command -v apt-get >/dev/null; then sudo apt-get install -y xdotool || echo 'Install xdotool for desktop typing.'; fi
    if command -v dnf >/dev/null; then sudo dnf install -y xdotool || echo 'Install xdotool for desktop typing.'; fi
fi
if ! command -v pdftotext >/dev/null; then
    echo "For PDF reading, install poppler-utils with your package manager."
fi
mkdir -p "$prefix" "$bindir" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
curl -fLsS https://raw.githubusercontent.com/ocicap/CAP/downloads-v0.3.1/CAP-desktop.zip -o "$tmp/CAP.zip"
"$py" -m zipfile -e "$tmp/CAP.zip" "$tmp/src"
"$py" -m venv "$prefix/venv"
"$prefix/venv/bin/python" -m pip install "$tmp/src/CAP"
"$prefix/venv/bin/python" -m cap.models || echo 'Model download incomplete. CAP will retry on launch.'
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
