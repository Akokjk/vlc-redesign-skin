#!/usr/bin/env bash
# Runs the patched VLC 4 straight from its build folder (no install). Usage: vlc4/run.sh <build-dir> [vlc args...]
set -euo pipefail
DIR="${1:?usage: run.sh <the folder build.sh made> [vlc args...]}"; shift
# VLC 4's native Wayland OpenGL output needs EGL_KHR_display_reference; without it VLC falls back to a software
# output that leaves the area around the video see-through. Going through XWayland keeps the OpenGL output.
# Set VLC_NATIVE_WAYLAND=1 to skip this.
if [ -n "${WAYLAND_DISPLAY:-}" ] && [ -z "${VLC_NATIVE_WAYLAND:-}" ] && [ -n "${DISPLAY:-}" ]; then
  export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
fi
# Under X11/XWayland, VLC's EGL video output can crash when EGL guesses the wrong platform; pin it to X11.
if [ "${QT_QPA_PLATFORM:-}" = "xcb" ] || [ -z "${WAYLAND_DISPLAY:-}" ]; then export EGL_PLATFORM=x11; fi
exec "$DIR/build/bin/vlc-static" "$@"
