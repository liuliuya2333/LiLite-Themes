#!/usr/bin/env python3
"""Draw mock phone screens of a LiLite theme, light and dark, to judge how it looks.

    python preview.py <pack.lilitetheme | unpacked folder> [-o outdir] [--scale 2]

Writes <outdir>/<id>-light.png and <id>-dark.png. Each sheet holds three 430 × 932 pt phones:
首页 (header art, search capsule, channel bar, cards, floating tab bar), 我的 (account header as
a card or fullBleed) and 视频详情 (player bar, comment panel, the pack's illustration and strip
frames). It is a mock, not the app: sizes and system materials are approximated. Needs Pillow.
"""
import argparse
import importlib.util
import io
import math
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("lilite_validate_pack", HERE / "validate_pack.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)

from PIL import Image, ImageDraw, ImageFont, ImageFilter  # noqa: E402

W, H = 430, 932
STATUS = 59
HEADER = STATUS + 50 + 44
FONT_PATHS = [
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0, 1),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0, 0),
    ("/System/Library/Fonts/STHeiti Light.ttc", 0, 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2, 2),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 2, 2),
    ("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 0, 0),
    ("C:/Windows/Fonts/msyh.ttc", 0, 1),
    ("C:/Windows/Fonts/simhei.ttf", 0, 0),
]
# layout.font "serif": the app switches SwiftUI's font design; Chinese text follows a song face.
SERIF_PATHS = [
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 6, 1),
    ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 2, 2),
    ("/usr/share/fonts/noto-cjk/NotoSerifCJK-Regular.ttc", 2, 2),
    ("C:/Windows/Fonts/simsun.ttc", 0, 0),
]
SYSTEM = {
    "light": {"accent": "#007AFF", "page": "#F2F2F7", "card": "#FFFFFF", "text": "#000000",
              "secondaryText": "#3C3C4399", "separator": "#3C3C434A", "commentPage": "#FFFFFF",
              "tabBackground": "#FAFAFAD0", "feed": "#FFFFFF"},
    "dark": {"accent": "#0A84FF", "page": "#000000", "card": "#1C1C1E", "text": "#FFFFFF",
             "secondaryText": "#EBEBF599", "separator": "#54545899", "commentPage": "#000000",
             "tabBackground": "#2A2A2DD0", "feed": "#000000"},
}
COVERS = [((92, 120, 150), (40, 60, 90)), ((196, 140, 98), (120, 70, 50)), ((110, 150, 110), (50, 80, 60)),
          ((150, 110, 160), (70, 50, 90)), ((210, 190, 120), (130, 100, 60)), ((100, 140, 170), (170, 90, 80))]
TITLES = ["【4K】海边日落延时摄影，治愈三分钟", "一口气看完这部经典动画的幕后故事", "自制家常菜：十分钟搞定晚饭",
          "城市夜骑 Vlog｜沿江骑行二十公里", "钢琴即兴：雨天的午后", "新手也能看懂的机械键盘入门"]


class Fonts:
    def __init__(self, scale, override=None, serif=False):
        self.scale = scale
        self.path, self.regular, self.bold = None, 0, 0
        candidates = [(override, 0, 0)] if override else []
        for path, regular, bold in candidates + (SERIF_PATHS if serif else []) + FONT_PATHS:
            if path and Path(path).exists():
                self.path, self.regular, self.bold = path, regular, bold
                break
        self.cache = {}

    def get(self, size, bold=False):
        key = (size, bold)
        if key not in self.cache:
            if self.path:
                try:
                    self.cache[key] = ImageFont.truetype(self.path, int(size * self.scale),
                                                         index=self.bold if bold else self.regular)
                except OSError:
                    self.cache[key] = ImageFont.truetype(self.path, int(size * self.scale))
            else:
                self.cache[key] = ImageFont.load_default()
        return self.cache[key]


def rgba(hex_value):
    r, g, b, a = V.rgba(hex_value)
    return (r, g, b, int(round(a * 255)))


class Theme:
    def __init__(self, source):
        source = Path(source)
        if source.is_dir():
            files = {}
            for p in [source / "theme.json"] + sorted((source / "assets").glob("*")):
                if p.is_file():
                    files[str(p.relative_to(source)).replace("\\", "/")] = p.read_bytes()
        else:
            data = source.read_bytes()
            if V.is_manifest(data):
                files = {"theme.json": data[3:] if data.startswith(b"\xef\xbb\xbf") else data}
            else:
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    files = {n: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
        self.files = files
        errors = []
        raw = V.load_json(files["theme.json"], [])
        self.raw = raw
        self.m = V.parse_manifest(raw, errors)
        if self.m is None:
            raise SystemExit("theme.json 无法解析：" + "；".join(errors))
        self.images_cache = {}

    def palette(self, mode):
        return self.m.light if mode == "light" else self.m.dark

    def color(self, mode, key, fallback=None):
        value = self.palette(mode).get(key)
        if value:
            return rgba(value)
        if fallback is None:
            return None
        if isinstance(fallback, str) and fallback.startswith("#"):
            return rgba(fallback)
        return rgba(SYSTEM[mode][fallback])

    def image_path(self, key, mode):
        return (self.m.dark_images if mode == "dark" else self.m.images).get(key)

    def load(self, path):
        if not path or path not in self.files or not path.endswith(".png"):
            return None
        if path not in self.images_cache:
            try:
                self.images_cache[path] = Image.open(io.BytesIO(self.files[path])).convert("RGBA")
            except Exception:
                self.images_cache[path] = None
        return self.images_cache[path]

    def image(self, key, mode):
        return self.load(self.image_path(key, mode))

    def icon(self, key):
        row = self.m.icons.get(key)
        if not row:
            return None, True
        return self.load(row[0]), row[1]


class Canvas:
    def __init__(self, width, height, scale, fonts, ground):
        self.s = scale
        self.im = Image.new("RGBA", (int(width * scale), int(height * scale)), ground)
        self.fonts = fonts

    def px(self, v):
        return int(round(v * self.s))

    def box(self, x0, y0, x1, y1):
        return (self.px(x0), self.px(y0), self.px(x1), self.px(y1))

    def layer(self):
        return Image.new("RGBA", self.im.size, (0, 0, 0, 0))

    def put(self, layer):
        self.im = Image.alpha_composite(self.im, layer)

    def rect(self, x0, y0, x1, y1, fill, radius=0, outline=None, width=1):
        if fill is None and outline is None:
            return
        layer = self.layer()
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=self.px(radius), fill=fill,
                            outline=outline, width=max(1, self.px(width)) if outline else 0)
        self.put(layer)

    def ellipse(self, x0, y0, x1, y1, fill, outline=None, width=1):
        layer = self.layer()
        ImageDraw.Draw(layer).ellipse(self.box(x0, y0, x1, y1), fill=fill, outline=outline,
                                      width=self.px(width) if outline else 0)
        self.put(layer)

    def line(self, points, fill, width=1):
        layer = self.layer()
        ImageDraw.Draw(layer).line([(self.px(x), self.px(y)) for x, y in points], fill=fill, width=max(1, self.px(width)))
        self.put(layer)

    def text(self, x, y, value, size, fill, bold=False, anchor="la"):
        layer = self.layer()
        ImageDraw.Draw(layer).text((self.px(x), self.px(y)), value, font=self.fonts.get(size, bold), fill=fill, anchor=anchor)
        self.put(layer)

    def text_width(self, value, size, bold=False):
        return self.fonts.get(size, bold).getlength(value) / self.s

    def paste(self, image, x0, y0, x1, y1, mask=None, mode="fill"):
        """Draw image into the box: fill = aspect fill + centre crop, fit = aspect fit."""
        bw, bh = self.px(x1) - self.px(x0), self.px(y1) - self.px(y0)
        if bw <= 0 or bh <= 0:
            return
        iw, ih = image.size
        if mode == "fill":
            scale = max(bw / iw, bh / ih)
        else:
            scale = min(bw / iw, bh / ih)
        nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
        resized = image.resize((nw, nh), Image.LANCZOS)
        tile = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        tile.paste(resized, ((bw - nw) // 2, (bh - nh) // 2), resized)
        if mask is not None:
            alpha = tile.getchannel("A")
            from PIL import ImageChops
            tile.putalpha(ImageChops.multiply(alpha, mask.resize((bw, bh))))
        layer = self.layer()
        layer.paste(tile, (self.px(x0), self.px(y0)), tile)
        self.put(layer)

    def clip_paste(self, image, x0, y0, x1, y1, radius):
        bw, bh = self.px(x1) - self.px(x0), self.px(y1) - self.px(y0)
        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=self.px(radius), fill=255)
        self.paste(image, x0, y0, x1, y1, mask=mask)


def tinted(image, color):
    solid = Image.new("RGBA", image.size, color[:3] + (255,))
    alpha = image.getchannel("A")
    if color[3] < 255:
        alpha = alpha.point(lambda a: a * color[3] // 255)
    solid.putalpha(alpha)
    return solid


def vertical_mask(height_px, width_px, stops):
    """An L mask from top to bottom through (position, value) stops."""
    column = Image.new("L", (1, height_px))
    for y in range(height_px):
        t = y / max(1, height_px - 1)
        value = stops[-1][1]
        for (p0, v0), (p1, v1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                value = v0 + (v1 - v0) * ((t - p0) / (p1 - p0) if p1 > p0 else 1)
                break
        column.putpixel((0, y), int(round(value)))
    return column.resize((width_px, height_px))


def horizontal_mask(height_px, width_px, side_px):
    row = Image.new("L", (width_px, 1))
    for x in range(width_px):
        edge = min(x, width_px - 1 - x)
        row.putpixel((x, 0), int(255 * min(1.0, edge / max(1, side_px))))
    return row.resize((width_px, height_px))


def mul(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


def solid(color, mode):
    """A colour flattened over the window's own white or black."""
    base = (255, 255, 255) if mode == "light" else (0, 0, 0)
    a = color[3] / 255.0
    return tuple(int(round(color[k] * a + base[k] * (1 - a))) for k in range(3)) + (255,)


def list_ground(c, theme, mode, page):
    """page.background (fixed, aspect fill) under the page colour, as the list pages draw it."""
    wallpaper = theme.image("page.background", mode)
    if wallpaper is not None:
        c.paste(wallpaper, 0, 0, W, H)
        c.rect(0, 0, W, H, page)


def card_box(c, theme, mode, x0, y0, x1, y1, card, radius=12):
    """A grouped card: solid in the card colour, or frosted material tinted with it (layout.cards glass)."""
    if theme.m.layout.get("cards") != "glass":
        c.rect(x0, y0, x1, y1, card, radius=radius)
        return
    box = c.box(x0, y0, x1, y1)
    blurred = c.im.crop(box).filter(ImageFilter.GaussianBlur(c.px(18)))
    mask = Image.new("L", blurred.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, blurred.size[0] - 1, blurred.size[1] - 1), radius=c.px(radius), fill=255)
    layer = c.layer()
    layer.paste(blurred, box[:2], mask)
    c.put(layer)
    c.rect(x0, y0, x1, y1, card, radius=radius)
    edge = (255, 255, 255, 120) if mode == "light" else (255, 255, 255, 40)
    c.rect(x0, y0, x1, y1, None, radius=radius, outline=edge, width=0.7)


# --- glyphs (stand-ins for SF Symbols) ------------------------------------------------------

def glyph(c, name, cx, cy, size, color, filled=False):
    s = size / 2.0
    w = max(1.2, size / 12.0)
    if name == "magnifier":
        c.ellipse(cx - s * 0.75, cy - s * 0.75, cx + s * 0.35, cy + s * 0.35, None, outline=color, width=w)
        c.line([(cx + s * 0.25, cy + s * 0.25), (cx + s * 0.8, cy + s * 0.8)], color, w * 1.2)
    elif name == "bell":
        c.rect(cx - s * 0.55, cy - s * 0.6, cx + s * 0.55, cy + s * 0.45, color if filled else None, radius=s * 0.5,
               outline=None if filled else color, width=w)
        c.line([(cx - s * 0.8, cy + s * 0.45), (cx + s * 0.8, cy + s * 0.45)], color, w)
        c.ellipse(cx - s * 0.18, cy + s * 0.55, cx + s * 0.18, cy + s * 0.85, color)
    elif name == "home":
        c.rect(cx - s * 0.85, cy - s * 0.6, cx + s * 0.85, cy + s * 0.6, color if filled else None, radius=s * 0.2,
               outline=None if filled else color, width=w)
        c.line([(cx - s * 0.2, cy - s * 0.3), (cx - s * 0.2, cy + s * 0.3), (cx + s * 0.35, cy), (cx - s * 0.2, cy - s * 0.3)],
               (255, 255, 255, 255) if filled else color, w)
    elif name == "people":
        for dx, r in ((-0.35, 0.3), (0.4, 0.25)):
            c.ellipse(cx + s * dx - s * r, cy - s * 0.65, cx + s * dx + s * r, cy - s * 0.65 + 2 * s * r,
                      color if filled else None, outline=None if filled else color, width=w)
        c.rect(cx - s * 0.85, cy + s * 0.05, cx + s * 0.15, cy + s * 0.7, color if filled else None, radius=s * 0.3,
               outline=None if filled else color, width=w)
        c.rect(cx + s * 0.1, cy + s * 0.1, cx + s * 0.85, cy + s * 0.6, color if filled else None, radius=s * 0.25,
               outline=None if filled else color, width=w)
    elif name == "person":
        c.ellipse(cx - s * 0.9, cy - s * 0.9, cx + s * 0.9, cy + s * 0.9, color if filled else None,
                  outline=None if filled else color, width=w)
        inner = (255, 255, 255, 230) if filled else color
        c.ellipse(cx - s * 0.3, cy - s * 0.5, cx + s * 0.3, cy + s * 0.1, inner)
        c.rect(cx - s * 0.5, cy + s * 0.2, cx + s * 0.5, cy + s * 0.6, inner, radius=s * 0.25)
    elif name == "chevron":
        c.line([(cx - s * 0.25, cy - s * 0.5), (cx + s * 0.25, cy), (cx - s * 0.25, cy + s * 0.5)], color, w)
    elif name == "play":
        c.line([(cx - s * 0.4, cy - s * 0.6), (cx - s * 0.4, cy + s * 0.6), (cx + s * 0.6, cy), (cx - s * 0.4, cy - s * 0.6)], color, w * 1.5)
    elif name == "dots":
        for dx in (-0.6, 0, 0.6):
            c.ellipse(cx + s * dx - s * 0.13, cy - s * 0.13, cx + s * dx + s * 0.13, cy + s * 0.13, color)


def draw_icon(c, theme, key, fallback, cx, cy, size, color, filled=False, template_color=None):
    image, template = theme.icon(key) if key else (None, True)
    if image is not None:
        side = size
        img = tinted(image, template_color or color) if template else image
        c.paste(img, cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2, mode="fit")
    else:
        glyph(c, fallback, cx, cy, size * 0.9, color, filled)


# --- shared pieces ----------------------------------------------------------------------------

def status_bar(c, mode, y=0, color=None):
    ink = color or ((0, 0, 0, 255) if mode == "light" else (255, 255, 255, 255))
    c.text(75, y + 30, "9:41", 17, ink, bold=True, anchor="mm")
    c.rect(W / 2 - 63, y + 11, W / 2 + 63, y + 48, (0, 0, 0, 255), radius=18.5)
    c.rect(W - 62, y + 23, W - 36, y + 36, None, radius=4, outline=ink, width=1.2)
    c.rect(W - 59.5, y + 25.5, W - 41, y + 33.5, ink, radius=2)
    for i, h in enumerate((4, 6, 8, 10)):
        c.rect(W - 98 + i * 5, y + 35 - h, W - 95 + i * 5, y + 35, ink, radius=1)


def tab_bar(c, theme, mode, selected):
    p = theme.palette(mode)
    tabs = [("home", "首页", "home"), ("dynamics", "动态", "people")]
    if "tab.messages.normal" in theme.m.icons or "tab.messages.selected" in theme.m.icons:
        tabs.append(("messages", "消息", "bell"))
    tabs.append(("mine", "我的", "person"))
    hidden = theme.m.layout.get("tabLabels") == "hidden"
    y0, y1 = H - 34 - 62, H - 34
    x0, x1 = 20, W - 20 - 62 - 12
    shadow = (0, 0, 0, 40 if mode == "light" else 120)
    c.rect(x0, y0 + 2, x1, y1 + 4, shadow, radius=31)
    c.rect(W - 20 - 62, y0 + 2, W - 20, y1 + 4, shadow, radius=31)
    back = theme.color(mode, "tabBackground", "tabBackground")
    c.rect(x0, y0, x1, y1, back, radius=31)
    c.rect(W - 20 - 62, y0, W - 20, y1, back, radius=31)
    art = theme.image("tab.background", mode)
    if art is not None:
        c.clip_paste(art, x0, y0, x1, y1, 31)
        c.clip_paste(art, W - 20 - 62, y0, W - 20, y1, 31)
    edge = (255, 255, 255, 90) if mode == "dark" else (0, 0, 0, 25)
    c.rect(x0, y0, x1, y1, None, radius=31, outline=edge, width=0.6)
    c.rect(W - 20 - 62, y0, W - 20, y1, None, radius=31, outline=edge, width=0.6)
    accent = theme.color(mode, "accent", "accent")
    normal_icon = theme.color(mode, "tabIcon", "text")
    selected_icon = theme.color(mode, "tabSelectedIcon") or accent
    normal_text = theme.color(mode, "tabText", "text")
    selected_text = theme.color(mode, "tabSelectedText") or accent
    slot = (x1 - x0 - 8) / len(tabs)
    for i, (tab, title, fallback) in enumerate(tabs):
        cx = x0 + 4 + slot * (i + 0.5)
        on = tab == selected
        if on:
            lens = (0, 0, 0, 22) if mode == "light" else (255, 255, 255, 30)
            c.rect(cx - slot / 2 + 2, y0 + 4, cx + slot / 2 - 2, y1 - 4, lens, radius=27)
        key = "tab.%s.%s" % (tab, "selected" if on else "normal")
        icon_y = (y0 + y1) / 2 if hidden else y0 + 22
        size = 30 if hidden else 25
        draw_icon(c, theme, key, fallback, cx, icon_y, size, selected_icon if on else normal_icon, filled=on)
        if not hidden:
            c.text(cx, y0 + 46, title, 10, selected_text if on else normal_text, bold=on, anchor="mm")
    sx = W - 20 - 31
    draw_icon(c, theme, "tab.search.normal", "magnifier", sx, (y0 + y1) / 2, 26, normal_icon)


def header_row_items(c, theme, mode, top):
    text = theme.color(mode, "text", "text")
    secondary = theme.color(mode, "secondaryText", "secondaryText")
    fore = theme.color(mode, "homeForeground") or text
    y = top + 2 + 22
    c.ellipse(16, y - 17, 50, y + 17, secondary[:3] + (60,))
    glyph(c, "person", 33, y, 30, fore)
    search = theme.color(mode, "homeSearchBackground") or ((255, 255, 255, 170) if mode == "light" else (255, 255, 255, 36))
    c.rect(60, y - 18, W - 60, y + 18, search, radius=18)
    hint = theme.color(mode, "homeSearchText") or secondary
    draw_icon(c, theme, "home.search", "magnifier", 78, y, 17, hint)
    c.text(92, y, "搜索", 15, hint, anchor="lm")
    draw_icon(c, theme, "home.messages", "bell", W - 33, y, 24, fore)


def channel_bar(c, theme, mode, top):
    text = theme.color(mode, "text", "text")
    accent = theme.color(mode, "accent", "accent")
    back = theme.color(mode, "homeChannelBackground")
    y = top + 18
    if back:
        c.rect(16, top + 2, W - 16, top + 36, back, radius=17)
    names = ["推荐", "热门", "番剧", "影视", "直播", "动画"]
    x = 34
    for i, name in enumerate(names):
        on = i == 0
        color = (theme.color(mode, "homeChannelSelectedText") or accent) if on else (theme.color(mode, "homeChannelText") or text)
        c.text(x, y, name, 16 if on else 15, color, bold=on, anchor="lm")
        width = c.text_width(name, 16 if on else 15, on)
        if on:
            ind = theme.color(mode, "homeChannelIndicator") or accent
            c.rect(x + width / 2 - 8, y + 12, x + width / 2 + 8, y + 15, ind, radius=1.5)
        x += width + 26


def cover(c, x0, y0, x1, y1, index):
    top, bottom = COVERS[index % len(COVERS)]
    bw, bh = c.px(x1) - c.px(x0), c.px(y1) - c.px(y0)
    grad = Image.new("RGB", (1, 64))
    for y in range(64):
        t = y / 63.0
        grad.putpixel((0, y), tuple(int(top[k] * (1 - t) + bottom[k] * t) for k in range(3)))
    grad = grad.resize((bw, bh))
    d = ImageDraw.Draw(grad, "RGBA")  # Blends onto the opaque RGB picture.
    d.ellipse((bw * 0.55, bh * 0.15, bw * 0.85, bh * 0.15 + bw * 0.3), fill=(255, 255, 255, 60))
    d.polygon([(0, bh), (bw * 0.35, bh * 0.45), (bw * 0.7, bh)], fill=(0, 0, 0, 50))
    c.clip_paste(grad.convert("RGBA"), x0, y0, x1, y1, 8)
    c.rect(x1 - 44, y1 - 22, x1 - 6, y1 - 6, (0, 0, 0, 130), radius=4)
    c.text(x1 - 25, y1 - 14, "12:34", 10, (255, 255, 255, 255), anchor="mm")


# --- pages -------------------------------------------------------------------------------------

def home(theme, mode, fonts, scale):
    page = theme.color(mode, "page", "feed")
    c = Canvas(W, H, scale, fonts, solid(page, mode))
    card = theme.color(mode, "card", "card")
    text = theme.color(mode, "text", "text")
    secondary = theme.color(mode, "secondaryText", "secondaryText")
    # Cards first: the header is glass over them.
    gap, side = 8, 10
    cw = (W - side * 2 - gap) / 2
    y = HEADER + 6
    index = 0
    while y < H:
        for col in range(2):
            x = side + col * (cw + gap)
            ch = cw * 10 / 16
            c.rect(x, y, x + cw, y + ch + 74, card, radius=8)
            cover(c, x, y, x + cw, y + ch, index)
            title = TITLES[index % len(TITLES)]
            c.text(x + 8, y + ch + 8, title[:12], 13.5, text)
            c.text(x + 8, y + ch + 27, title[12:23] or " ", 13.5, text)
            ix = x + 8
            draw_icon(c, theme, "card.views", "play", ix + 6, y + ch + 58, 11, secondary)
            c.text(ix + 15, y + ch + 58, "3.2万", 11, secondary, anchor="lm")
            draw_icon(c, theme, "card.more", "dots", x + cw - 14, y + ch + 58, 12, secondary)
            index += 1
        y += cw * 10 / 16 + 74 + gap
    # Header: the app's own frosted band unless the theme has art.
    art = theme.image("home.header", mode)
    if art is not None:
        c.paste(art, 0, 0, W, HEADER)
    else:
        shade = page[:3] + (235,)
        c.rect(0, 0, W, HEADER, shade)
    status_bar(c, mode)
    header_row_items(c, theme, mode, STATUS)
    channel_bar(c, theme, mode, STATUS + 50)
    tab_bar(c, theme, mode, "home")
    return c.im


def mine(theme, mode, fonts, scale):
    page = theme.color(mode, "page", "page")
    c = Canvas(W, H, scale, fonts, solid(page, mode))
    list_ground(c, theme, mode, page)
    card = theme.color(mode, "card", "card")
    if theme.m.layout.get("cards") != "glass":
        # A card that blends into the page is swapped for a lifted, opaque one, as the app does.
        flat_page = solid(page, mode)
        flat_card = V.over(tuple(card[:3]) + (card[3] / 255.0,), flat_page)
        if V.cards_blend(flat_page, flat_card):
            card = tuple(int(round(v)) for v in V.lifted_card(flat_page, mode)[:3]) + (255,)
    text = theme.color(mode, "text", "text")
    secondary = theme.color(mode, "secondaryText", "secondaryText")
    separator = theme.color(mode, "separator", "separator")
    accent = theme.color(mode, "accent", "accent")
    nav_text = theme.color(mode, "navigationText") or text
    bleed = theme.m.layout.get("mineHeader") == "fullBleed"
    art = theme.image("mine.header", mode)
    x0, x1 = 16, W - 16
    if bleed:
        top = 0
        if art is not None:
            ih = W * art.size[1] / float(art.size[0])
            h_px = c.px(ih)
            mask = vertical_mask(h_px, c.px(W), [(0, 255), (0.6, 255), (1.0, 0)])
            c.paste(art, 0, 0, W, ih, mask=mask, mode="fit")
        avatar_top = 82
        id_bottom = avatar_top + 88 + 92
    else:
        nav = theme.color(mode, "navigationBackground")
        if nav:
            c.rect(0, 0, W, STATUS + 44, nav)
        top = STATUS + 44 + 4
        avatar_top = top + 10
        id_bottom = top + 10 + 88 + 10 + 92
        card_box(c, theme, mode, x0, top, x1, id_bottom + 58 + 60, card)
        if art is not None:
            cwid = x1 - x0
            ih = cwid * art.size[1] / float(art.size[0])
            row_h = id_bottom - top
            shown_h = min(ih, row_h)
            # Bottom of the art at the bottom of the identity row; fades out upward and at the sides.
            hidden = max(0.0, ih - row_h) / ih
            shown = min(1.0, hidden + row_h * 0.3 / ih)
            h_px, w_px = c.px(ih), c.px(cwid)
            mask = mul(vertical_mask(h_px, w_px, [(0, 0), (hidden, 0), (shown, 255), (1, 255)]),
                       horizontal_mask(h_px, w_px, c.px(20)))
            full = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
            resized = art.resize((w_px, h_px), Image.LANCZOS)
            resized.putalpha(mul(resized.getchannel("A"), mask))
            crop = resized.crop((0, h_px - c.px(shown_h), w_px, h_px))
            layer = c.layer()
            layer.paste(crop, (c.px(x0), c.px(id_bottom - shown_h)), crop)
            c.put(layer)
            del full
    status_bar(c, mode)
    glyph(c, "dots", W - 30, STATUS + 22, 22, nav_text)
    # Identity
    cx = W / 2
    c.ellipse(cx - 44, avatar_top, cx + 44, avatar_top + 88, (205, 210, 220, 255), outline=(255, 255, 255, 255), width=2.5)
    glyph(c, "person", cx, avatar_top + 44, 70, (150, 158, 172, 255), filled=True)
    ny = avatar_top + 88 + 22
    c.text(cx, ny, "轻哩用户", 22, text, bold=True, anchor="mm")
    c.rect(cx - 40, ny + 18, cx - 6, ny + 34, accent, radius=4)
    c.text(cx - 23, ny + 26, "LV6", 10, (255, 255, 255, 255), bold=True, anchor="mm")
    c.text(cx + 22, ny + 26, "硬核会员", 11, secondary, anchor="mm")
    c.text(cx, ny + 50, "UID 12345678", 12, secondary, anchor="mm")
    counts_top = id_bottom
    if bleed:
        card_box(c, theme, mode, x0, counts_top, x1, counts_top + 118, card)
    for i, (label, number) in enumerate((("动态", "128"), ("关注", "256"), ("粉丝", "1024"))):
        tx = x0 + (x1 - x0) * (i + 0.5) / 3
        c.text(tx, counts_top + 20, number, 18, text, bold=True, anchor="mm")
        c.text(tx, counts_top + 42, label, 12, secondary, anchor="mm")
        if i:
            lx = x0 + (x1 - x0) * i / 3
            c.line([(lx, counts_top + 14), (lx, counts_top + 46)], separator, 0.7)
    c.line([(x0 + 16, counts_top + 60), (x1 - 16, counts_top + 60)], separator, 0.7)
    c.text(x0 + 16, counts_top + 88, "硬币 233", 13, secondary, anchor="lm")
    c.text(x1 - 16, counts_top + 88, "经验 2800 / 10800", 13, secondary, anchor="rm")
    y = counts_top + 118 + 20
    rows = [("mine.clock.arrow.circlepath", "观看历史", (0, 122, 255)), ("mine.star.fill", "我的收藏", (255, 159, 10)),
            ("mine.text.badge.plus", "稍后再看", (52, 199, 89)), ("mine.arrow.down.circle.fill", "离线缓存", (88, 86, 214))]
    for group in (rows, [("mine.gearshape.fill", "设置", (142, 142, 147))]):
        h = 52 * len(group)
        card_box(c, theme, mode, x0, y, x1, y + h, card)
        for i, (key, title, tint) in enumerate(group):
            ry = y + 52 * i + 26
            c.rect(x0 + 14, ry - 15, x0 + 44, ry + 15, tint + (255,), radius=7)
            draw_icon(c, theme, key, "person", x0 + 29, ry, 18, (255, 255, 255, 255), filled=True)
            c.text(x0 + 58, ry, title, 16, text, anchor="lm")
            glyph(c, "chevron", x1 - 20, ry, 14, secondary)
            if i < len(group) - 1:
                c.line([(x0 + 58, ry + 26), (x1, ry + 26)], separator, 0.6)
        y += h + 20
    tab_bar(c, theme, mode, "mine")
    return c.im


def detail(theme, mode, fonts, scale):
    ground = solid(theme.color(mode, "commentPage", "commentPage"), mode)
    c = Canvas(W, H, scale, fonts, ground)
    text = theme.color(mode, "text", "text")
    secondary = theme.color(mode, "secondaryText", "secondaryText")
    separator = theme.color(mode, "separator", "separator")
    accent = theme.color(mode, "accent", "accent")
    # Player
    c.rect(0, 0, W, STATUS, (0, 0, 0, 255))
    vh = W * 9 / 16
    cover(c, 0, STATUS, W, STATUS + vh, 3)
    status_bar(c, "dark")
    py = STATUS + vh - 26
    draw_icon(c, theme, "player.pause", "play", 24, py, 20, (255, 255, 255, 255))
    draw_icon(c, theme, "player.danmaku.on", "dots", W - 70, py, 20, (255, 255, 255, 255))
    draw_icon(c, theme, "player.fullscreen", "chevron", W - 30, py, 20, (255, 255, 255, 255))
    bx0, bx1, by = 50, W - 100, py
    buffered = theme.color(mode, "playerBuffered") or (255, 255, 255, 90)
    c.rect(bx0, by - 1.5, bx1, by + 1.5, (255, 255, 255, 50), radius=1.5)
    c.rect(bx0, by - 1.5, bx0 + (bx1 - bx0) * 0.72, by + 1.5, buffered, radius=1.5)
    played_end = bx0 + (bx1 - bx0) * 0.45
    start = theme.color(mode, "playerPlayed") or accent
    end = theme.color(mode, "playerPlayedEnd") or start
    steps = 40
    for i in range(steps):
        t = i / float(steps - 1)
        col = tuple(int(start[k] * (1 - t) + end[k] * t) for k in range(4))
        sx = bx0 + (played_end - bx0) * i / steps
        c.rect(sx, by - 1.5, sx + (played_end - bx0) / steps + 0.5, by + 1.5, col)
    thumb = theme.image("player.thumb", mode)
    if thumb is not None:
        c.paste(thumb, played_end - 10, by - 10, played_end + 10, by + 10, mode="fit")
    else:
        c.ellipse(played_end - 6, by - 6, played_end + 6, by + 6, theme.color(mode, "playerThumb") or (255, 255, 255, 255))
    # Panel tabs
    y = STATUS + vh
    c.text(24, y + 22, "简介", 15, secondary, anchor="lm")
    c.text(78, y + 22, "评论 128", 15, text, bold=True, anchor="lm")
    c.rect(96, y + 36, 112, y + 39, accent, radius=1.5)
    c.line([(0, y + 44), (W, y + 44)], separator, 0.6)
    y += 56
    comments = [("海边的风", "这个配色好舒服，看了一下午。"), ("夜骑少年", "第二段的镜头太好看了！求拍摄参数")]
    for name, body in comments:
        c.ellipse(16, y, 52, y + 36, (190, 196, 206, 255))
        c.text(62, y + 8, name, 13, secondary, anchor="lm")
        c.text(62, y + 30, body, 15, text, anchor="lm")
        c.text(62, y + 52, "3 小时前   回复", 11, secondary, anchor="lm")
        draw_icon(c, theme, "video.like", "chevron", W - 50, y + 52, 14, secondary)
        y += 76
        c.line([(62, y - 8), (W, y - 8)], separator, 0.6)
    # Illustrations and strips, as the pack has them.
    y += 6
    shown = None
    for key in ("state.empty.comments", "state.empty", "state.failure", "state.loading", "state.empty.search"):
        art = theme.image(key, mode)
        if art is not None:
            shown = (key, art)
            break
    if shown:
        c.paste(shown[1], W / 2 - 90, y, W / 2 + 90, y + 132, mode="fit")
        c.text(W / 2, y + 146, "还没有评论（%s）" % shown[0], 12, secondary, anchor="mm")
        y += 164
    strips = [k for k in V.STRIP_KEYS if k not in V.LIKE_STRIPS and theme.image(k, mode) is not None]
    for key in strips[:3]:
        strip = theme.image(key, mode)
        frames = max(1, strip.size[0] // max(1, strip.size[1]))
        side = min(40.0, (W - 32) / frames - 4)
        c.text(16, y + 8, key, 11, secondary, anchor="lm")
        y += 18
        for i in range(frames):
            fx = 16 + i * (side + 4)
            frame = strip.crop((i * strip.size[1], 0, (i + 1) * strip.size[1], strip.size[1]))
            c.rect(fx, y, fx + side, y + side, (128, 128, 128, 30), radius=6)
            c.paste(frame, fx, y, fx + side, y + side, mode="fit")
        y += side + 8
        if y > H - 120:
            break
    # Comment bar
    c.rect(0, H - 34 - 52, W, H, ground)
    c.line([(0, H - 34 - 52), (W, H - 34 - 52)], separator, 0.6)
    field = (0, 0, 0, 14) if mode == "light" else (255, 255, 255, 24)
    c.rect(16, H - 34 - 44, W - 16, H - 34 - 8, field, radius=18)
    c.text(32, H - 34 - 26, "发一条友善的评论", 14, secondary, anchor="lm")
    return c.im


def like_artwork(theme, mode, fonts, scale):
    strips = [(key, theme.image(key, mode)) for key in V.LIKE_STRIPS]
    selected, _ = theme.icon("video.like.selected")
    if selected is None and not any(strip is not None for _, strip in strips):
        return None
    ground = solid(theme.color(mode, "page", "page"), mode)
    ink = theme.color(mode, "text", "text")
    c = Canvas(W, H, scale, fonts, ground)
    c.text(24, 50, "点赞特效", 22, ink, bold=True, anchor="lm")
    y = 90
    if selected is not None:
        c.text(24, y, "video.like.selected", 14, ink, anchor="lm")
        draw_icon(c, theme, "video.like.selected", None, W - 48, y, 24, theme.color(mode, "accent", "accent"))
        y += 60
    for key, strip in strips:
        if strip is None:
            continue
        frame = strip.height
        count = strip.width // frame
        side = min(56, (W - 48) / count)
        c.text(24, y, key, 14, ink, anchor="lm")
        for i in range(count):
            x = 24 + i * side
            c.paste(strip.crop((i * frame, 0, (i + 1) * frame, frame)),
                    x, y + 16, x + side, y + 16 + side, mode="fit")
        y += side + 48
    return c.im


def sheet(theme, mode, fonts, scale):
    pages = [home(theme, mode, fonts, scale), mine(theme, mode, fonts, scale), detail(theme, mode, fonts, scale)]
    likes = like_artwork(theme, mode, fonts, scale)
    if likes is not None:
        pages.append(likes)
    gap = int(24 * scale)
    caption = int(40 * scale)
    width = sum(p.size[0] for p in pages) + gap * (len(pages) + 1)
    height = pages[0].size[1] + gap * 2 + caption
    ground = (236, 236, 240, 255) if mode == "light" else (24, 24, 28, 255)
    out = Image.new("RGBA", (width, height), ground)
    d = ImageDraw.Draw(out, "RGBA")
    ink = (40, 40, 48, 255) if mode == "light" else (220, 220, 228, 255)
    title = "%s · %s · %s" % (theme.m.name or "?", theme.m.id or "?", "浅色" if mode == "light" else "深色")
    options = ["%s=%s" % (k, v) for k, v in sorted(theme.m.layout.items())]
    if options:
        title += " · layout " + ", ".join(options)
    d.text((gap, gap + caption // 2), title, font=fonts.get(18, True), fill=ink, anchor="lm")
    x = gap
    for p in pages:
        radius = int(48 * scale)
        mask = Image.new("L", p.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, p.size[0] - 1, p.size[1] - 1), radius=radius, fill=255)
        frame = Image.new("RGBA", (p.size[0] + int(8 * scale), p.size[1] + int(8 * scale)), (0, 0, 0, 0))
        ImageDraw.Draw(frame).rounded_rectangle((0, 0, frame.size[0] - 1, frame.size[1] - 1), radius=radius + int(4 * scale),
                                                fill=(20, 20, 24, 255))
        out.paste(frame, (x - int(4 * scale), gap + caption - int(4 * scale)), frame)
        out.paste(p, (x, gap + caption), mask)
        x += p.size[0] + gap
    return out.convert("RGB")


def main(argv=None):
    parser = argparse.ArgumentParser(description="画出主题的浅色和深色模拟截图")
    parser.add_argument("source", help=".lilitetheme 或解包后的目录（含 theme.json 和 assets/）")
    parser.add_argument("-o", "--outdir", default=None, help="输出目录，默认和 source 同级")
    parser.add_argument("--scale", type=float, default=2.0, help="每 pt 的像素数，默认 2")
    parser.add_argument("--font", default=None, help="中文字体文件（默认自动查找）")
    parser.add_argument("--mode", choices=["light", "dark", "both"], default="both")
    args = parser.parse_args(argv)
    theme = Theme(args.source)
    outdir = Path(args.outdir) if args.outdir else Path(args.source).resolve().parent
    outdir.mkdir(parents=True, exist_ok=True)
    fonts = Fonts(args.scale, args.font, serif=theme.m.layout.get("font") == "serif")
    if fonts.path is None:
        print("提醒：没找到中文字体，文字会显示成方块。用 --font 指定一个 .ttf/.ttc")
    stem = theme.m.id or "theme"
    for mode in (["light", "dark"] if args.mode == "both" else [args.mode]):
        path = outdir / ("%s-%s.png" % (stem, mode))
        sheet(theme, mode, fonts, args.scale).save(path, optimize=True)
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
