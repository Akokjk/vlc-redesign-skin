# VLC Redesign for VLC 4

VLC 4 drops skins, so this folder is a **patch to VLC 4's own interface**. It brings the player screen of
[Juxtopposed's VLC redesign](https://www.youtube.com/watch?v=ERFeOgqk324) into VLC itself. You build it from source.

![VLC 4 with the redesign patch, playing](../screenshots/vlc4-playing.png)

Paused, the play pill turns orange:

![Paused control bar](../screenshots/vlc4-paused-bar.png)

> **All design credit goes to [Juxtopposed](https://www.youtube.com/@juxtopposed)**
> ([video](https://www.youtube.com/watch?v=ERFeOgqk324),
> [Figma file](https://www.figma.com/design/kVnsjRiL4orqjniYD9sBL1/VLC-Redesign--Community-)).
> This is an unofficial fan port, not made or endorsed by Juxtopposed or VideoLAN.

## ⚠️ It might not be perfect

- **VLC 4 isn't released.** This patch targets one development snapshot: commit
  [`18011914`](https://code.videolan.org/videolan/vlc/-/commit/18011914ad5bfaad5a065ff249ef0cdb6bdd89f8)
  from 2026-12-03. Newer VLC versions may need the patch updated.
- **Only the player screen is covered.** The library, settings, subtitle timeline, onboarding and the rest of the
  video's ideas aren't in it.
- **Limited testing.** It's tested only on Ubuntu 26.04 (Qt 6.10), including a GNOME Wayland desktop through
  XWayland. It hasn't been tried on Windows or macOS.
- **Wayland goes through XWayland.** On Wayland, `run.sh` starts VLC through XWayland. VLC 4's own Wayland
  OpenGL output needs an EGL feature (`EGL_KHR_display_reference`) that many systems lack. Without it, VLC falls
  back to a software output that leaves the space around the video see-through. Set `VLC_NATIVE_WAYLAND=1` to run
  native Wayland anyway.
- **Library views may be missing.** On Ubuntu 26.04 they're switched off, because the packaged
  `libmedialibrary` (0.13) is older than VLC 4 needs (0.14).

## What the patch changes

`0001-qt-vlc-redesign.patch` touches 18 files in `modules/gui/qt` (+257/−41):

- **Colours:** the redesign's VLC orange `#D37918` and `#1B1B1B` greys. The bars use `#1B1B1B` instead of
  black. VLC 4's own *accent colour* setting still works, which is the video's "choose your own colour".
- **One thin control row:**
  - A new toolbar control, **Seek Bar (inline)**: elapsed time, a thick rounded seek bar with a thin accent
    handle, then the length.
  - A new built-in toolbar style, **"VLC Redesign (Juxtopposed)"**, which is the default on a fresh setup.
    It has previous, play, next and the seek bar on the left. On the right it has the cone volume, tracks
    (subtitles and audio), settings, queue and fullscreen.
  - When the inline seek bar is in the toolbar, the separate slider row disappears.
- **Play button:** an accent-coloured pill with a dark ▶, which turns grey with ⏸ while playing.
- **Solid bars:** controls are pinned by default, as solid bars above and below the video.
- **Dark by default:** the redesign is dark-first, so VLC starts in Night mode and the welcome screen pre-selects
  *Dark*. You can still pick System or Light.
- **Title:** the top bar shows the media's name in the centre, falling back to the file name when the file has
  no title metadata.
- **First-run wizard:** VLC 4's welcome screen applies the redesign too. *Modern* picks the redesign toolbar,
  and both choices keep the bars pinned. It also fixes an upstream bug where the colour scheme picked in the
  wizard was ignored and always became *System*.

All of this goes through VLC 4's existing toolbar system. You can switch styles or rearrange the row in
**Tools → Customize Interface**, and the new seek bar is available to drag into any style.

## Build it

**1. Install the build dependencies.** On Ubuntu 26.04 (other distros: the equivalent Qt 6 and media `-dev` packages):

```bash
sudo apt install build-essential meson ninja-build cmake pkg-config flex bison nasm gettext autopoint libtool autoconf automake qt6-base-dev qt6-base-private-dev qt6-declarative-dev qt6-declarative-private-dev qt6-svg-dev qt6-shadertools-dev qt6-5compat-dev qt6-wayland-dev qt6-wayland-private-dev qml6-module-qtquick qml6-module-qtquick-controls qml6-module-qtquick-layouts qml6-module-qtquick-templates qml6-module-qtquick-window qml6-module-qtqml-workerscript qml6-module-qt5compat-graphicaleffects qml6-module-qtquick-dialogs qml6-module-qtquick-effects qml6-module-qtquick-shapes qml6-module-qtqml-models libavcodec-dev libavformat-dev libavutil-dev libswscale-dev libswresample-dev libx11-dev libxcb1-dev libxcb-shm0-dev libxcb-composite0-dev libxcb-xkb-dev libxcb-randr0-dev libxcb-damage0-dev libxcb-xfixes0-dev libxcb-keysyms1-dev libxkbcommon-dev libxkbcommon-x11-dev libxi-dev libxinerama-dev libwayland-dev wayland-protocols libegl-dev libgl-dev libgles-dev libdrm-dev libva-dev libvdpau-dev libplacebo-dev libpulse-dev libasound2-dev libpipewire-0.3-dev libdbus-1-dev libsystemd-dev libfreetype-dev libfribidi-dev libharfbuzz-dev libfontconfig-dev libass-dev libxml2-dev libgcrypt20-dev libgnutls28-dev libsqlite3-dev libarchive-dev libsecret-1-dev liba52-0.7.4-dev libmad0-dev libmpeg2-4-dev libvorbis-dev libogg-dev libopus-dev libflac-dev libtheora-dev libspeex-dev libdav1d-dev libmatroska-dev libebml-dev libdvbpsi-dev libmpg123-dev libtag-dev libsmbclient-dev libnfs-dev libbluray-dev libdvdread-dev libdvdnav-dev libcddb2-dev libmedialibrary-dev libmicrodns-dev libupnp-dev libssh2-1-dev libsrt-gnutls-dev libprotobuf-dev protobuf-compiler
```

**2. Fetch, patch and build.** This takes about 10 minutes on a 12-core machine and needs about 2 GB of disk:

```bash
vlc4/build.sh ~/vlc4-redesign
```

To try the patch on the newest VLC instead of the tested commit, run `VLC_COMMIT=master vlc4/build.sh`.

**3. Run it from the build folder.** Nothing gets installed, and it doesn't touch a VLC you already have:

```bash
vlc4/run.sh ~/vlc4-redesign video.mp4
```

### Troubleshooting

- **VLC crashes as soon as a video starts, with `wl_proxy_create_wrapper` in the backtrace.** VLC's EGL video output
  guessed the wrong display platform. `run.sh` sets `EGL_PLATFORM=x11` on X11 to prevent this; set it yourself
  if you run the binary directly.
- **See-through area around the video, or a light theme.** Make sure you start VLC with `run.sh` (see above).
  If the theme is still light, pick **Night** under the interface preferences' colour scheme.
- **Old layout.** If you already used VLC 4 (or went through its welcome screen before this fix), your saved
  toolbar wins. Pick **"VLC Redesign (Juxtopposed)"** in **Tools → Customize Interface**, and turn on
  **Pin video controls** in the preferences for the solid bars.

## Licence

The patch modifies VLC's Qt interface, so the patch itself is under **GPL-2.0-or-later**, the same as VLC's
`modules/gui/qt`. The rest of this repository is under its own licences; see the top-level README.
