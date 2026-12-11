#!/usr/bin/env python3
"""Check a LiLite theme pack (.lilitetheme) or a bare theme.json the way the app does on import.

    python3 -I validate_pack.py <file.lilitetheme|theme.json> [--json]

Exit 0 when the app would accept the file. With --json, print one object:
{"ok": bool, "errors": [str], "warnings": [str], "manifest": {...} | null,
 "stats": {"files": n, "bytes": n, "pixels": n, ...}}

Standard library only, Python 3.8+. The rules follow docs/theme-pack.md (校验规则) and the app's
ThemeArchive / ThemeJSON / ThemeManifest / ThemeStore.prepare / ThemeResources.decode. Warnings
are for packs that import fine but are likely to look wrong (contrast, missing dark palette, size).
"""
import io
import json
import math
import re
import struct
import sys
import unicodedata
import zipfile
import zlib

MiB = 1024 * 1024
ARCHIVE_LIMIT = 30 * MiB
MANIFEST_LIMIT = 128 * 1024
ASSET_LIMIT = 8 * MiB
MAX_ENTRIES = 256
IMAGE_PIXELS = 4_194_304
TOTAL_PIXELS = 16_777_216
IMAGE_DECODED = 16 * MiB
TOTAL_DECODED = 64 * MiB
STRIP_BUDGET = 8 * MiB

TOP_KEYS = ["formatVersion", "id", "name", "author", "version", "description", "preview",
            "colors", "icons", "images", "videos", "layout"]
VIDEO_KEYS = ["mine.header", "mine.header.large"]
COLOR_KEYS = ["accent", "page", "card", "separator", "text", "secondaryText",
              "tabBackground", "tabIcon", "tabSelectedIcon", "tabText", "tabSelectedText",
              "homeForeground", "homeSearchText", "homeSearchBackground", "homeChannelBackground",
              "homeChannelText", "homeChannelSelectedText", "homeChannelIndicator", "playerPlayedEnd",
              "navigationBackground", "navigationText", "playerPlayed", "playerBuffered", "playerThumb",
              "commentPage"]
# The builder uses the same keys and recommended (frame side, count).
LIKE_STRIPS = {"video.like.selectedStrip": (128, 6), "player.doubleTapLikeStrip": (128, 10),
               "video.triple.burstStrip": (128, 8), "dynamic.like.selectedStrip": (96, 6),
               "comment.like.selectedStrip": (96, 4)}
STRIP_KEYS = ["state.loadingStrip", "state.refreshPullStrip", "state.refreshReadyStrip", "state.refreshStrip",
              "state.refreshFinishStrip", "player.thumbStrip", "player.loadingStrip",
              "tab.home.selectedStrip", "tab.search.selectedStrip", "tab.dynamics.selectedStrip",
              "tab.mine.selectedStrip", "tab.messages.selectedStrip"] + list(LIKE_STRIPS)
IMAGE_KEYS = ["home.header", "mine.header", "home.header.large", "mine.header.large", "tab.background", "page.background", "state.empty", "state.loading",
              "player.thumb", "state.empty.search", "state.empty.comments", "state.failure"] + STRIP_KEYS
LAYOUT_VALUES = {"tabLabels": ["shown", "hidden"], "mineHeader": ["card", "fullBleed"],
                 "cards": ["solid", "glass"], "font": ["default", "rounded", "serif"],
                 "largeScreens": ["phoneOnly", "adapted"]}
TABS = ["home", "search", "dynamics", "mine", "messages"]
# Recommended pixel sizes from the guide (width, height); strips are (frame side, frames).
RECOMMENDED = {"home.header": (1200, 465), "mine.header": (1200, 1000), "home.header.large": (2752, 400),
               "mine.header.large": (1200, 1000), "tab.background": (1200, 192),
               "page.background": (1290, 2796),
               "state.empty": (360, 264), "state.empty.search": (360, 264), "state.empty.comments": (360, 264),
               "state.failure": (360, 264), "state.loading": (288, 216), "player.thumb": (60, 60)}
MINE_BLEED = (1290, 1200)
MINE_BLEED_LARGE = (2460, 1200)
VISIBLE_KEYS = ["state.empty", "state.empty.search", "state.empty.comments", "state.failure", "state.loading",
                "state.loadingStrip", "state.refreshPullStrip", "state.refreshReadyStrip", "state.refreshStrip",
                "state.refreshFinishStrip", "player.loadingStrip"]
PREVIEW = (900, 240)

ASSET_RE = re.compile(r"assets/[a-zA-Z0-9][a-zA-Z0-9_@.-]*\.(png|pdf)")
VIDEO_RE = re.compile(r"assets/[a-zA-Z0-9][a-zA-Z0-9_@.-]*\.mp4")
DOMAIN_RE = re.compile(r"[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*)+")
UUID_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?")
ICON_KEY_RE = re.compile(r"[a-zA-Z0-9]+([._-][a-zA-Z0-9]+)*")


class Issue(Exception):
    """A rule the app enforces; importing stops at the first one."""


def valid_asset(path):
    return len(path.encode("utf-8")) <= 128 and ASSET_RE.fullmatch(path) is not None


def valid_video(path):
    return len(path.encode("utf-8")) <= 128 and VIDEO_RE.fullmatch(path) is not None


def valid_id(value):
    return len(value.encode("utf-8")) <= 128 and (UUID_RE.fullmatch(value) is not None
                                                  or DOMAIN_RE.fullmatch(value) is not None)


def is_manifest(data):
    """ThemeArchive.isManifest: the first byte past white space and a BOM opens an object."""
    head = data[:64]
    if head.startswith(b"\xef\xbb\xbf"):
        head = head[3:]
    for byte in head:
        if byte in (9, 10, 13, 32):
            continue
        return byte == 0x7B
    return False


def characters(text):
    """Roughly Swift's String.count (extended grapheme clusters)."""
    count, joined, regional = 0, False, False
    for ch in text:
        cp = ord(ch)
        if joined:
            joined = False
            continue
        if cp == 0x200D:
            joined = True
            continue
        if (unicodedata.combining(ch) or 0xFE00 <= cp <= 0xFE0F or 0x1F3FB <= cp <= 0x1F3FF
                or 0xE0020 <= cp <= 0xE007F or unicodedata.category(ch) in ("Mn", "Me", "Mc")):
            continue
        if 0x1F1E6 <= cp <= 0x1F1FF:
            if regional:
                regional = False
                continue
            regional = True
        else:
            regional = False
        count += 1
    return count - text.count("\r\n")


# --- theme.json ---------------------------------------------------------------------------

def scan_tokens(data):
    """ThemeJSON.object: reject trailing commas and repeated keys (after unescaping)."""
    keys, i, previous, n = [], 0, 0, len(data)
    while i < n:
        byte = data[i]
        i += 1
        if byte in (9, 10, 13, 32):
            continue
        if byte == 0x7B:
            keys.append(set())
        elif byte in (0x7D, 0x5D):
            if previous == 0x2C:
                raise Issue("theme.json 中不允许尾随逗号")
            if byte == 0x7D and keys:
                keys.pop()
        elif byte == 0x22:
            start = i - 1
            while i < n:
                token = data[i]
                i += 1
                if token == 0x5C:
                    i += 1
                elif token == 0x22:
                    break
            end = i
            while i < n and data[i] in (9, 10, 13, 32):
                i += 1
            if i < n and data[i] == 0x3A:
                try:
                    key = json.loads(data[start:end].decode("utf-8"))
                except ValueError:
                    raise Issue("theme.json 的字段名无效")
                if not keys:
                    raise Issue("theme.json 的字段名无效")
                if key in keys[-1]:
                    raise Issue("theme.json 包含重复字段：%s" % key)
                keys[-1].add(key)
        previous = byte


def load_json(data, warnings):
    if len(data) > MANIFEST_LIMIT:
        raise Issue("theme.json 超过 128 KiB")
    if data.startswith(b"\xef\xbb\xbf"):
        warnings.append("theme.json 以 UTF-8 BOM 开头：请去掉 BOM，保存为无 BOM 的 UTF-8")
        data = data[3:]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Issue("theme.json 需要合法的 UTF-8 JSON")

    def constant(name):
        raise ValueError(name)

    try:
        value = json.loads(text, parse_constant=constant)
    except ValueError as error:
        scan_tokens(data)  # A clearer message for the common cases, if it applies.
        raise Issue("theme.json 需要合法的 UTF-8 JSON（%s）" % str(error)[:120])
    scan_tokens(data)

    def walk(node):
        if isinstance(node, str):
            try:
                node.encode("utf-8")
            except UnicodeEncodeError:
                raise Issue("theme.json 需要合法的 UTF-8 JSON（含无效的 \\u 转义）")
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(k)
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(value)
    return value


class Manifest:
    pass


def parse_manifest(raw, errors):
    """ThemeManifest.init, collecting every problem instead of stopping at the first."""
    def fail(message):
        errors.append(message)

    def obj(value, path, keys=None):
        if not isinstance(value, dict):
            fail("%s 应为 JSON 对象" % path)
            return None
        if keys is not None:
            for k in sorted(value):
                if k not in keys:
                    fail("未知字段：%s.%s" % (path, k))
        return value

    def string(value, path, limit=128):
        if not isinstance(value, str) or not value.strip() or characters(value) > limit:
            fail("%s 应为 1 至 %d 字的字符串" % (path, limit))
            return None
        return value

    def file(value, path):
        s = string(value, path)
        if s is None:
            return None
        if not valid_asset(s):
            fail("%s 需要 assets/ 下的 PNG 或 PDF 路径（文件名以字母或数字开头，只用字母数字 . _ - @，扩展名小写）：%s"
                 % (path, s[:80]))
            return None
        return s

    def palette(value, path):
        m = obj(value, path, COLOR_KEYS)
        if m is None:
            return None
        colors = {}
        for k, v in m.items():
            if not isinstance(v, str) or COLOR_RE.fullmatch(v) is None:
                fail("%s.%s 应为 #RRGGBB 或 #RRGGBBAA" % (path, k))
            elif k in COLOR_KEYS:
                colors[k] = v
        return colors

    m = obj(raw, "theme", TOP_KEYS)
    if m is None:
        return None
    out = Manifest()
    fmt = m.get("formatVersion")
    if isinstance(fmt, bool) or not isinstance(fmt, (int, float)) or fmt != 1:
        fail("不支持的主题格式，请更新轻哩（formatVersion 必须是数字 1）")
    ident = string(m.get("id"), "id")
    if ident is not None and not valid_id(ident):
        fail("id 应为小写反向域名或 UUID：%s（例如 com.example.my-theme，每段以小写字母开头）" % ident[:80])
        ident = None
    out.id = ident.lower() if ident else None
    out.name = string(m.get("name"), "name")
    out.author = string(m.get("author"), "author")
    out.version = string(m.get("version"), "version")
    out.description = string(m["description"], "description", 1024) if "description" in m else None
    out.preview = file(m["preview"], "preview") if "preview" in m else None

    colors = obj(m.get("colors", {}), "colors", ["light", "dark"]) or {}
    day = palette(colors["light"], "colors.light") if "light" in colors else None
    night = palette(colors["dark"], "colors.dark") if "dark" in colors else None
    out.has_light, out.has_dark = "light" in colors, "dark" in colors
    out.light = day if day is not None else (night or {})
    out.dark = night if night is not None else (day or {})

    out.icons = {}
    icons = obj(m.get("icons", {}), "icons") or {}
    for k, value in icons.items():
        if len(k.encode("utf-8")) > 100 or ICON_KEY_RE.fullmatch(k) is None:
            fail("无效图标键：%s" % k[:100])
            continue
        row = obj(value, "icons.%s" % k, ["file", "template"])
        if row is None:
            continue
        template = row.get("template", True)
        if not isinstance(template, bool):
            fail("icons.%s.template 应为布尔值（true 或 false，不加引号）" % k)
            template = True
        path = file(row.get("file"), "icons.%s.file" % k)
        if path:
            out.icons[k] = (path, template)

    out.images, out.dark_images = {}, {}
    out.frame_counts = {}
    out.extended_strips = False

    def integer(value, low, high, path):
        if type(value) not in (int, float) or not low <= value <= high or int(value) != value:
            fail("%s 应为 %d 至 %d 的整数" % (path, low, high))
            return low
        return int(value)

    images = obj(m.get("images", {}), "images", IMAGE_KEYS) or {}
    for k, v in images.items():
        if k not in IMAGE_KEYS:
            continue
        path = "images.%s" % k
        if isinstance(v, dict):
            single = k == "state.refreshStrip" and "loop" in v
            keys = ["loop", "height", "size", "pull"] if single else ["light", "dark"]
            if k in STRIP_KEYS and k != "state.refreshPullStrip":
                keys += ["fps", "frameMs"]
            pair = obj(v, path, keys)
            if "fps" in pair:
                out.extended_strips = True
                integer(pair["fps"], 1, 60, path + ".fps")
                if "frameMs" in pair:
                    fail("%s 的 fps 和 frameMs 只能选一个" % path)
            if "frameMs" in pair:
                out.extended_strips = True
                times = pair["frameMs"]
                if not isinstance(times, list) or len(times) < 2:
                    fail("%s.frameMs 需要每帧的毫秒数" % path)
                else:
                    for ms in times:
                        integer(ms, 16, 2000, path + ".frameMs")
                    out.frame_counts[k] = len(times)
            if single:
                out.extended_strips = True
                height = integer(pair.get("height", 60), 24, 60, path + ".height")
                if "size" in pair:
                    integer(pair["size"], 16, height, path + ".size")
                if pair.get("pull", "still") not in ("still", "play"):
                    fail("%s.pull 只能是 still 或 play" % path)
                source = pair["loop"]
                pair = obj(source, path + ".loop", ["light", "dark"]) if isinstance(source, dict) else {"light": source}
            if "light" not in pair and "dark" not in pair:
                fail("%s 至少需要一个外观版本" % path)
                continue
            light = file(pair["light"], path + ".light") if "light" in pair else None
            dark = file(pair["dark"], path + ".dark") if "dark" in pair else None
            if light or dark:
                out.images[k] = light or dark
                out.dark_images[k] = dark or light
        else:
            single = file(v, path)
            if single:
                out.images[k] = out.dark_images[k] = single

    out.videos, out.dark_videos = {}, {}
    videos = obj(m.get("videos", {}), "videos", VIDEO_KEYS) or {}

    def clip(value, path):
        s = string(value, path)
        if s is not None and not valid_video(s):
            fail("%s 需要 assets/ 下的 MP4 路径（扩展名小写 .mp4）：%s" % (path, s[:80]))
            return None
        return s
    for k, v in videos.items():
        if k not in VIDEO_KEYS:
            continue
        path = "videos.%s" % k
        if isinstance(v, dict):
            pair = obj(v, path, ["light", "dark"]) or {}
            if not pair:
                fail("%s 至少需要一个外观版本" % path)
            if "light" in pair:
                out.videos[k] = clip(pair["light"], path + ".light")
            if "dark" in pair:
                out.dark_videos[k] = clip(pair["dark"], path + ".dark")
        else:
            out.videos[k] = out.dark_videos[k] = clip(v, path)
        if k not in out.images:
            fail("%s 需要同时提供 images.%s 作为静态图（减弱动态效果和低电量模式时显示）" % (path, k))
    out.videos = {k: v for k, v in out.videos.items() if v}
    out.dark_videos = {k: v for k, v in out.dark_videos.items() if v}

    out.layout = {}
    arrangement = obj(m.get("layout", {}), "layout", list(LAYOUT_VALUES)) or {}
    for k, values in LAYOUT_VALUES.items():
        if k in arrangement:
            if arrangement[k] not in values:
                fail("layout.%s 只能是 %s" % (k, " 或 ".join('"%s"' % v for v in values)))
            else:
                out.layout[k] = arrangement[k]
    out.uses_new = any(k in images for k in LIKE_STRIPS) or "layout" in m or "page.background" in images or any(
        k in images for k in ("state.refreshPullStrip", "state.refreshReadyStrip", "state.refreshFinishStrip")) or any(
        isinstance(p, dict) and "commentPage" in p for p in (colors.get("light"), colors.get("dark")))
    return out


# --- images -------------------------------------------------------------------------------

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}


class ImageInfo:
    def __init__(self, kind, width, height, depth=8, color=6, alpha=None, opaque_ratio=None, colorful=None,
                 samples=None):
        self.kind, self.width, self.height = kind, width, height
        self.depth, self.color = depth, color
        self.alpha = alpha            # True when the image has transparency information
        self.opaque_ratio = opaque_ratio  # share of fully opaque pixels (8-bit RGBA / GA only)
        self.colorful = colorful
        self.samples = samples or []  # (r, g, b) of some solid pixels, for visibility checks


def png_info(data, path):
    """Decode enough of a PNG to know ImageIO reads it completely as one frame."""
    if not data.startswith(PNG_SIGNATURE):
        raise Issue("需要完整的静态 PNG：%s（文件头不是 PNG）" % path)
    pos, chunks, idat, first = 8, [], [], True
    width = height = depth = color = interlace = None
    palette_entries = 0
    has_trns = False
    while True:
        if pos + 8 > len(data):
            raise Issue("需要完整的静态 PNG：%s（文件被截断）" % path)
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if len(body) != length or pos + 12 + length > len(data):
            raise Issue("需要完整的静态 PNG：%s（文件被截断）" % path)
        crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        critical = not (kind[0] & 0x20)
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc and critical:
            raise Issue("PNG 解码失败：%s（%s 校验和错误）" % (path, kind.decode("latin-1")))
        if first:
            if kind != b"IHDR" or length != 13:
                raise Issue("需要完整的静态 PNG：%s（缺少 IHDR）" % path)
            width, height, depth, color, compression, filt, interlace = struct.unpack(">IIBBBBB", body)
            if color not in DEPTHS or depth not in DEPTHS[color] or compression or filt or interlace > 1:
                raise Issue("PNG 解码失败：%s（IHDR 参数无效）" % path)
            first = False
        elif kind == b"PLTE":
            if not idat and length % 3 == 0:
                palette_entries = length // 3
        elif kind == b"tRNS":
            has_trns = True
        elif kind == b"acTL":
            raise Issue("需要完整的静态 PNG：%s（这是 APNG 动图；动画请用帧条）" % path)
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
        pos += 12 + length
    if color == 3 and not 1 <= palette_entries <= 1 << depth:
        raise Issue("PNG 解码失败：%s（调色板缺失或无效）" % path)
    if not idat:
        raise Issue("PNG 解码失败：%s（没有图像数据）" % path)
    bits = CHANNELS[color] * depth
    stride = (width * bits + 7) // 8
    if interlace:
        expected = 0
        for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
                               (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)):
            w = (width - x0 + dx - 1) // dx if width > x0 else 0
            h = (height - y0 + dy - 1) // dy if height > y0 else 0
            if w and h:
                expected += h * (1 + (w * bits + 7) // 8)
    else:
        expected = height * (1 + stride)
    if width < 1 or height < 1 or width * height > 64 * IMAGE_PIXELS:
        return ImageInfo("png", width, height, depth, color)
    inflater = zlib.decompressobj()
    try:
        raw = inflater.decompress(b"".join(idat), expected + 1)
    except zlib.error:
        raise Issue("PNG 解码失败：%s（图像数据损坏）" % path)
    if len(raw) < expected:
        raise Issue("PNG 解码失败：%s（图像数据不完整）" % path)
    alpha = color in (4, 6) or has_trns
    opaque_ratio = colorful = None
    samples = []
    if not interlace:
        rows = [raw[y * (1 + stride)] for y in range(height)]
        if any(f > 4 for f in rows):
            raise Issue("PNG 解码失败：%s（行过滤类型无效）" % path)
        if depth == 8 and color in (4, 6) and width * height <= 262_144:
            opaque_ratio, colorful, samples = alpha_stats(raw, width, height, stride, CHANNELS[color])
    return ImageInfo("png", width, height, depth, color, alpha, opaque_ratio, colorful, samples)


def alpha_stats(raw, width, height, stride, channels):
    """Unfilter an 8-bit image with alpha; return (share of opaque pixels, has colour, samples)."""
    prev = bytearray(stride)
    opaque = 0
    tinted = False
    samples = []
    for y in range(height):
        base = y * (1 + stride)
        kind = raw[base]
        line = bytearray(raw[base + 1:base + 1 + stride])
        bpp = channels
        if kind == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif kind == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif kind == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif kind == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 255
        alphas = line[channels - 1::channels]
        opaque += alphas.count(255)
        if channels == 4 and not tinted:
            for i in range(0, stride, 16):
                r, g, b = line[i], line[i + 1], line[i + 2]
                if line[i + 3] > 32 and max(r, g, b) - min(r, g, b) > 40:
                    tinted = True
                    break
        if channels == 4 and y % 2 == 0 and len(samples) < 6000:
            for i in range(0, stride, 12):
                if line[i + 3] > 160:
                    samples.append((line[i], line[i + 1], line[i + 2]))
        prev = line
    return opaque / float(width * height), tinted, samples


def pdf_info(data, path, scale):
    """A rough check: one page, no encryption, a MediaBox. Compressed object streams are opened."""
    if not data.lstrip()[:5] == b"%PDF-":
        raise Issue("需要未加密的单页 PDF：%s（文件头不是 PDF）" % path)
    texts = [data]
    for match in re.finditer(rb"stream\r?\n", data):
        start = match.end()
        end = data.find(b"endstream", start)
        if end < 0:
            break
        try:
            texts.append(zlib.decompressobj().decompress(data[start:end], 8 * MiB))
        except zlib.error:
            pass
    blob = b"\n".join(texts)
    if re.search(rb"/Encrypt\b", data):
        raise Issue("需要未加密的单页 PDF：%s（PDF 已加密）" % path)
    pages = len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", blob))
    if pages != 1:
        raise Issue("需要未加密的单页 PDF：%s（找到 %d 页）" % (path, pages))
    box = re.search(rb"/MediaBox\s*\[\s*([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\s*\]", blob)
    if not box:
        raise Issue("需要未加密的单页 PDF：%s（没有 MediaBox）" % path)
    x0, y0, x1, y1 = (float(v) for v in box.groups())
    width, height = math.ceil(abs(x1 - x0) * scale), math.ceil(abs(y1 - y0) * scale)
    return ImageInfo("pdf", width, height, 8, 6, True)


def describe(info):
    return "%d × %d" % (info.width, info.height)


# --- colour -------------------------------------------------------------------------------

def rgba(hex_value):
    v = hex_value.lstrip("#")
    r, g, b = int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)
    a = int(v[6:8], 16) / 255.0 if len(v) == 8 else 1.0
    return r, g, b, a


def over(top, bottom):
    r, g, b, a = top
    br, bg, bb = bottom[:3]
    return (r * a + br * (1 - a), g * a + bg * (1 - a), b * a + bb * (1 - a), 1.0)


def luminance(color):
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = color[:3]
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def cards_blend(page, card):
    """The app's test for a card that won't stand out: `page` flattened over white (light) or black (dark),
    `card` flattened over that page."""
    spread = max(abs(a - b) for a, b in zip(page[:3], card[:3]))
    return spread < 12 or (contrast(page, card) < 1.05 and spread < 28)


def lifted_card(page, mode):
    """What the app draws instead of a solid card that blends in: the page moved toward white, opaque."""
    step = 0.62 if mode == "light" else 0.10
    return tuple(c + (255 - c) * step for c in page[:3]) + (1.0,)


# The app's own colours where a key is left out (UIKit system colours, roughly).
SYSTEM = {
    "light": {"page": "#F2F2F7", "card": "#FFFFFF", "text": "#000000", "secondaryText": "#3C3C4399",
              "commentPage": "#FFFFFF", "tabBackground": "#F9F9F9F0"},
    "dark": {"page": "#000000", "card": "#1C1C1E", "text": "#FFFFFF", "secondaryText": "#EBEBF599",
             "commentPage": "#000000", "tabBackground": "#1E1E1EF0"},
}


def colour_warnings(manifest, warnings):
    if not manifest.has_light and not manifest.has_dark:
        warnings.append("没有配色（colors 为空）：主题只换图片，页面仍是系统颜色")
        return
    if manifest.has_light != manifest.has_dark:
        only = "light" if manifest.has_light else "dark"
        warnings.append("只给了 colors.%s：%s模式会沿用同一套颜色，通常很难看。请再给一套 colors.%s"
                        % (only, "深色" if only == "light" else "浅色", "dark" if only == "light" else "light"))
    for mode in ("light", "dark"):
        palette = manifest.light if mode == "light" else manifest.dark
        if mode == "dark" and manifest.has_light != manifest.has_dark:
            continue  # Already reported above.
        system = SYSTEM[mode]
        name = "浅色" if mode == "light" else "深色"

        def get(key, default=None):
            return palette.get(key) or default

        page = rgba(get("page", system["page"]))
        page = over(page, rgba("#FFFFFF" if mode == "light" else "#000000"))
        card = over(rgba(get("card", system["card"])), page)

        def check(fore_key, back, back_name, minimum, fore_default=None):
            hex_value = get(fore_key, fore_default)
            if not hex_value:
                return
            ratio = contrast(over(rgba(hex_value), back), back)
            if ratio < minimum:
                warnings.append("%s：%s %s 在%s 上的对比度只有 %.2f:1（至少 %.1f:1）"
                                % (name, fore_key, hex_value, back_name, ratio, minimum))

        check("text", page, " page", 4.5, system["text"])
        check("text", card, " card", 4.5, system["text"])
        check("secondaryText", page, " page", 3.0, system["secondaryText"])
        check("accent", page, " page", 3.0)
        if "commentPage" in palette:
            comment = over(rgba(palette["commentPage"]), page)
            check("text", comment, " commentPage", 4.5, system["text"])
        elif "page" in palette:
            warnings.append("%s：给了 page 但没给 commentPage，视频详情的简介和评论面板会是系统%s"
                            % (name, "白色" if mode == "light" else "黑色"))
        tab_back = over(rgba(get("tabBackground", system["tabBackground"])), page)
        check("tabIcon", tab_back, " tabBackground", 3.0)
        check("tabSelectedIcon", tab_back, " tabBackground", 3.0)
        check("tabText", tab_back, " tabBackground", 3.0)
        check("tabSelectedText", tab_back, " tabBackground", 3.0)
        if get("tabSelectedIcon") and get("tabIcon") and get("tabSelectedIcon").upper() == get("tabIcon").upper():
            warnings.append("%s：tabIcon 和 tabSelectedIcon 一样，看不出选中了哪个栏目" % name)
        if get("navigationBackground"):
            nav = over(rgba(get("navigationBackground")), page)
            check("navigationText", nav, " navigationBackground", 4.5, system["text"])
        if get("homeSearchBackground"):
            search = over(rgba(get("homeSearchBackground")), page)
            check("homeSearchText", search, " homeSearchBackground", 3.0, system["secondaryText"])
        if get("homeChannelBackground"):
            channel = over(rgba(get("homeChannelBackground")), page)
            check("homeChannelText", channel, " homeChannelBackground", 3.0, system["text"])
            check("homeChannelSelectedText", channel, " homeChannelBackground", 3.0, get("accent"))
        if manifest.layout.get("cards") != "glass" and cards_blend(page, card):
            warnings.append('%s：card 和 page 几乎同色：分组卡片会没有边缘，轻哩会自动把卡片调亮一档；'
                            '想要更通透就用 layout.cards: "glass"' % name)
        wallpaper = (manifest.images if mode == "light" else manifest.dark_images).get("page.background")
        if wallpaper:
            if "page" not in palette:
                warnings.append("%s：给了 page.background 但没给 page：请给 page 一个带透明度的颜色（例如 #F3F8FBCC），"
                                "图片才会透出来、文字才有底" % name)
            elif rgba(palette["page"])[3] >= 1.0:
                warnings.append("%s：page 不透明，page.background 会被完全盖住" % name)
        lum = luminance(page)
        if mode == "dark" and lum > 0.18:
            warnings.append("深色：page %s 太亮，不像深色模式（建议亮度更低的深色底）" % get("page"))
        if mode == "light" and lum < 0.35 and manifest.has_dark:
            warnings.append("浅色：page %s 很暗，浅色模式下状态栏文字是黑色，可能看不清" % get("page"))
    if manifest.has_light and manifest.has_dark:
        same = [k for k in manifest.light if manifest.dark.get(k, "").upper() == manifest.light[k].upper()
                and k in ("page", "card", "text", "secondaryText")]
        if same:
            warnings.append("浅色和深色的 %s 完全相同，深色模式没有单独调色" % "、".join(same))


# --- the whole pack -----------------------------------------------------------------------

def entry_type(info):
    """ZIPFoundation's Entry.type from the central directory."""
    system = info.create_system
    directory = info.filename.endswith("/")
    if system in (3, 19):
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o100000:
            return "file"
        if mode == 0o040000:
            return "directory"
        if mode == 0o120000:
            return "symlink"
        return "directory" if directory else "file"
    if system == 0:
        directory = directory or (info.external_attr >> 4) == 0x01
    return "directory" if directory else "file"


def read_archive(data, errors, warnings, stats):
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ValueError, OSError):
        raise Issue("无法打开 ZIP 主题包")
    files, names, total = {}, set(), 0
    for info in archive.infolist():
        path = info.filename
        if len(names) >= MAX_ENTRIES or path.lower() in names:
            raise Issue("主题包超过 256 项，或有重名文件（不区分大小写）：%s" % path[:160])
        names.add(path.lower())
        kind = entry_type(info)
        if kind == "directory" and path == "assets/" and info.file_size == 0:
            continue
        if kind != "file" or not (path == "theme.json" or valid_asset(path) or valid_video(path)):
            hint = ""
            if "__MACOSX" in path or path.rsplit("/", 1)[-1].startswith("."):
                hint = "（macOS 隐藏文件，请用 COPYFILE_DISABLE=1 zip -X 或 build_pack.py 打包）"
            elif kind == "symlink":
                hint = "（符号链接）"
            elif kind == "directory":
                hint = "（只允许 assets/ 一层目录）"
            elif "/" in path and not path.startswith("assets/"):
                hint = "（根目录只放 theme.json 和 assets/；是不是多套了一层文件夹？）"
            raise Issue("主题包含非法路径、链接或不支持的文件：%s%s" % (path[:160], hint))
        maximum = MANIFEST_LIMIT if path == "theme.json" else ASSET_LIMIT
        if info.file_size > maximum or info.file_size > ARCHIVE_LIMIT - total:
            raise Issue("解包大小超限：%s" % path)
        total += info.file_size
        if info.flag_bits & 0x1:
            raise Issue("文件校验失败：%s（加密的 ZIP 条目）" % path)
        if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise Issue("文件校验失败：%s（只支持不压缩或 Deflate 压缩）" % path)
        try:
            with archive.open(info) as stream:
                body = stream.read(info.file_size + 1)
        except (zipfile.BadZipFile, zlib.error, EOFError, OSError, RuntimeError, NotImplementedError):
            raise Issue("文件校验失败：%s" % path)
        if len(body) != info.file_size:
            raise Issue("解包大小与声明不符：%s" % path)
        files[path] = body
    if "theme.json" not in files:
        raise Issue("主题包根目录缺少 theme.json（theme.json 要在 ZIP 根目录，不要多套一层文件夹）")
    stats["files"] = len(files)
    stats["bytes"] = total
    return files


def check_resources(manifest, files, errors, warnings, stats):
    icon_paths = {p for p, _ in manifest.icons.values()}
    thumb = {p for p in (manifest.images.get("player.thumb"), manifest.dark_images.get("player.thumb")) if p}
    small = icon_paths | thumb
    strips = set()
    for k in STRIP_KEYS:
        for p in (manifest.images.get(k), manifest.dark_images.get(k)):
            if p:
                strips.add(p)
    referenced = set(small) | set(manifest.images.values()) | set(manifest.dark_images.values())
    if manifest.preview:
        referenced.add(manifest.preview)
    clips = set(manifest.videos.values()) | set(manifest.dark_videos.values())
    pictures = set(referenced)
    referenced |= clips
    assets = set(files) - {"theme.json"}
    for path in sorted(referenced - assets):
        near = [a for a in assets if a.lower() == path.lower()]
        errors.append("缺少资源：%s%s" % (path, "（大小写不一致：包里是 %s）" % near[0] if near else ""))
    for path in sorted(assets - referenced):
        errors.append("未引用的资源：%s（assets/ 里只能放 theme.json 引用到的文件）" % path)

    uses = {}
    for k, (p, template) in manifest.icons.items():
        uses.setdefault(p, []).append(("icon", k, template))
    for k in set(manifest.images) | set(manifest.dark_images):
        for p in {manifest.images.get(k), manifest.dark_images.get(k)}:
            if p:
                uses.setdefault(p, []).append(("image", k, None))
    if manifest.preview:
        uses.setdefault(manifest.preview, []).append(("preview", "preview", None))

    pixels = decoded = strip_bytes = 0
    infos = {}
    for path in sorted(clips & assets):
        try:
            info = mp4_info(files[path], path)
        except Issue as issue:
            errors.append(str(issue))
            continue
        for k in set(manifest.videos) | set(manifest.dark_videos):
            if path not in (manifest.videos.get(k), manifest.dark_videos.get(k)):
                continue
            for still in {manifest.images.get(k), manifest.dark_images.get(k)}:
                if still in files and still.endswith(".png") and info["width"] and info["height"]:
                    try:
                        sw, sh = png_info(files[still], still).width, png_info(files[still], still).height
                    except Issue:
                        continue
                    if abs(sw / sh - info["width"] / info["height"]) > 0.02:
                        warnings.append("%s 的宽高比（%dx%d）和静态图 %s（%dx%d）不一致：视频按静态图的框铺满裁切，"
                                        "两者切换时会错位" % (path, info["width"], info["height"], still, sw, sh))
    for path in sorted(pictures & assets):
        data = files[path]
        max_side = 512 if path in small else 4096
        strip = path in strips
        try:
            if strip and (not path.endswith(".png") or len(data) < 26 or data[24] != 8 or data[25] not in (2, 3, 6)):
                raise Issue("动画条需要 8 位 RGB、RGBA 或索引色静态 PNG：%s" % path)
            if path.endswith(".pdf"):
                info = pdf_info(data, path, 2 if "@2x." in path else 3)
            else:
                info = png_info(data, path)
            w, h = info.width, info.height
            if not (1 <= w <= max_side and 1 <= h <= max_side and w * h <= IMAGE_PIXELS):
                raise Issue("图片尺寸超限：%s（%s；最长边 %d，最多 4194304 像素%s）"
                            % (path, describe(info), max_side, "，图标和滑块最长边 512" if max_side == 512 else ""))
            if strip:
                if w % h or w // h < 2:
                    raise Issue("动画条需要横排至少 2 个等大正方形：%s" % path)
                frames = w // h
                for _, key, _ in uses[path]:
                    if key in manifest.frame_counts and manifest.frame_counts[key] != frames:
                        raise Issue("frameMs 数量与帧数不符：%s（%s）" % (path, key))
                strip_bytes += ((w * 4 + 63) // 64 * 64) * h
                if h > 128 or frames > 12 or data[25] == 3:
                    manifest.extended_strips = True
        except Issue as issue:
            errors.append(str(issue))
            continue
        infos[path] = info
        if info.kind == "png":
            low_bpp = {0: 1, 4: 2}.get(info.color, 4) * (2 if info.depth == 16 else 1)
            high_bpp = 8 if info.depth == 16 else 4
        else:
            low_bpp = high_bpp = 4
        cost_low = w * low_bpp * h
        cost_high = ((w * high_bpp + 63) // 64 * 64) * h
        decoded += cost_low
        limit = IMAGE_DECODED
        if cost_low > limit or decoded > TOTAL_DECODED:
            errors.append("图片解码内存超过主题限额：%s（%s%s）" % (
                path, describe(info), "，请改用 8 位 PNG" if info.depth == 16 else ""))
        elif cost_high > limit:
            warnings.append("%s 解码后接近单图内存上限，请缩小尺寸或改用 8 位 PNG" % path)
        if info.kind == "png" and info.depth == 16:
            warnings.append("%s 是 16 位 PNG：解码占双倍内存，建议导出 8 位" % path)
        pixels += w * h
    if manifest.extended_strips and strip_bytes > STRIP_BUDGET:
        errors.append("主题动画条解码合计超过 8 MiB")
    if pixels > TOTAL_PIXELS:
        errors.append("主题全部图片合计超过 16777216 像素（现在 %d）" % pixels)
    stats["pixels"] = pixels
    stats["decodedBytes"] = decoded
    image_warnings(manifest, files, infos, uses, warnings)


def mp4_info(data, path):
    """What ThemeVideo.check reads with AVFoundation, from the MP4 boxes: one video track
    (H.264 or HEVC), no sound, 0.5–30 s, each side 16–2048. A rough reading: the app's check is
    the final word."""
    if len(data) < 12 or data[4:8] != b"ftyp":
        raise Issue("视频需要 MP4 文件：%s" % path)
    handlers = []
    at = data.find(b"hdlr")
    while at != -1:
        handlers.append(data[at + 12:at + 16])
        at = data.find(b"hdlr", at + 4)
    if handlers.count(b"vide") != 1:
        raise Issue("视频需要正好一条画面轨：%s" % path)
    if any(h not in (b"vide", b"meta", b"mdir", b"mdta") for h in handlers):
        raise Issue("视频背景不能带声音或其他轨道，请去掉音轨：%s" % path)
    if not any(c in data for c in (b"avc1", b"avc3", b"hvc1", b"hev1")):
        raise Issue("视频需要 H.264 或 HEVC 编码：%s" % path)
    width = height = 0
    at = data.find(b"tkhd")
    while at != -1:
        size = struct.unpack(">I", data[at - 4:at])[0]
        end = at - 4 + size
        if 84 <= size and end <= len(data):
            w, h = struct.unpack(">II", data[end - 8:end])
            if w and h:
                width, height = w >> 16, h >> 16
        at = data.find(b"tkhd", at + 4)
    if not (16 <= width <= 2048 and 16 <= height <= 2048):
        raise Issue("视频画面每边需要 16 至 2048 像素：%s（读到 %dx%d）" % (path, width, height))
    at = data.find(b"mvhd")
    if at != -1:
        if data[at + 4] == 1:
            scale, length = struct.unpack(">IQ", data[at + 24:at + 36])
        else:
            scale, length = struct.unpack(">II", data[at + 16:at + 24])
        if scale and not 0.5 <= length / scale <= 30:
            raise Issue("视频需要 0.5 至 30 秒：%s" % path)
    return {"width": width, "height": height}


def image_warnings(manifest, files, infos, uses, warnings):
    grouped = {}

    def icon_note(key, message):
        grouped.setdefault(message, []).append(key)

    for path, info in sorted(infos.items()):
        size = len(files[path])
        if any(k == "page.background" for _, k, _ in uses.get(path, [])) and size > 2_000_000:
            warnings.append("%s 有 %.1f MB：page.background 建议不超过 2 MB（柔和的图可以缩小尺寸或减少细节）"
                            % (path, size / 1e6))
        elif size > 2 * MiB:
            warnings.append("%s 有 %.1f MiB，文件偏大（主题包越小导入越快）" % (path, size / MiB))
        for kind, key, template in uses.get(path, []):
            ratio = info.width / float(info.height)
            if kind == "icon":
                if info.kind == "png" and max(info.width, info.height) < 54:
                    icon_note(key, "图标只有 %s，会发虚（建议 90 × 90 的 @3x PNG）" % describe(info))
                if info.kind == "png" and max(info.width, info.height) > 180:
                    icon_note(key, "图标有 %s，偏大（建议 90 × 90）" % describe(info))
                if not 0.75 <= ratio <= 1.33:
                    icon_note(key, "图标不是方形（%s），会被缩小以适配" % describe(info))
                if template and info.kind == "png" and not info.alpha:
                    icon_note(key, "模板图标（template 为 true）没有透明通道，会显示成一个实心方块")
                elif template and info.opaque_ratio is not None and info.opaque_ratio > 0.92:
                    icon_note(key, "模板图标几乎没有透明区域，会显示成一个色块")
                if template and info.colorful:
                    icon_note(key, "图标是彩色的，但 template 为 true，颜色会被换成单色；要保留原色请设 \"template\": false")
            elif kind == "image" and key in RECOMMENDED:
                want = RECOMMENDED[key]
                if key == "mine.header" and manifest.layout.get("mineHeader") == "fullBleed":
                    want = MINE_BLEED
                if key == "mine.header.large" and manifest.layout.get("mineHeader") == "fullBleed":
                    want = MINE_BLEED_LARGE
                target = want[0] / float(want[1])
                if abs(ratio - target) / target > 0.25:
                    warnings.append("%s 的比例 %s 和推荐的 %d × %d 差得多，会被裁切或留空"
                                    % (key, describe(info), want[0], want[1]))
                if info.width < want[0] * 0.5 and info.kind == "png":
                    warnings.append("%s 只有 %s，在手机上会模糊（推荐 %d × %d）" % (key, describe(info), want[0], want[1]))
            elif kind == "preview":
                if abs(ratio - 3.75) / 3.75 > 0.4:
                    warnings.append("preview 的比例 %s 和推荐的 900 × 240 差得多" % describe(info))
            elif kind == "image" and key in STRIP_KEYS:
                frames = info.width // max(info.height, 1)
                if info.height < 48:
                    warnings.append("%s 每帧只有 %d px，会模糊（推荐 72–96）" % (key, info.height))
                if frames == 2:
                    warnings.append("%s 只有 2 帧，动画会很生硬" % key)
    for mode in ("light", "dark"):
        palette = manifest.light if mode == "light" else manifest.dark
        page = over(rgba(palette.get("page") or SYSTEM[mode]["page"]), rgba("#FFFFFF" if mode == "light" else "#000000"))
        images = manifest.images if mode == "light" else manifest.dark_images
        for key in VISIBLE_KEYS:
            path = images.get(key)
            info = infos.get(path)
            if not info or len(info.samples) < 20:
                continue
            ratios = [contrast(px + (1.0,), page) for px in info.samples]
            seen = sum(1 for r in ratios if r >= 1.8) / float(len(ratios))
            edges = sum(1 for r in ratios if r >= 3.0) / float(len(ratios))
            if seen < 0.3 and edges < 0.08:
                warnings.append("%s：%s 在%s的 page 上几乎看不见（只有 %d%% 的像素和底色拉得开）。"
                                "两种模式共用时请用深色描边 + 浅色填充，或分别给 light/dark 两张"
                                % ("浅色" if mode == "light" else "深色", key, "浅色" if mode == "light" else "深色", seen * 100))
    for message, keys in grouped.items():
        keys = sorted(set(keys))
        shown = "、".join(keys[:6]) + ("等 %d 个" % len(keys) if len(keys) > 6 else "")
        warnings.append("%s：%s" % (shown, message))


def manifest_warnings(manifest, warnings):
    tabs_given = [t for t in TABS if "tab.%s.normal" % t in manifest.icons or "tab.%s.selected" % t in manifest.icons]
    for t in tabs_given:
        if ("tab.%s.normal" % t in manifest.icons) != ("tab.%s.selected" % t in manifest.icons):
            warnings.append("tab.%s 只给了普通或选中其中一个图标，另一个状态会是系统图标，风格不统一" % t)
    core = ["home", "dynamics", "mine"]
    if tabs_given and any(t not in tabs_given for t in core):
        missing = [t for t in core if t not in tabs_given]
        warnings.append("底栏图标没给全（缺 %s），这些栏目会显示系统图标，和自绘图标混在一起" % "、".join(missing))
    elif tabs_given and "search" not in tabs_given:
        warnings.append("没给 tab.search 图标：底栏的搜索栏目仍是系统放大镜")
    if manifest.layout.get("tabLabels") == "hidden" and not tabs_given:
        warnings.append("layout.tabLabels 为 hidden 但没有自绘底栏图标：只剩系统图标，不好认")
    if manifest.layout.get("largeScreens") == "adapted" and not any(
            k in manifest.images for k in ("home.header", "mine.header", "home.header.large", "mine.header.large")):
        warnings.append("layout.largeScreens 为 adapted 但没有首页顶区图或我的页头图，这个选项不起作用")
    if manifest.layout.get("mineHeader") == "fullBleed" and "mine.header" not in manifest.images:
        warnings.append("layout.mineHeader 为 fullBleed 但没有 mine.header 图片，这个选项不起作用")
    if manifest.layout.get("largeScreens") or any(k.endswith(".large") for k in manifest.images):
        warnings.append("用到了 largeScreens 或 .large 宽屏图：需要轻哩 1.0.72 及以上，更早的版本会拒绝导入")
    if manifest.videos or manifest.dark_videos:
        warnings.append("用到了 videos（视频背景）：需要轻哩 1.0.71 及以上，更早的版本会拒绝导入")
    elif manifest.extended_strips:
        warnings.append("用到了帧条节奏、单动画刷新头或超出原规格的帧条：需要轻哩 1.0.70 及以上，更早的版本会拒绝导入")
    elif manifest.uses_new:
        warnings.append("用到了 layout、commentPage、page.background 或新版刷新、点赞帧条：需要轻哩 1.0.70 及以上，更早的版本会拒绝导入")
    elif "video.like.selected" in manifest.icons:
        warnings.append("已赞图标需要轻哩 1.0.70 及以上才会显示，更早的版本会忽略这个图标键")
    if not manifest.preview and "home.header" not in manifest.images:
        warnings.append("没有 preview 也没有 home.header：主题列表里只显示色块")


def manifest_summary(raw):
    return raw if isinstance(raw, dict) else None


def validate_bytes(data, name="theme"):
    errors, warnings = [], []
    stats = {"files": 0, "bytes": 0, "pixels": 0, "archiveBytes": len(data)}
    raw = None
    try:
        if not data or len(data) > ARCHIVE_LIMIT:
            raise Issue("主题包为空或超过 30 MiB")
        bare = is_manifest(data)
        if bare:
            body = data[3:] if data.startswith(b"\xef\xbb\xbf") else data
            files = {"theme.json": body}
            stats["files"], stats["bytes"] = 1, len(body)
        else:
            files = read_archive(data, errors, warnings, stats)
        raw = load_json(files["theme.json"], warnings)
        manifest = parse_manifest(raw, errors)
        if manifest is not None:
            if bare and (manifest.preview or manifest.icons or manifest.images or manifest.videos or
                         (isinstance(raw, dict) and (raw.get("icons") or raw.get("images") or raw.get("videos")
                                                     or "preview" in raw))):
                errors.append("单独导入的 theme.json 不能引用图片；带图片的主题请导入 .lilitetheme 主题包")
            elif not bare:
                check_resources(manifest, files, errors, warnings, stats)
            colour_warnings(manifest, warnings)
            manifest_warnings(manifest, warnings)
        if stats["archiveBytes"] > 10 * MiB:
            warnings.append("主题包有 %.1f MiB，偏大（多数主题 1–5 MiB 就够）" % (stats["archiveBytes"] / MiB))
    except Issue as issue:
        errors.append(str(issue))
    warnings = list(dict.fromkeys(warnings))
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "manifest": manifest_summary(raw), "stats": stats}


def validate_path(path):
    try:
        with open(path, "rb") as handle:
            data = handle.read(ARCHIVE_LIMIT + 1)
    except OSError as error:
        return {"ok": False, "errors": ["无法读取文件：%s" % error], "warnings": [], "manifest": None,
                "stats": {"files": 0, "bytes": 0, "pixels": 0}}
    return validate_bytes(data, path)


def main(argv):
    args = [a for a in argv if a != "--json"]
    if len(args) != 1 or args[0] in ("-h", "--help"):
        sys.stderr.write("用法：python3 -I validate_pack.py <file.lilitetheme|theme.json> [--json]\n")
        return 2
    result = validate_path(args[0])
    if "--json" in argv:
        sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    else:
        m = result["manifest"] or {}
        title = "%s（%s）" % (m.get("name", "?"), m.get("id", "?")) if m else args[0]
        print(("通过：" if result["ok"] else "不通过：") + title)
        for e in result["errors"]:
            print("  错误：" + e)
        for w in result["warnings"]:
            print("  提醒：" + w)
        s = result["stats"]
        print("  %d 个文件，解包 %d 字节，图片共 %d 像素" % (s["files"], s["bytes"], s["pixels"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
