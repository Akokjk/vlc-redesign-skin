# VLC Redesign skin

Brings [Juxtopposed](https://www.youtube.com/@juxtopposed)'s VLC redesign to the VLC you use, in two forms:

- **VLC 3: a skin.** Load a `.vlt` file in stock VLC 3. Dark and light, Linux and Windows, no rebuild. That's
  this page.
- **VLC 4: a patch.** VLC 4 has no skins, so [`vlc4/`](vlc4/) is a patch to VLC 4's own interface, with a script
  that builds it. See the [VLC 4 README](vlc4/README.md).

![Dark skin playing a video](screenshots/dark-playing.png)

> **All design credit goes to Juxtopposed.** This is a fan-made port of their redesign. It isn't made or endorsed by
> them or by VideoLAN.
>
> - Video: [I Redesigned VLC After 25 Years](https://www.youtube.com/watch?v=ERFeOgqk324)
> - Design file: [VLC Redesign (Community) on Figma](https://www.figma.com/design/kVnsjRiL4orqjniYD9sBL1/VLC-Redesign--Community-)
>
> If you like the redesign, watch the video and support the creator.

## ⚠️ It might not be perfect

This is an unofficial, best-effort port. VLC's skin engine (skins2) can rearrange and restyle controls, but it can't
add features. Expect some rough edges:

- It recreates the **player screen** of the design: the title bar, video area, bottom control row and queue sidebar.
  Most of the redesign needs VLC's own code to change. That covers the library and homepage, subtitle timeline,
  settings sidebar and presets, seek thumbnails, picture-in-picture, bookmarks and the new settings screens.
  A skin can't add those.
- The design uses the Inter font; the skin ships **Noto Sans** (open licence) as a close stand-in.
- Sizes, colours and icons were measured from the design's exported frames by a script, so a few pixels may be off.
- The **fullscreen controller** (title plus controls, shown when you move the mouse in fullscreen) has not been seen
  on screen in testing.
- Tested on **VLC 3.0.24 on Ubuntu (snap, GNOME/XWayland)**. Windows should work, because skins2 is cross-platform,
  but it hasn't been tested there. skins2 doesn't exist on macOS, and **VLC 4 drops skins2**.

Issues and pull requests are welcome.

| Dark, queue open | Light |
|---|---|
| ![Queue sidebar](screenshots/dark-queue.png) | ![Light skin](screenshots/light-playing.png) |

**VLC 4 with the patch** ([details](vlc4/README.md)):

![VLC 4 with the redesign patch](screenshots/vlc4-playing.png)

## Install

1. Download a skin from [`skins/`](skins/) or the
   [latest release](https://github.com/Akokjk/vlc-redesign-skin/releases/latest):
   - `vlc-redesign-dark.vlt`
   - `vlc-redesign-light.vlt`
2. In VLC, go to **Tools → Preferences → Interface**.
3. Under *Look and feel*, choose **Use custom skin** and set *Skin resource file* to the `.vlt` you downloaded.
4. Click **Save** and restart VLC.

To try it once without changing any settings:

```bash
vlc -I skins2 --skins2-last=/path/to/vlc-redesign-dark.vlt
```

### Switch back to the normal VLC look

1. Right-click the skin window, or click **⋯** in its title bar.
2. Go to **Tools → Preferences**, choose **Use native style**, click **Save**, and restart VLC.

If anything goes wrong, start VLC once with `vlc -I qt` and change the setting there.

## What you get

Following the video's choices:

- **One thin control row** at the bottom that doesn't cover much of the video.
  - **Play/pause:** stays on the left and gets a bit bigger: an orange ▶, or a grey ⏸ while playing. Previous and next sit around it.
  - **Seek bar:** a thick bar with an orange fill and handle.
  - **Volume:** a **cone-shaped** control that runs from green to red, like VLC's classic one.
  - **Right-hand buttons:**
    - **Audio:** audio tracks and output device.
    - **Subtitles:** subtitle and video tracks.
    - **Settings.**
    - **Queue.**
- **Title bar:** the cone, a single **⋯** menu (VLC's full menu, replacing the duplicated menu bar), the media title
  in the centre, and **fullscreen** next to the window buttons.
- **Queue sidebar** next to the video, so you never have to leave it. It's called "Queue" rather than "Playlist",
  as the video argues.
- **Fullscreen controller:** move the mouse in fullscreen to see the title and controls; they hide again when you stop.
- **Light and dark themes**, plus **any accent colour** you like (see below).

## Build it yourself / change the accent colour

You need Python 3 and [Pillow](https://pypi.org/project/pillow/) (`pip install pillow`).

```bash
python3 build.py                       # rebuilds skins/vlc-redesign-dark.vlt and -light.vlt
python3 build.py --accent "#3b82f6"    # same skins in blue (any #rrggbb)
python3 build.py --theme light         # just one theme
python3 build.py --scale 2             # experimental: double-size skins for 4K/HiDPI screens (untested in VLC)
```

`build.py` draws every bitmap and writes the skin XML. It reads the design from the small UI crops in
[`design/`](design/). Those are taken from a 2x PNG export of the Figma frames `player9`, `playerlight` and `player1`.

To work from your own export of the Figma file:
- `python3 build.py --src <export folder>` builds from the full frames.
- `python3 build.py --extract-from <export folder>` refreshes `design/`.

Things worth knowing if you edit the skin (skins2 quirks found along the way):
- Don't set `width` or `height` on a `<Slider>`; it rescales the slider's background.
- Never name a bitmap `none`; that word is reserved.
- Font ids must not reuse bitmap ids.
- skins2 blends semi-transparent pixels against black, so the controls are drawn opaque on the bar colour.

## Credits and licences

- **Design:** © [Juxtopposed](https://www.youtube.com/@juxtopposed), from
  [VLC Redesign (Community)](https://www.figma.com/design/kVnsjRiL4orqjniYD9sBL1/VLC-Redesign--Community-) and
  [the video](https://www.youtube.com/watch?v=ERFeOgqk324). It's used with credit, as a Figma Community file.
  The icons and the crops in `design/` come from that file.
- **Font:** Noto Sans, © Google, [SIL Open Font License 1.1](fonts/OFL.txt).
- **VLC and the traffic-cone logo** are trademarks of VideoLAN. This project is not affiliated with VideoLAN.
  Please [donate to VideoLAN](https://www.videolan.org/contribute.html) if you can.
- **Build script and skin XML:** [MIT](LICENSE).
- **VLC 4 patch** (`vlc4/0001-qt-vlc-redesign.patch`): GPL-2.0-or-later, like the VLC code it modifies.
