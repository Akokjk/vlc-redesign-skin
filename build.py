#!/usr/bin/env python3
# Builds the VLC Redesign skins2 skins (skins/*.vlt) from Juxtopposed's Figma community design: icons are lifted from
# the design's frames, everything else is drawn from sizes and colours measured on them. Needs Python 3 and Pillow.
#
# Usage: python3 build.py [--theme dark|light|all] [--accent "#d37918"]
#        python3 build.py --src <folder with a 2x PNG export of the Figma frames>      (build from a full export)
#        python3 build.py --extract-from <same folder>                                 (refresh design/ crops)
#
# Frames used (2x export, 3840x2160): player9.png (dark playback screen), playerlight.png (light), player1.png
# (sidebar open). The repository ships only the UI strips the build reads, in design/, so a clone builds as-is.
# All coordinates below are 1x (the export is 2x; it is read at 2x and downsampled).
import argparse, os, shutil, sys, zipfile
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.join(HERE, "design")                      # bundled crops: <frame>@<x>,<y>.png
SRC = None                                                 # set by --src to read full frames instead
FONT = os.path.join(HERE, "fonts", "NotoSans-Regular.ttf")  # open-licence stand-in for the design's Inter
FRAME_SIZE = (3840, 2160)
# the regions of each 2x frame the build reads (x0, y0, x1, y1)
CROPS = {"player9.png": [(0, 0, 3840, 96), (0, 2040, 3840, 2160)],
         "playerlight.png": [(0, 0, 3840, 96), (0, 2040, 3840, 2160)],
         "player1.png": [(140, 415, 205, 480)]}

# ---- measured tokens (sampled from the 2x export) -------------------------
THEMES = {
    "dark": dict(frame="player9.png", bar=(27, 27, 27), side=(16, 15, 15), idle=(30, 29, 28), track=(9, 9, 9),
                 outline=(0, 0, 0), glyph=(143, 143, 143), glyph_hi=(225, 225, 225), hover=(42, 42, 42),
                 line=(34, 34, 34), item=(150, 150, 150), pause=(107, 107, 107), pill_glyph=(22, 22, 22),
                 vol=[(0.0, (122, 166, 19)), (0.35, (132, 150, 19)), (0.6, (146, 129, 19)), (0.85, (186, 71, 31)), (1.0, (200, 50, 41))],
                 fill=lambda acc, tr: mix((0, 0, 0), acc, 0.26), sel=(43, 33, 22)),
    "light": dict(frame="playerlight.png", bar=(171, 171, 170), side=(194, 193, 193), idle=(200, 199, 198), track=(222, 222, 222),
                  outline=(120, 120, 120), glyph=(46, 46, 46), glyph_hi=(0, 0, 0), hover=(190, 190, 189),
                  line=(160, 160, 160), item=(30, 30, 30), pause=(120, 120, 120), pill_glyph=(30, 30, 30),
                  vol=[(0.0, (171, 217, 70)), (0.35, (181, 204, 70)), (0.6, (191, 189, 70)), (0.85, (222, 120, 66)), (1.0, (226, 84, 70))],
                  fill=lambda acc, tr: mix(tr, acc, 0.35), sel=(226, 200, 170)),
}
ACCENT = (211, 121, 24)   # VLC orange from the frames  #d37918

W, H = 1280, 720          # default window
TITLE_H, CTRL_H = 41, 54
INSET = 10                # video panel inset from the window edges
SIDE_W = 340              # queue sidebar width
SEEK_L, SEEK_R = 254, 428 # seek track: left x, distance of its right end from the bar's right edge
FS_W, FS_TITLE = 1100, 30 # fullscreen controller: width, title row height
SEEK_FRAMES, VOL_FRAMES = 100, 26
SS = 4                    # supersampling for drawn shapes
K = 1                     # output scale: 1 = normal, 2 = HiDPI (set by --scale)


def mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def src(name):
    """A design frame at full 2x size: the real export with --src, else rebuilt from the bundled crops."""
    if SRC:
        p = os.path.join(SRC, name)
        if not os.path.exists(p):
            sys.exit(f"missing design export: {p}")
        return Image.open(p).convert("RGB")
    frame = Image.new("RGB", FRAME_SIZE, (0, 0, 0))
    for x0, y0, x1, y1 in CROPS[name]:
        p = os.path.join(DESIGN, f"{name[:-4]}@{x0},{y0}.png")
        if not os.path.exists(p):
            sys.exit(f"missing design crop: {p} (run with --extract-from <export folder>)")
        frame.paste(Image.open(p).convert("RGB"), (x0, y0))
    return frame


GEOMETRY = ("x", "y", "width", "height", "minwidth", "minheight", "maxwidth", "maxheight", "thickness", "ymargin", "size")


def scale_xml(xml):
    """Multiply every coordinate and size in the theme by K (the layout is written in 1x units)."""
    if K == 1:
        return xml
    import re
    xml = re.sub(r'\b(%s)="(-?\d+)"' % "|".join(GEOMETRY), lambda m: f'{m.group(1)}="{int(m.group(2)) * K}"', xml)
    return re.sub(r'points="([^"]*)"', lambda m: 'points="%s"' % re.sub(r"-?\d+", lambda n: str(int(n.group()) * K), m.group(1)), xml)


def extract(folder):
    os.makedirs(DESIGN, exist_ok=True)
    for name, boxes in CROPS.items():
        im = Image.open(os.path.join(folder, name)).convert("RGB")
        for box in boxes:
            im.crop(box).save(os.path.join(DESIGN, f"{name[:-4]}@{box[0]},{box[1]}.png"), optimize=True)
    print("wrote design crops to", DESIGN)


def half(img):
    """2x design pixels -> output pixels (a no-op for the 2x skin, which uses the design at full resolution)."""
    return img if K == 2 else img.resize((img.width // 2, img.height // 2), Image.LANCZOS)


class Skin:
    def __init__(self, theme, accent):
        self.t = dict(THEMES[theme])
        self.name = theme
        self.acc = accent
        self.acc_hi = mix(accent, (255, 255, 255), 0.18)
        self.acc_lo = mix(accent, (0, 0, 0), 0.12)
        self.fill = self.t["fill"](accent, self.t["track"])
        sfx = "-2x" if K == 2 else ""
        self.out = os.path.join(HERE, "build", theme + sfx)
        self.vlt = os.path.join(HERE, "skins", f"vlc-redesign-{theme}{sfx}.vlt")
        self.dark_frame = src("player9.png")       # icon shapes are lifted from the dark frame (best contrast)
        self.frame = src(self.t["frame"])          # logo is taken from the theme's own frame

    def save(self, img, name):
        img.save(os.path.join(self.out, name + ".png"))

    # ---- icons lifted from the export -------------------------------------
    def mask(self, cx2, cy2, size=36, frame=None, bg=(27, 27, 27), fg=(143, 143, 143)):
        box = (frame or self.dark_frame).crop((cx2 - size, cy2 - size, cx2 + size, cy2 + size))
        bl, fl = sum(bg) / 3, sum(fg) / 3
        return half(box.convert("L").point(lambda v: max(0, min(255, int((v - bl) * 255 / (fl - bl))))))

    def paint(self, m, colour, bg, hover=None):
        im = Image.new("RGB", m.size, bg)
        if hover:
            ImageDraw.Draw(im).rounded_rectangle((K, K, m.width - 1 - K, m.height - 1 - K), radius=6 * K, fill=hover)
        im.paste(colour, (0, 0, m.width, m.height), m)
        return im

    def icon(self, name, cx2, cy2, active=False):
        t, m = self.t, self.mask(cx2, cy2)
        self.save(self.paint(m, self.acc if active else t["glyph"], t["bar"]), f"{name}_up")
        self.save(self.paint(m, self.acc_hi if active else t["glyph_hi"], t["bar"], t["hover"]), f"{name}_over")
        self.save(self.paint(m, self.acc, t["bar"], t["hover"]), f"{name}_down")

    def build_icons(self):
        by = 2052  # control bar top in the 2x frame
        for name, cx in [("prev", 71), ("next", 271), ("vol", 3218), ("audio", 3502),
                         ("subs", 3586), ("prefs", 3670), ("list", 3770)]:
            self.icon(name, cx, by + 54)
        self.icon("list_on", 3770, by + 54, active=True)
        for name, cx in [("menu", 130), ("side", 206), ("min", 3576), ("max", 3648), ("full", 3720), ("close", 3792)]:
            self.icon(name, cx, 41)
        self.icon("side_on", 206, 41, active=True)
        # cone logo: shape from the frame, recoloured with the accent on this theme's bar
        cone = self.frame.crop((14, 5, 86, 77))
        bar = self.t["bar"]
        stripes = cone.convert("L")
        logo = Image.new("RGB", cone.size, bar)
        body = Image.new("L", cone.size, 0)
        body.putdata([255 if sum(abs(c - b) for c, b in zip(px, bar)) > 60 else 0 for px in cone.get_flattened_data()])
        logo.paste(self.acc, (0, 0, *cone.size), body)
        logo.paste(bar, (0, 0, *cone.size), stripes.point(lambda v: 255 if abs(v - sum(bar) / 3) < 20 else 0))
        self.save(half(logo), "logo")
        d = Image.new("RGB", (6 * K, 20 * K), bar)
        ImageDraw.Draw(d).rectangle((2 * K, 0, 3 * K - 1, 20 * K - 1), fill=self.t["line"])
        self.save(d, "tdiv")
        m = self.mask(172, 447, 24, frame=src("player1.png"), bg=(16, 15, 15))
        self.save(self.paint(m, self.t["glyph"], self.t["side"]), "item")

    # ---- drawn controls -----------------------------------------------------
    def pill(self, name, fill, glyph, w=54, h=28):
        im = Image.new("RGB", (w * SS, h * SS), self.t["bar"])
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=6 * SS, fill=fill)
        cx, cy, g = w * SS / 2, h * SS / 2, self.t["pill_glyph"]
        if glyph == "play":
            d.polygon([(cx - 4 * SS, cy - 7 * SS), (cx - 4 * SS, cy + 7 * SS), (cx + 7 * SS, cy)], fill=g)
        else:
            d.rounded_rectangle((cx - 5.5 * SS, cy - 6 * SS, cx - 1.5 * SS, cy + 6 * SS), radius=SS, fill=g)
            d.rounded_rectangle((cx + 1.5 * SS, cy - 6 * SS, cx + 5.5 * SS, cy + 6 * SS), radius=SS, fill=g)
        self.save(im.resize((w * K, h * K), Image.LANCZOS), name)

    def seek_bg(self, name, w, h=28):
        t = self.t
        strip = Image.new("RGB", (w * K, h * K * SEEK_FRAMES), t["bar"])
        for i in range(SEEK_FRAMES):
            fr = Image.new("RGB", (w * SS, h * SS), t["bar"])
            d = ImageDraw.Draw(fr)
            d.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=6 * SS, fill=t["track"])
            x = 2 + (w - 4) * i / (SEEK_FRAMES - 1)
            if x > 4:
                d.rounded_rectangle((2 * SS, 2 * SS, x * SS, (h - 2) * SS), radius=4 * SS, fill=self.fill)
            strip.paste(fr.resize((w * K, h * K), Image.LANCZOS), (0, i * h * K))
        self.save(strip, name)

    def handles(self):
        for name, col in [("handle", self.acc), ("handle_hi", self.acc_hi)]:
            im = Image.new("RGB", (8 * SS, 28 * SS), self.fill)
            ImageDraw.Draw(im).rounded_rectangle((0, 0, 8 * SS - 1, 28 * SS - 1), radius=3 * SS, fill=col)
            self.save(im.resize((8 * K, 28 * K), Image.LANCZOS), name)

    def vol_colour(self, x):
        stops = self.t["vol"]
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if x <= b:
                return mix(ca, cb, (x - a) / (b - a))
        return stops[-1][1]

    def volume_bg(self, w=89, h=28):
        """The video's 'full cone': 10px tall at the left, full height at the right, green->red fill."""
        t = self.t
        ramp = Image.new("RGB", (w * SS, h * SS))
        rd = ImageDraw.Draw(ramp)
        for x in range(ramp.width):
            rd.line([(x, 0), (x, ramp.height)], fill=self.vol_colour(x / ramp.width))
        def wedge(inset):
            m = Image.new("L", (w * SS, h * SS), 0)
            d = ImageDraw.Draw(m)
            i = inset * SS
            lt, lb = (h / 2 - 5) * SS + i, (h / 2 + 5) * SS - i
            d.polygon([(5 * SS, lt), (w * SS - 4 * SS, 1 * SS + i), (w * SS - 1 - i, 3 * SS + i),
                       (w * SS - 1 - i, h * SS - 3 * SS - i), (w * SS - 4 * SS, h * SS - 1 * SS - i), (5 * SS, lb)], fill=255)
            d.ellipse((i, lt, 10 * SS - i, lb), fill=255)
            return m
        outer, inner = wedge(0), wedge(1)
        strip = Image.new("RGB", (w * K, h * K * VOL_FRAMES), t["bar"])
        for k in range(VOL_FRAMES):
            frac = k / (VOL_FRAMES - 1)
            big = Image.new("RGB", (w * SS, h * SS), t["bar"])
            big.paste(t["outline"], (0, 0, w * SS, h * SS), outer)
            body = Image.new("RGB", big.size, t["track"] if self.name == "dark" else (136, 136, 136))
            if frac > 0:
                body.paste(ramp.crop((0, 0, int(2 * SS + (big.width - 4 * SS) * frac), big.height)), (0, 0))
            big.paste(body, (0, 0), inner)
            strip.paste(big.resize((w * K, h * K), Image.LANCZOS), (0, k * h * K))
        self.save(strip, "volbg")

    def solid(self, name, w, h, rgb):
        self.save(Image.new("RGB", (w * K, h * K), rgb), name)

    def idle_panel(self, w=64, h=64, radius=10):
        im = Image.new("RGB", (w * SS, h * SS), self.t["bar"])
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w * SS - 1, (h + radius) * SS), radius=radius * SS, fill=self.t["idle"])
        self.save(im.resize((w * K, h * K), Image.LANCZOS), "idle")

    def splash(self):
        n = 96 * K
        cone = self.dark_frame.crop((14, 5, 86, 77)).resize((n, n), Image.LANCZOS).convert("L")
        m = cone.point(lambda v: max(0, min(255, (abs(v - 27) - 6) * 8)))
        im = Image.new("RGB", (n, n), self.t["idle"])
        im.paste(mix(self.t["idle"], self.t["glyph"], 0.25), (0, 0, n, n), m)
        self.save(im, "splash")

    def build_drawn(self):
        t = self.t
        self.pill("play_up", self.acc, "play"); self.pill("play_over", self.acc_hi, "play"); self.pill("play_down", self.acc_lo, "play")
        self.pill("pause_up", t["pause"], "pause"); self.pill("pause_over", mix(t["pause"], (255, 255, 255), 0.15), "pause")
        self.pill("pause_down", mix(t["pause"], (0, 0, 0), 0.15), "pause")
        self.seek_bg("seekbg", W - SEEK_L - SEEK_R)
        self.seek_bg("seekbg_fs", FS_W - SEEK_L - SEEK_R)
        self.handles()
        self.volume_bg()
        self.solid("bar", 8, 8, t["bar"])
        self.solid("side_bg", 8, 8, t["side"])
        self.solid("line", 8, 1, t["line"])
        self.solid("edge", 4, 4, t["bar"])
        self.solid("vknob", 2, 28, t["bar"])
        self.idle_panel()
        self.splash()

    # ---- theme.xml --------------------------------------------------------
    BITMAPS = ["logo", "tdiv", "item", "seekbg", "seekbg_fs", "handle", "handle_hi", "volbg", "bar", "side_bg",
               "line", "edge", "vknob", "idle", "splash"] + [
        f"{b}_{s}" for b in ["prev", "next", "vol", "audio", "subs", "prefs", "list", "list_on", "menu", "side",
                             "side_on", "min", "max", "full", "close", "play", "pause"] for s in ("up", "over", "down")]

    def hexc(self, c):
        return "#%02X%02X%02X" % c

    @staticmethod
    def anchor(a):
        return f'lefttop="{a}" rightbottom="{a}"'

    def btn(self, name, x, y, action, tip, a):
        return (f'<Button x="{x}" y="{y}" up="{name}_up" over="{name}_over" down="{name}_down" '
                f'action="{action}" tooltiptext="{tip}" {self.anchor(a)}/>')

    def control_bar(self, cy, width, fs=False, list_icon="list", list_action="main.setLayout(sideLayout)"):
        """The video's thin bottom row: play pill on the left with prev/next around it, thick seek bar, then
        duration, cone volume, audio, subtitles, settings and queue on the right."""
        A = self.anchor
        lb, rb = ("lefttop", "lefttop") if fs else ("leftbottom", "rightbottom")
        tw = width - SEEK_L - SEEK_R
        g = self.hexc(self.t["glyph"])
        e = [f'<Image image="bar" x="0" y="{cy}" width="{width}" height="{CTRL_H}" resize="mosaic" lefttop="{lb}" rightbottom="{rb}"/>',
             self.btn("prev", 18, cy + 9, "playlist.previous()", "Previous", lb),
             f'<Checkbox x="58" y="{cy + 13}" state="vlc.isPlaying" up1="play_up" over1="play_over" down1="play_down" action1="vlc.play()" tooltiptext1="Play" '
             f'up2="pause_up" over2="pause_over" down2="pause_down" action2="vlc.pause()" tooltiptext2="Pause" {A(lb)}/>',
             self.btn("next", 118, cy + 9, "playlist.next()", "Next", lb),
             f'<Text font="time" x="177" y="{cy + 18}" width="72" text="$T" color="{g}" scrolling="none" {A(lb)}/>',
             f'<Slider value="time" x="{SEEK_L}" y="{cy + 13}" points="(4,14),({tw - 4},14)" thickness="28" up="handle" over="handle_hi" '
             f'down="handle_hi" tooltiptext="$T / $D" lefttop="{lb}" rightbottom="{rb}">'
             f'<SliderBackground image="{"seekbg_fs" if fs else "seekbg"}" nbhoriz="1" nbvert="{SEEK_FRAMES}"/></Slider>',
             f'<Text font="time" x="{width - 414}" y="{cy + 18}" width="72" text="$D" color="{g}" scrolling="none" {A(rb)}/>',
             f'<Checkbox x="{width - 329}" y="{cy + 9}" state="vlc.isMute" up1="vol_up" over1="vol_over" down1="vol_down" action1="vlc.mute()" tooltiptext1="Mute" '
             f'up2="vol_down" over2="vol_over" down2="vol_up" action2="vlc.mute()" tooltiptext2="Unmute" {A(rb)}/>',
             f'<Slider value="volume" x="{width - 292}" y="{cy + 13}" points="(1,14),(88,14)" thickness="28" up="vknob" '
             f'tooltiptext="Volume $V%" {A(rb)}><SliderBackground image="volbg" nbhoriz="1" nbvert="{VOL_FRAMES}"/></Slider>',
             self.btn("audio", width - 187, cy + 9, "dialogs.audioPopup()", "Audio tracks and output", rb),
             self.btn("subs", width - 145, cy + 9, "dialogs.videoPopup()", "Subtitle and video tracks", rb),
             self.btn("prefs", width - 103, cy + 9, "dialogs.prefs()", "Settings", rb)]
        if fs:
            e.append(self.btn("full", width - 53, cy + 9, "vlc.fullscreen()", "Leave fullscreen", rb))
        else:
            e.append(self.btn(list_icon, width - 53, cy + 9, list_action, "Queue", rb))
        return e

    def layout(self, lid, with_side):
        t, A, g = self.t, self.anchor, self.hexc(self.t["glyph"])
        vx = SIDE_W + INSET if with_side else INSET
        vy, vb = TITLE_H, H - CTRL_H
        vw = W - vx - INSET
        other = "mainLayout" if with_side else "sideLayout"
        sh = H - TITLE_H - CTRL_H - 78
        e = [f'<Image image="bar" x="0" y="0" width="{W}" height="{H}" resize="mosaic" lefttop="lefttop" rightbottom="rightbottom"/>']
        if with_side:
            e += [f'<Image image="side_bg" x="0" y="{TITLE_H}" width="{SIDE_W}" height="{H - TITLE_H - CTRL_H}" resize="mosaic" lefttop="lefttop" rightbottom="leftbottom"/>',
                  f'<Text font="head" x="20" y="{TITLE_H + 16}" width="{SIDE_W - 40}" text="Queue" color="{g}" {A("lefttop")}/>',
                  f'<Image image="line" x="20" y="{TITLE_H + 56}" width="{SIDE_W - 40}" height="1" resize="scale" {A("lefttop")}/>',
                  f'<Playtree id="playtree" x="14" y="{TITLE_H + 66}" width="{SIDE_W - 28}" height="{sh}" font="listfont" itemimage="item" '
                  f'fgcolor="{self.hexc(t["item"])}" playcolor="{self.hexc(self.acc)}" bgcolor1="{self.hexc(t["side"])}" '
                  f'bgcolor2="{self.hexc(t["side"])}" selcolor="{self.hexc(t["sel"])}" flat="true" lefttop="lefttop" rightbottom="leftbottom">'
                  f'<Slider x="{SIDE_W - 34}" y="0" width="6" height="{sh}" points="(3,3),(3,{sh - 3})" thickness="6" '
                  f'up="vknob" value="playtree.slider" lefttop="lefttop" rightbottom="leftbottom"/></Playtree>']
        e += [f'<Image image="idle" x="{vx}" y="{vy}" width="{vw}" height="{vb - vy}" resize="scale" lefttop="lefttop" rightbottom="rightbottom"/>',
              f'<Image image="splash" x="{vx + vw // 2 - 48}" y="{(vy + vb) // 2 - 48}" {A("lefttop")} xkeepratio="true" ykeepratio="true"/>',
              f'<Video id="video_{lid}" x="{vx}" y="{vy}" width="{vw}" height="{vb - vy}" autoresize="false" visible="vlc.hasVout" lefttop="lefttop" rightbottom="rightbottom"/>',
              # title bar: menu, title, window buttons; fullscreen lives up here as the video suggests
              f'<Image image="bar" x="0" y="0" width="{W}" height="{TITLE_H}" resize="mosaic" action="move" action2="main.maximize()" lefttop="lefttop" rightbottom="righttop"/>',
              f'<Image image="logo" x="7" y="2" action="move" {A("lefttop")}/>',
              self.btn("menu", 47, 2, "dialogs.popup()", "Menu", "lefttop"),
              self.btn("side_on" if with_side else "side", 85, 2, f"main.setLayout({other})", "Queue sidebar", "lefttop"),
              f'<Image image="tdiv" x="124" y="10" {A("lefttop")}/>',
              f'<Text font="title" x="160" y="11" width="{W - 320}" text="$N" color="{g}" alignment="center" scrolling="none" lefttop="lefttop" rightbottom="righttop"/>',
              self.btn("min", W - 148, 2, "vlc.minimize()", "Minimize", "righttop"),
              f'<Checkbox x="{W - 112}" y="2" state="main.isMaximized" up1="max_up" over1="max_over" down1="max_down" action1="main.maximize()" tooltiptext1="Maximize" '
              f'up2="max_up" over2="max_over" down2="max_down" action2="main.unmaximize()" tooltiptext2="Restore" {A("righttop")}/>',
              self.btn("full", W - 76, 2, "vlc.fullscreen()", "Fullscreen", "righttop"),
              self.btn("close", W - 40, 2, "vlc.quit()", "Quit", "righttop")]
        e += self.control_bar(H - CTRL_H, W, list_icon="list_on" if with_side else "list", list_action=f"main.setLayout({other})")
        e += [f'<Image image="edge" x="0" y="{H - 3}" width="{W - 12}" height="3" resize="scale" action="resizeS" lefttop="leftbottom" rightbottom="rightbottom"/>',
              f'<Image image="edge" x="{W - 6}" y="{TITLE_H}" width="6" height="{H - TITLE_H - CTRL_H}" resize="scale" action="resizeE" lefttop="righttop" rightbottom="rightbottom"/>',
              f'<Image image="edge" x="{W - 12}" y="{H - 12}" width="12" height="12" resize="scale" action="resizeSE" {A("rightbottom")}/>']
        return f'    <Layout id="{lid}" width="{W}" height="{H}" minwidth="900" minheight="420">\n      ' + "\n      ".join(e) + "\n    </Layout>"

    def fs_layout(self):
        """Fullscreen controller: keeps the title visible above the controls; skins2 shows it when the mouse moves
        in fullscreen and hides it again when the mouse rests."""
        g, A = self.hexc(self.t["glyph"]), self.anchor
        e = [f'<Image image="bar" x="0" y="0" width="{FS_W}" height="{FS_TITLE}" resize="mosaic" {A("lefttop")}/>',
             f'<Image image="line" x="12" y="{FS_TITLE - 1}" width="{FS_W - 24}" height="1" resize="scale" {A("lefttop")}/>',
             f'<Text font="title" x="16" y="7" width="{FS_W - 32}" text="$N" color="{g}" alignment="center" scrolling="none" {A("lefttop")}/>']
        e += self.control_bar(FS_TITLE, FS_W, fs=True)
        h = FS_TITLE + CTRL_H
        return (f'    <Layout id="fscLayout" width="{FS_W}" height="{h}" minwidth="{FS_W}" maxwidth="{FS_W}" minheight="{h}" maxheight="{h}">\n      '
                + "\n      ".join(e) + "\n    </Layout>")

    def theme_xml(self):
        bitmaps = "\n".join(f'  <Bitmap id="{b}" file="{b}.png" alphacolor="#FF00FF"/>' for b in self.BITMAPS)
        return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE Theme PUBLIC "-//VideoLAN//DTD VLC Skins V2.0//EN" "skin.dtd">
<!-- VLC Redesign ({self.name}): skins2 theme generated by build.py from the Figma community file's 2x export. -->
<Theme version="2.0" magnet="9" alpha="255" movealpha="235">
  <ThemeInfo name="VLC Redesign ({self.name})" author="Design: Juxtopposed. Skin: github.com/Akokjk/vlc-redesign-skin" webpage="https://github.com/Akokjk/vlc-redesign-skin"/>
{bitmaps}
  <Font id="title" file="font.ttf" size="13"/>
  <Font id="time" file="font.ttf" size="13"/>
  <Font id="head" file="font.ttf" size="17"/>
  <Font id="listfont" file="font.ttf" size="14"/>
  <Window id="main" x="60" y="60" dragdrop="true" playondrop="true">
{self.layout("mainLayout", False)}
{self.layout("sideLayout", True)}
  </Window>
  <Window id="fullscreenController" position="South" ymargin="24" visible="false">
{self.fs_layout()}
  </Window>
</Theme>
"""

    def build(self):
        shutil.rmtree(self.out, ignore_errors=True)
        os.makedirs(self.out)
        self.build_icons()
        self.build_drawn()
        shutil.copy(FONT, os.path.join(self.out, "font.ttf"))
        with open(os.path.join(self.out, "theme.xml"), "w") as f:
            f.write(scale_xml(self.theme_xml()))
        if os.path.exists(self.vlt):
            os.remove(self.vlt)
        with zipfile.ZipFile(self.vlt, "w", zipfile.ZIP_DEFLATED) as z:
            for n in sorted(os.listdir(self.out)):
                z.write(os.path.join(self.out, n), n)
        print("wrote", self.vlt, os.path.getsize(self.vlt), "bytes,", len(os.listdir(self.out)), "files")


def main():
    ap = argparse.ArgumentParser(description="Build the VLC Redesign skins2 skins.")
    ap.add_argument("--theme", choices=["dark", "light", "all"], default="all")
    ap.add_argument("--accent", default="#d37918", help="accent colour (the video's 'choose your own colour'), e.g. #3b82f6")
    ap.add_argument("--scale", choices=["1", "2", "all"], default="1", help="1 = normal (default), 2 = experimental HiDPI/4K, all = both")
    ap.add_argument("--src", help="folder with a full 2x PNG export of the Figma frames (default: bundled design/ crops)")
    ap.add_argument("--extract-from", metavar="FOLDER", help="refresh design/ crops from a full export, then exit")
    a = ap.parse_args()
    if a.extract_from:
        extract(a.extract_from)
        return
    global SRC
    SRC = a.src
    os.makedirs(os.path.join(HERE, "skins"), exist_ok=True)
    h = a.accent.lstrip("#")
    if len(h) != 6:
        sys.exit("--accent must look like #rrggbb")
    accent = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    global K
    for scale in ([1, 2] if a.scale == "all" else [int(a.scale)]):
        K = scale
        for theme in (["dark", "light"] if a.theme == "all" else [a.theme]):
            Skin(theme, accent).build()


if __name__ == "__main__":
    main()
