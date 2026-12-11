#!/usr/bin/env python3
"""Build a .lilitetheme from a working folder: theme.json + art/*.svg (and optional PNG/PDF).

    python build_pack.py <workdir> [-o out.lilitetheme]

theme.json in the working folder refers to its art as "art/<name>.svg" (or art/<name>.png,
assets/<name>.png|pdf, which are copied as they are). Each SVG is rendered at the pixel size the
guide recommends for the key that uses it, written to assets/<name>.png, and the reference is
rewritten. Strip keys (state.loadingStrip, tab.home.selectedStrip, ...) take an SVG of one frame
with {{expressions}} in it, rendered once per frame and joined left to right, or an SVG that is
already a horizontal strip (viewBox N:1). The pack is zipped the way the app wants it and then
checked with validate_pack.py. Needs: pip install resvg-py pillow  (or cairosvg instead of resvg-py).
"""
import argparse
import ast
import base64
import importlib.util
import io
import json
import math
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def load_validator():
    spec = importlib.util.spec_from_file_location("lilite_validate_pack", HERE / "validate_pack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


V = load_validator()

ICON = (90, 90)
SIZES = {"home.header": (1200, 465), "mine.header": (1200, 1000), "tab.background": (1200, 192),
         "home.header.large": (2752, 400), "mine.header.large": (1200, 1000),
         "state.empty": (360, 264), "state.empty.search": (360, 264), "state.empty.comments": (360, 264),
         "state.failure": (360, 264), "state.loading": (288, 216), "player.thumb": (60, 60),
         "preview": (900, 240), "page.background": (1290, 2796)}
MINE_BLEED = (1290, 1200)
MINE_BLEED_LARGE = (2460, 1200)
# Strip keys: (frame side in px, default frame count).
STRIPS = {"state.loadingStrip": (96, 8), "state.refreshStrip": (72, 6), "player.loadingStrip": (72, 8),
          "state.refreshPullStrip": (120, 8), "state.refreshReadyStrip": (120, 4), "state.refreshFinishStrip": (120, 4),
          "player.thumbStrip": (60, 6), "tab.home.selectedStrip": (72, 8), "tab.search.selectedStrip": (72, 8),
          "tab.dynamics.selectedStrip": (72, 8), "tab.mine.selectedStrip": (72, 8),
          "tab.messages.selectedStrip": (72, 8), **V.LIKE_STRIPS}


class BuildError(Exception):
    pass


# --- rendering ----------------------------------------------------------------------------

def _renderer():
    try:
        import resvg_py  # noqa: F401
        return "resvg"
    except ImportError:
        pass
    try:
        import cairosvg  # noqa: F401
        return "cairosvg"
    except (ImportError, OSError):
        pass
    for tool in ("resvg", "rsvg-convert"):
        if shutil.which(tool):
            return tool
    raise BuildError("没有可用的 SVG 渲染器。请先运行：python3 -m pip install resvg-py pillow")


def render_svg(svg_text, width, height):
    """Render SVG text to an RGBA Pillow image of exactly width × height."""
    from PIL import Image
    svg_text = set_root_size(svg_text, width, height)
    kind = _renderer()
    if kind == "resvg":
        import resvg_py
        if hasattr(resvg_py, "svg_to_bytes"):
            data = resvg_py.svg_to_bytes(svg_string=svg_text, width=width, height=height)
            data = bytes(data)
        else:
            data = base64.b64decode(resvg_py.svg_to_base64(svg_string=svg_text, width=width, height=height))
    elif kind == "cairosvg":
        import cairosvg
        data = cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), output_width=width, output_height=height)
    else:
        args = ([kind, "-w", str(width), "-h", str(height), "-", "-c"] if kind == "resvg"
                else [kind, "-w", str(width), "-h", str(height), "-f", "png"])
        data = subprocess.run(args, input=svg_text.encode("utf-8"), stdout=subprocess.PIPE, check=True).stdout
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    if image.size != (width, height):
        image = image.resize((width, height), Image.LANCZOS)
    return image


ROOT_RE = re.compile(r"<svg\b[^>]*>", re.S)


def svg_root(svg_text):
    match = ROOT_RE.search(svg_text)
    if not match:
        raise BuildError("不是 SVG（找不到 <svg> 根元素）")
    return match


def view_box(svg_text):
    tag = svg_root(svg_text).group(0)
    box = re.search(r'viewBox\s*=\s*["\']\s*([-0-9.eE+]+)[\s,]+([-0-9.eE+]+)[\s,]+([0-9.eE+]+)[\s,]+([0-9.eE+]+)', tag)
    if box:
        w, h = float(box.group(3)), float(box.group(4))
    else:
        w = re.search(r'\bwidth\s*=\s*["\']\s*([0-9.]+)', tag)
        h = re.search(r'\bheight\s*=\s*["\']\s*([0-9.]+)', tag)
        if not (w and h):
            raise BuildError("SVG 根元素需要 viewBox（例如 viewBox=\"0 0 90 90\"）")
        w, h = float(w.group(1)), float(h.group(1))
    if w <= 0 or h <= 0:
        raise BuildError("SVG 的 viewBox 宽高必须大于 0")
    return w, h


def set_root_size(svg_text, width, height):
    match = svg_root(svg_text)
    tag = match.group(0)
    vw, vh = view_box(svg_text)
    new = re.sub(r'\s(width|height)\s*=\s*("[^"]*"|\'[^\']*\')', "", tag)
    if "viewBox" not in new:
        new = new[:-1].rstrip("/") + ' viewBox="0 0 %g %g"' % (vw, vh) + ("/>" if tag.endswith("/>") else ">")
    new = new.replace("<svg", '<svg width="%d" height="%d"' % (width, height), 1)
    return svg_text[:match.start()] + new + svg_text[match.end():]


SAFE_FUNCS = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "abs": abs, "min": min, "max": max,
              "round": round, "sqrt": math.sqrt, "floor": math.floor, "ceil": math.ceil, "pow": pow}
EXPR_RE = re.compile(r"\{\{(.*?)\}\}", re.S)


def evaluate(expr, names):
    tree = ast.parse(expr.strip(), mode="eval")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Num):  # Python 3.7
            return node.n
        if isinstance(node, ast.Name):
            if node.id in names:
                return names[node.id]
            raise BuildError("帧表达式里有未知名字：%s（可用 i n t p pi 和 sin cos abs min max sqrt）" % node.id)
        if isinstance(node, ast.BinOp):
            a, b = ev(node.left), ev(node.right)
            ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                   ast.Div: lambda: a / b, ast.Mod: lambda: a % b, ast.Pow: lambda: a ** b,
                   ast.FloorDiv: lambda: a // b}
            for op, fn in ops.items():
                if isinstance(node.op, op):
                    return fn()
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.IfExp):
            return ev(node.body) if ev(node.test) else ev(node.orelse)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            a, b = ev(node.left), ev(node.comparators[0])
            cmp = {ast.Lt: a < b, ast.LtE: a <= b, ast.Gt: a > b, ast.GtE: a >= b, ast.Eq: a == b, ast.NotEq: a != b}
            for op, v in cmp.items():
                if isinstance(node.ops[0], op):
                    return v
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SAFE_FUNCS
                and not node.keywords):
            return SAFE_FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise BuildError("帧表达式只支持算术：{{%s}}" % expr.strip()[:60])
    return ev(tree)


def fill_frame(svg_text, index, count):
    names = {"i": index, "n": count, "t": index / float(count),
             "p": index / float(count - 1) if count > 1 else 1.0, "pi": math.pi}

    def sub(match):
        value = evaluate(match.group(1), names)
        if isinstance(value, bool):
            value = int(value)
        return ("%.3f" % value).rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
    return EXPR_RE.sub(sub, svg_text)


def lint_svg(svg_text, name, notes):
    lowered = svg_text.lower()
    if "<!entity" in lowered or "<!doctype" in lowered:
        raise BuildError("%s：SVG 里不能有 <!DOCTYPE> 或 <!ENTITY>" % name)
    if "<script" in lowered or "<foreignobject" in lowered:
        raise BuildError("%s：SVG 里不能有 <script> 或 <foreignObject>" % name)
    for ref in re.findall(r'(?:href\s*=\s*["\']|url\(\s*["\']?)([^"\')\s]+)', svg_text):
        if not (ref.startswith("#") or ref.startswith("data:image/")):
            raise BuildError("%s：SVG 只能引用自身的 #id，不能引用外部文件或网址：%s" % (name, ref[:60]))
    if re.search(r"<text\b", svg_text):
        notes.append("%s：SVG 里有 <text>。图里不要写字（字体不一定有，也不随系统字号变化）" % name)
    if re.search(r"<animate|@keyframes", svg_text):
        notes.append("%s：SVG 动画（<animate>/CSS）不会被渲染；动画请用帧条键和 {{t}}" % name)


def check_xml(svg_text, name):
    import xml.etree.ElementTree as ET
    try:
        ET.fromstring(svg_text)
    except ET.ParseError as error:
        raise BuildError("%s：SVG 不是合法的 XML（%s）" % (name, error))


# --- planning -----------------------------------------------------------------------------

def stem_of(path):
    stem = Path(path).stem
    stem = re.sub(r"@[23]x$", "", stem)
    stem = re.sub(r"[^a-zA-Z0-9_.-]", "-", stem).strip("-.")
    if not stem or not stem[0].isalnum():
        stem = "a" + stem
    return stem[:60]


def usages(manifest):
    """[(json path for rewriting, key, source path)] for every file reference."""
    found = []
    if isinstance(manifest.get("preview"), str):
        found.append((("preview",), "preview", manifest["preview"]))
    for key, row in (manifest.get("icons") or {}).items():
        if isinstance(row, dict) and isinstance(row.get("file"), str):
            found.append((("icons", key, "file"), "icon:" + key, row["file"]))
    for key, value in (manifest.get("images") or {}).items():
        path = ("images", key)
        if key == "state.refreshStrip" and isinstance(value, dict) and "loop" in value:
            path += ("loop",)
            value = value["loop"]
        if isinstance(value, str):
            found.append((path, key, value))
        elif isinstance(value, dict):
            for mode in ("light", "dark"):
                if isinstance(value.get(mode), str):
                    found.append((path + (mode,), key, value[mode]))
    for key, value in (manifest.get("videos") or {}).items():
        if isinstance(value, str):
            found.append((("videos", key), "video:" + key, value))
        elif isinstance(value, dict):
            for mode in ("light", "dark"):
                if isinstance(value.get(mode), str):
                    found.append((("videos", key, mode), "video:" + key, value[mode]))
    return found


def target_for(key, manifest):
    if key == "icon:video.like.selected":
        return ("icon", 72, 72)
    if key.startswith("icon:"):
        return ("icon",) + ICON
    if key in STRIPS:
        return ("strip",) + STRIPS[key]
    if key == "mine.header" and (manifest.get("layout") or {}).get("mineHeader") == "fullBleed":
        return ("image",) + MINE_BLEED
    if key == "mine.header.large" and (manifest.get("layout") or {}).get("mineHeader") == "fullBleed":
        return ("image",) + MINE_BLEED_LARGE
    if key in SIZES:
        return ("image",) + SIZES[key]
    return ("image", 1200, 1200)


def fit(target_w, target_h, vw, vh, box):
    """Output pixels for an SVG of aspect vw:vh rendered for a target size."""
    aspect = vw / vh
    if box:  # Icons: inside the box, long side on its edge.
        if aspect >= 1:
            return target_w, max(1, round(target_w / aspect))
        return max(1, round(target_h * aspect)), target_h
    w = target_w
    h = max(1, round(w / aspect))
    scale = min(1.0, 4096.0 / max(w, h), math.sqrt(4_000_000.0 / (w * h)))
    return max(1, int(w * scale)), max(1, int(h * scale))


def render_strip(svg_text, side, default_count, name, notes):
    from PIL import Image
    # Reject an oversized template before allocating its canvas or rendering individual frames.
    max_frames = min(4096 // side, V.STRIP_BUDGET // (side * side * 4))
    vw, vh = view_box(svg_text)
    root = svg_root(svg_text).group(0)
    frames = re.search(r'data-frames\s*=\s*["\'](\d+)', root)
    if EXPR_RE.search(svg_text):
        count = int(frames.group(1)) if frames else default_count
        if not 2 <= count <= max_frames:
            raise BuildError("%s：data-frames 需要 2 至 %d" % (name, max_frames))
        if abs(vw / vh - 1) > 0.01:
            raise BuildError("%s：帧模板 SVG 需要正方形 viewBox（一帧）" % name)
        strip = Image.new("RGBA", (side * count, side), (0, 0, 0, 0))
        rendered = []
        for i in range(count):
            frame_svg = fill_frame(svg_text, i, count)
            check_xml(frame_svg, name)
            frame = render_svg(frame_svg, side, side)
            rendered.append(frame.tobytes())
            strip.paste(frame, (i * side, 0))
        if len(set(rendered)) == 1:
            notes.append("%s：每一帧都一样，动画不会动（{{t}} 表达式要改变位置、角度或透明度）" % name)
        return strip
    count = round(vw / vh)
    if 2 <= count <= max_frames and abs(vw / vh - count) < 0.01:
        check_xml(svg_text, name)
        return render_svg(svg_text, side * count, side)
    raise BuildError("%s：帧条 SVG 要么是一帧的正方形模板（含 {{t}} 等表达式），要么是 N:1 的横条（N 为 2–%d）" % (name, max_frames))


def build(workdir, output, stage=None, quiet=False):
    workdir = Path(workdir).resolve()
    source = workdir / "theme.json"
    if not source.is_file():
        raise BuildError("找不到 %s" % source)
    warnings = []
    try:
        manifest = V.load_json(source.read_bytes(), warnings)
    except V.Issue as issue:
        raise BuildError(str(issue))
    if not isinstance(manifest, dict):
        raise BuildError("theme.json 顶层应为 JSON 对象")
    notes = []
    outputs = {}   # (source, w, h, kind) -> asset path
    taken = {}     # asset name -> key tuple
    assets = {}    # asset path -> bytes
    for json_path, key, ref in usages(manifest):
        src = workdir / ref
        if ".." in Path(ref).parts or Path(ref).is_absolute():
            raise BuildError("引用路径不能跳出工作目录：%s" % ref)
        if ref.startswith("assets/") and (V.valid_asset(ref) or V.valid_video(ref)):
            if not src.is_file():
                raise BuildError("找不到 %s（%s 引用）" % (ref, key))
            assets[ref] = src.read_bytes()
            continue
        if not src.is_file():
            raise BuildError("找不到 %s（%s 引用）。图片放在 art/ 下，例如 art/header.svg" % (ref, key.replace("icon:", "icons.")))
        suffix = src.suffix.lower()
        if suffix == ".mp4":
            name = "assets/%s.mp4" % stem_of(ref)
            assets[name] = src.read_bytes()
            set_path(manifest, json_path, name)
            continue
        if suffix in (".png", ".pdf"):
            name = "assets/%s%s" % (stem_of(ref), suffix)
            if Path(ref).stem.endswith("@2x"):
                name = "assets/%s@2x%s" % (stem_of(ref), suffix)
            assets[name] = src.read_bytes()
            set_path(manifest, json_path, name)
            continue
        if suffix != ".svg":
            raise BuildError("%s：只支持 .svg、.png、.pdf" % ref)
        if json_path[:3] == ("images", "state.refreshStrip", "loop"):
            kind, a, b = "strip", 180, 20
        else:
            kind, a, b = target_for(key, manifest)
        svg_text = src.read_text(encoding="utf-8")
        lint_svg(svg_text, ref, notes)
        if kind == "strip":
            ident = (ref, "strip", a, b)
        else:
            vw, vh = view_box(svg_text)
            w, h = fit(a, b, vw, vh, kind == "icon")
            ident = (ref, "image", w, h)
            want = a / float(b)
            if kind == "image" and abs(vw / vh - want) / want > 0.15:
                notes.append("%s：viewBox 比例 %g:%g 和 %s 推荐的 %d × %d 不同，会被裁切或留白"
                             % (ref, vw, vh, key, a, b))
            if kind == "icon" and abs(vw / vh - 1) > 0.01:
                notes.append("%s：图标 viewBox 不是正方形" % ref)
        if ident not in outputs:
            base = stem_of(ref)
            name = "assets/%s.png" % base
            n = 2
            while name in taken and taken[name] != ident:
                name = "assets/%s-%d.png" % (base, n)
                n += 1
            taken[name] = ident
            if kind == "strip":
                image = render_strip(svg_text, a, b, ref, notes)
            else:
                check_xml(svg_text, ref)
                image = render_svg(svg_text, ident[2], ident[3])
                if kind == "icon" and image.getextrema()[3][0] == 255:
                    notes.append("%s：图标没有透明区域（整块不透明）。图标请用透明底" % ref)
            buffer = io.BytesIO()
            image.save(buffer, "PNG", optimize=True)
            assets[name] = buffer.getvalue()
            outputs[ident] = name
        set_path(manifest, json_path, outputs[ident])
    body = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_zip(output, body, assets)
    if stage:
        stage = Path(stage)
        if stage.exists():
            shutil.rmtree(stage)
        (stage / "assets").mkdir(parents=True)
        (stage / "theme.json").write_bytes(body)
        for name, data in assets.items():
            (stage / name).write_bytes(data)
    result = V.validate_path(str(output))
    result["buildNotes"] = notes
    return result


def set_path(manifest, json_path, value):
    node = manifest
    for part in json_path[:-1]:
        node = node[part]
    node[json_path[-1]] = value


def write_zip(output, manifest_bytes, assets):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_name(output.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        def add(name, data):
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
        add("theme.json", manifest_bytes)
        for name in sorted(assets):
            add(name, assets[name])
    tmp.replace(output)


def main(argv=None):
    parser = argparse.ArgumentParser(description="把 theme.json + art/*.svg 打成 .lilitetheme 并校验")
    parser.add_argument("workdir")
    parser.add_argument("-o", "--output", help="输出文件，默认 <workdir>/dist/<目录名>.lilitetheme")
    parser.add_argument("--stage", help="另外把解包后的内容写到这个目录（会先清空）")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出校验结果")
    args = parser.parse_args(argv)
    workdir = Path(args.workdir)
    output = Path(args.output) if args.output else workdir / "dist" / (workdir.resolve().name + ".lilitetheme")
    try:
        result = build(workdir, output, args.stage)
    except BuildError as error:
        if args.json:
            print(json.dumps({"ok": False, "errors": [str(error)], "warnings": [], "manifest": None,
                              "stats": {"files": 0, "bytes": 0, "pixels": 0}, "buildNotes": []}, ensure_ascii=False))
        else:
            print("构建失败：" + str(error))
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(("已生成 " if result["ok"] else "已生成但校验不通过 ") + str(output))
        for e in result["errors"]:
            print("  错误：" + e)
        for n in result["buildNotes"]:
            print("  构建提醒：" + n)
        for w in result["warnings"]:
            print("  提醒：" + w)
        s = result["stats"]
        print("  %d 个文件，ZIP %d 字节，图片共 %d 像素" % (s["files"], s.get("archiveBytes", 0), s["pixels"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
