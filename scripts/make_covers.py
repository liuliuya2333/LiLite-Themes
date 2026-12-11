#!/usr/bin/env python3
"""Make each theme's store cover: themes/<id>/cover.jpg, the light 我的 header picture made small.

The app's 主题商店 shows a theme on its 我的 page with this picture, so a card shows the theme's own
art instead of only its colours. The full picture in the pack is often 1–2 MB; the cover is at most
540 px wide, cut to at most 1.5 × its width from the top (the part the 我的 page shows first), as a
JPEG of at most 300 KB. Themes without a raster mine.header get no cover.

meta.json records the pack the cover was made from ("coverOf": its sha256). scripts/build_index.py
lists a cover only while coverOf equals the published sha256, so a new version never shows the old
picture; run this again after a pack changes (CI does, after check_packs.py --write).

    python3 scripts/make_covers.py --root . --write          # every theme whose cover is missing or stale
    python3 scripts/make_covers.py --root . --write --only <id> ...
    python3 scripts/make_covers.py --root .                  # list what would change

Needs Pillow (pip install pillow); on macOS without it, the system's sips is used instead.
Exit status: 0 fine; 1 some covers could not be made (those themes are listed without one); 2 setup error.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

WIDTH = 540
MAX_ASPECT = 1.5
MAX_BYTES = 300 * 1024
QUALITIES = (60, 45, 32)
RASTER = (".png", ".jpg", ".jpeg", ".webp", ".heic")
ORDER = [
    "id", "name", "author", "version", "description", "sha256", "size", "created", "updated",
    "uploader", "ownerKey", "hidden", "hiddenReason", "hiddenBy", "layout", "accent", "page", "hasPreview", "coverOf",
]

try:
    from PIL import Image  # type: ignore

    Image.MAX_IMAGE_PIXELS = 40_000_000
except ImportError:  # pragma: no cover - CI installs Pillow
    Image = None


def ordered(meta: dict) -> dict:
    out = {k: meta[k] for k in ORDER if k in meta}
    for k, v in meta.items():
        if k not in out:
            out[k] = v
    return out


def dump(meta: dict) -> bytes:
    return (json.dumps(ordered(meta), ensure_ascii=False, indent=4) + "\n").encode("utf-8")


def write_atomic(path: str, data: bytes) -> None:
    folder = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def header_bytes(pack: str) -> bytes | None:
    """The light (else dark) mine.header picture in the pack, if it is a raster image."""
    with zipfile.ZipFile(pack) as zf:
        manifest = json.loads(zf.read("theme.json").decode("utf-8-sig"))
        value = (manifest.get("images") or {}).get("mine.header")
        if isinstance(value, dict):
            value = value.get("light") if isinstance(value.get("light"), str) else value.get("dark")
        if not isinstance(value, str) or not value.lower().endswith(RASTER):
            return None
        try:
            return zf.read(value)
        except KeyError:
            return None


def page_colour(meta: dict) -> tuple[int, int, int]:
    """The theme's light page colour, behind any transparent part of the picture."""
    page = (meta.get("page") or {}).get("light")
    if isinstance(page, str) and len(page) == 7 and page.startswith("#"):
        try:
            return tuple(int(page[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]
        except ValueError:
            pass
    return (255, 255, 255)


def cover_with_pillow(data: bytes, background: tuple[int, int, int]) -> bytes:
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            ground = Image.new("RGB", im.size, background)
            ground.paste(im, mask=im.getchannel("A"))
            im = ground
        else:
            im = im.convert("RGB")
        w, h = im.size
        if h > w * MAX_ASPECT:
            im = im.crop((0, 0, w, int(w * MAX_ASPECT)))
            h = im.size[1]
        if w > WIDTH:
            im = im.resize((WIDTH, max(1, round(h * WIDTH / w))), Image.LANCZOS)
        for quality in QUALITIES:
            out = io.BytesIO()
            im.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
            if out.tell() <= MAX_BYTES:
                return out.getvalue()
    raise ValueError("封面压不到 300 KB")


def cover_with_sips(data: bytes, background: tuple[int, int, int]) -> bytes:
    del background  # sips has no compositing; official headers are opaque
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in")
        with open(src, "wb") as fh:
            fh.write(data)
        info = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", src], capture_output=True, text=True, check=True).stdout
        dims = {line.split(":")[0].strip(): int(line.split(":")[1]) for line in info.splitlines()[1:] if ":" in line}
        w, h = dims["pixelWidth"], dims["pixelHeight"]
        scale = min(1.0, WIDTH / w)
        out_w = max(1, round(w * scale))
        out_h = max(1, round(min(h, w * MAX_ASPECT) * scale))
        for quality in QUALITIES:
            dst = os.path.join(tmp, f"out-{quality}.jpg")
            cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality), "--resampleWidth", str(out_w), src, "--out", dst]
            subprocess.run(cmd, capture_output=True, check=True)
            if out_h < round(h * scale):
                # Keep the top: crop with the offset at the image's top edge.
                subprocess.run(["sips", "--cropToHeightWidth", str(out_h), str(out_w), "--cropOffset", "0", "0", dst], capture_output=True, check=True)
            if os.path.getsize(dst) <= MAX_BYTES:
                with open(dst, "rb") as fh:
                    return fh.read()
    raise ValueError("封面压不到 300 KB")


def make(data: bytes, background: tuple[int, int, int]) -> bytes:
    if Image is not None:
        return cover_with_pillow(data, background)
    return cover_with_sips(data, background)


def main() -> int:
    parser = argparse.ArgumentParser(description="Make themes/<id>/cover.jpg from each pack's mine.header")
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录）")
    parser.add_argument("--write", action="store_true", help="写入 cover.jpg 和 meta.json 的 coverOf")
    parser.add_argument("--force", action="store_true", help="已有且未过期的封面也重做")
    parser.add_argument("--only", nargs="*", help="只处理这些主题 ID")
    args = parser.parse_args()
    if Image is None and shutil.which("sips") is None:
        print("错误：需要 Pillow（pip install pillow），或在 macOS 上运行（用 sips）", file=sys.stderr)
        return 2
    themes = os.path.join(os.path.abspath(args.root), "themes")
    folders = args.only if args.only else sorted(os.listdir(themes))
    made = dropped = failed = 0
    for folder in folders:
        path = os.path.join(themes, folder)
        meta_path, pack, cover = (os.path.join(path, n) for n in ("meta.json", "pack.lilitetheme", "cover.jpg"))
        if folder.startswith(".") or os.path.islink(path) or not os.path.isfile(meta_path) or not os.path.isfile(pack):
            continue
        try:
            with open(meta_path, "rb") as fh:
                meta = json.loads(fh.read().decode("utf-8"))
        except (OSError, ValueError):
            continue
        sha = meta.get("sha256") if isinstance(meta, dict) else None
        if not isinstance(sha, str) or meta.get("hidden") is True:
            continue
        if not args.force and meta.get("coverOf") == sha and os.path.isfile(cover):
            continue
        try:
            data = header_bytes(pack)
            jpeg = make(data, page_colour(meta)) if data is not None else None
        except Exception as exc:  # noqa: BLE001 - one bad picture must not stop the rest
            print(f"警告 themes/{folder}: 无法生成封面（{exc}）", file=sys.stderr)
            jpeg, failed = None, failed + 1
        if jpeg is None:
            if "coverOf" in meta or os.path.exists(cover):
                dropped += 1
                if args.write:
                    meta.pop("coverOf", None)
                    write_atomic(meta_path, dump(meta))
                    if os.path.exists(cover):
                        os.unlink(cover)
            continue
        made += 1
        if args.write:
            write_atomic(cover, jpeg)
            meta["coverOf"] = sha
            write_atomic(meta_path, dump(meta))
        else:
            print(f"themes/{folder}: 需要生成封面（{len(jpeg)} 字节）")
    verb = "生成" if args.write else "待生成"
    print(f"封面：{verb} {made} 张，去掉 {dropped} 张，失败 {failed} 张")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
