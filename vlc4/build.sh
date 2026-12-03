#!/usr/bin/env bash
# Builds VLC 4 with the VLC Redesign patch: fetches VLC at the tested commit, applies the patch, builds with meson.
# Usage: vlc4/build.sh [target-dir]     (default: ./vlc4-build)
#        VLC_COMMIT=master vlc4/build.sh   to try the patch on the newest VLC (may need fixing)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
COMMIT="${VLC_COMMIT:-18011914ad5bfaad5a065ff249ef0cdb6bdd89f8}"   # VLC 4.0.0-dev, 2026-12-03 (tested)
DIR="${1:-vlc4-build}"

if [ ! -d "$DIR/.git" ]; then
  git init -q "$DIR"
  git -C "$DIR" remote add origin https://code.videolan.org/videolan/vlc.git
fi
cd "$DIR"
echo "fetching VLC $COMMIT ..."
git fetch -q --depth 1 origin "$COMMIT"
git checkout -q -f FETCH_HEAD
git apply "$HERE/0001-qt-vlc-redesign.patch"
echo "patched; configuring ..."
# Lua only powers the rc/telnet/http interfaces and scripts; disable it if it isn't installed.
LUA=enabled; pkg-config --exists lua5.4 lua-5.4 lua5.3 lua 2>/dev/null || LUA=disabled
[ -d build ] || meson setup build --buildtype=release -Dqt=enabled -Dlua=$LUA
ninja -C build
echo
echo "Built. Run it with:  $HERE/run.sh $(pwd) [media file]"
