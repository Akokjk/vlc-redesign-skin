#!/usr/bin/env bash
# Runs the patched VLC 4 straight from its build folder (no install). Usage: vlc4/run.sh <build-dir> [vlc args...]
set -euo pipefail
DIR="${1:?usage: run.sh <the folder build.sh made> [vlc args...]}"; shift
# Under X11/XWayland, VLC's EGL video output can crash when EGL guesses the wrong platform; pin it to X11.
if [ "${QT_QPA_PLATFORM:-}" = "xcb" ] || [ -z "${WAYLAND_DISPLAY:-}" ]; then export EGL_PLATFORM=x11; fi
exec "$DIR/build/bin/vlc-static" "$@"
