#!/usr/bin/env python3
"""Validate theme folders and keep each meta.json consistent with its pack (standard library only).

On main, after a push (CI commits whatever --write changed; --since: only themes whose pack changed
after the commit index.json describes, as checking all of several thousand packs takes most of an hour):
    python3 -I scripts/check_packs.py --root . --write [--since <commit>]
In a pull request (read-only; scripts come from the base branch, not from the PR):
    python3 -I base/scripts/check_packs.py --root pr --base base --validator base/scripts/validate_pack.py
Locally, before opening a pull request:
    python3 -I scripts/check_packs.py --root .

Each themes/<id>/ may hold only pack.lilitetheme, meta.json, preview.png and cover.jpg (the store
cover made by scripts/make_covers.py: a JPEG of at most 300 KB). The pack must be at
most 20 MiB and pass `python3 -I scripts/validate_pack.py <pack> --json`; its theme.json id must
equal the folder name. meta.json needs "id" (the folder name); "ownerKey" (Base64 of a 32-byte
Ed25519 key) and "uploader" ({"mid","name","face","level"}) are optional. "official": true marks a
port of an official 哔哩哔哩 装扮: its author is listed as 哔哩哔哩官方 whatever the pack says.
"vipOnly": true makes the app download it for 大会员 accounts only. Both are set by the registry
owner (packs are not rewritten for them) and pass into index.json unchanged.

--write fills in the fields derived from the pack (name, author, version, description, sha256,
size, layout, accent, page, hasPreview, created, updated), writes preview.png from the pack (its
"preview" PNG, else the light home.header PNG, else none) and hides a theme that fails
(hidden / hiddenReason / hiddenBy "ci"). A theme hidden by CI is shown again once it passes;
themes hidden by reports or an administrator are left alone. A cover.jpg that is not a small JPEG
is an error in a pull request; with --write it is deleted (with coverOf) and made again by
make_covers.py. The rules match the relay's
Server/themes/lib/Meta.php in the app repository.

Exit status: 0 fine; 1 a check failed (with --write: only problems that could not be recorded
in meta.json, such as a folder whose name is not a theme id); 2 setup error.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

MAX_PACK = 20 * 1024 * 1024
ALLOWED_FILES = {"pack.lilitetheme", "meta.json", "preview.png", "cover.jpg"}
MAX_COVER = 300 * 1024
ID_RE = re.compile(
    r"\A(?:[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+"
    r"|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\Z"
)
UUID_ANY_RE = re.compile(r"\A[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z")
TIME_RE = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\Z")
FACE_HOST_RE = re.compile(r"\Ai[0-9]\.hdslb\.com\Z")
ORDER = [
    "id", "name", "author", "version", "description", "sha256", "size", "created", "updated",
    "uploader", "ownerKey", "hidden", "hiddenReason", "hiddenBy", "layout", "accent", "page", "hasPreview", "coverOf",
]
LAYOUT_KEYS = ["tabLabels", "mineHeader", "cards", "font", "largeScreens"]
OFFICIAL_AUTHOR = "哔哩哔哩官方"
IN_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def annotate(level: str, path: str, message: str) -> None:
    if IN_ACTIONS:
        safe = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::{level} file={path},title=主题校验::{safe}")
    else:
        label = {"error": "错误", "warning": "警告", "notice": "提示"}[level]
        print(f"{label} {path}: {message}")


def ordered(meta: dict) -> dict:
    out = {k: meta[k] for k in ORDER if k in meta}
    for k, v in meta.items():
        if k not in out:
            out[k] = v
    return out


def dump(meta: dict) -> bytes:
    return (json.dumps(ordered(meta), ensure_ascii=False, indent=4) + "\n").encode("utf-8")


def write_atomic(path: str, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def valid_owner_key(value: object) -> bool:
    if not isinstance(value, str) or len(value) != 44:
        return False
    try:
        raw = base64.b64decode(value, validate=True)
    except ValueError:
        return False
    return len(raw) == 32 and base64.b64encode(raw).decode() == value


def valid_uploader(value: object) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict) or set(value) != {"mid", "name", "face", "level"}:
        return False
    mid, name, face, level = value["mid"], value["name"], value["face"], value["level"]
    if not isinstance(mid, int) or isinstance(mid, bool) or mid <= 0:
        return False
    if not isinstance(name, str) or not name.strip() or len(name) > 32:
        return False
    if not isinstance(level, int) or isinstance(level, bool) or not 0 <= level <= 6:
        return False
    if not isinstance(face, str) or len(face) > 512 or not face.startswith("https://"):
        return False
    host = face[len("https://"):].split("/", 1)[0]
    return bool(FACE_HOST_RE.match(host)) and "/" in face[len("https://"):]


def run_validator(validator: str, pack: str) -> tuple[bool, list[str], list[str]]:
    try:
        proc = subprocess.run(
            [sys.executable, "-I", validator, pack, "--json"],
            capture_output=True, timeout=300, cwd=tempfile.gettempdir(),
        )
    except subprocess.TimeoutExpired:
        return False, ["校验超时（5 分钟）"], []
    try:
        result = json.loads(proc.stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        tail = proc.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["无输出"]
        return False, ["校验脚本输出无法解析：" + tail[0][:300]], []
    errors = [str(e) for e in result.get("errors") or []] if isinstance(result, dict) else []
    warnings = [str(w) for w in result.get("warnings") or []] if isinstance(result, dict) else []
    ok = proc.returncode == 0 and isinstance(result, dict) and result.get("ok") is True
    if not ok and not errors:
        errors = [f"校验未通过（退出码 {proc.returncode}）"]
    return ok, errors, warnings


def valid_cover(path: str) -> bool:
    """A JPEG (SOI marker first, EOI last) of at most 300 KB."""
    size = os.path.getsize(path)
    if size < 4 or size > MAX_COVER:
        return False
    with open(path, "rb") as fh:
        data = fh.read()
    return data[:3] == b"\xff\xd8\xff" and data.rstrip(b"\0")[-2:] == b"\xff\xd9"


def derive(pack: str) -> tuple[dict, bytes | None]:
    """Fields taken from a pack that already passed validate_pack.py, and its preview bytes."""
    with open(pack, "rb") as fh:
        data = fh.read()
    with zipfile.ZipFile(pack) as zf:
        manifest = json.loads(zf.read("theme.json").decode("utf-8-sig"))
        colors = manifest.get("colors") or {}
        light, dark = colors.get("light"), colors.get("dark")
        day = light if light is not None else (dark if dark is not None else {})
        night = dark if dark is not None else (light if light is not None else {})
        images = manifest.get("images") or {}
        header = images.get("home.header")
        if isinstance(header, dict):
            header = header.get("light") if header.get("light") is not None else header.get("dark")
        preview_path = None
        for candidate in (manifest.get("preview"), header):
            if isinstance(candidate, str) and candidate.endswith(".png"):
                preview_path = candidate
                break
        preview = zf.read(preview_path) if preview_path else None
    theme_id = manifest["id"]
    fields = {
        "id": theme_id.lower() if UUID_ANY_RE.match(theme_id) else theme_id,
        "name": manifest["name"],
        "author": manifest["author"],
        "version": manifest["version"],
        "description": manifest.get("description") or "",
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
    }
    layout_in = manifest.get("layout") or {}
    layout = {k: layout_in[k] for k in LAYOUT_KEYS if k in layout_in}
    # `.large` header pictures are drawn on iPad and iPhone Duo whatever largeScreens says: the
    # store lists such a theme as drawn for wide screens too (适配 iPad 和 Duo).
    if any(isinstance(k, str) and k.endswith(".large") for k in images):
        layout["largeScreens"] = "adapted"
    fields["layout"] = layout or None
    for key in ("accent", "page"):
        pair = {}
        if key in day:
            pair["light"] = day[key]
        if key in night:
            pair["dark"] = night[key]
        fields[key] = pair or None
    fields["hasPreview"] = preview is not None
    return fields, preview


def read_meta(path: str) -> tuple[dict | None, str | None]:
    try:
        with open(path, "rb") as fh:
            meta = json.loads(fh.read().decode("utf-8"))
    except FileNotFoundError:
        return None, "缺少 meta.json"
    except (OSError, ValueError) as exc:
        return None, f"meta.json 无法解析：{exc}"
    if not isinstance(meta, dict):
        return None, "meta.json 应为 JSON 对象"
    return meta, None


def check_folder(root: str, folder: str, validator: str) -> dict:
    """All checks for one theme folder. Returns a report dict."""
    rel = f"themes/{folder}"
    path = os.path.join(root, "themes", folder)
    report = {"folder": folder, "errors": [], "warnings": [], "meta": None, "meta_error": None, "fields": None, "preview": None}
    errors = report["errors"]
    names = sorted(os.listdir(path))
    for name in names:
        if os.path.islink(os.path.join(path, name)):
            errors.append(f"{rel}/{name} 不能是符号链接")
        elif name not in ALLOWED_FILES or not os.path.isfile(os.path.join(path, name)):
            errors.append(f"{rel}/ 里只能放 pack.lilitetheme、meta.json、preview.png 和 cover.jpg，发现 {name}")
    if errors:
        return report
    report["bad_cover"] = "cover.jpg" in names and not valid_cover(os.path.join(path, "cover.jpg"))
    meta, meta_error = read_meta(os.path.join(path, "meta.json"))
    report["meta_error"] = meta_error
    report["meta"] = meta
    if meta_error:
        errors.append(meta_error)
    elif meta.get("id") != folder:
        errors.append("meta.json 的 id 必须与目录名相同")
    if meta is not None:
        if "ownerKey" in meta and not valid_owner_key(meta["ownerKey"]):
            errors.append("ownerKey 需要 Base64 编码的 32 字节 Ed25519 公钥")
        if "uploader" in meta and not valid_uploader(meta["uploader"]):
            errors.append('uploader 需要 {"mid": 正整数, "name": 1–32 字, "face": "https://iN.hdslb.com/…", "level": 0–6} 或 null')
    pack = os.path.join(path, "pack.lilitetheme")
    if not os.path.isfile(pack) or os.path.islink(pack):
        errors.append("缺少 pack.lilitetheme")
        return report
    size = os.path.getsize(pack)
    if size > MAX_PACK:
        errors.append(f"主题包 {size} 字节，超过商店上限 20 MiB（jsDelivr 单文件上限）")
        return report
    ok, v_errors, v_warnings = run_validator(validator, pack)
    errors.extend(v_errors)
    report["warnings"].extend(v_warnings)
    if not ok:
        return report
    try:
        fields, preview = derive(pack)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        errors.append(f"无法读取主题包：{exc}")
        return report
    if fields["id"] != folder:
        errors.append(f"theme.json 的 id（{fields['id']}）必须与目录名 {folder} 相同")
    report["fields"] = fields
    report["preview"] = preview
    return report


def normalized(meta: dict | None, fields: dict, folder: str) -> dict:
    out = dict(meta or {})
    out["id"] = folder
    previous_sha = out.get("sha256")
    for key, value in fields.items():
        if key == "id":
            continue
        if value is None:
            out.pop(key, None)
        else:
            out[key] = value
    if out.get("official") is True:
        out["author"] = OFFICIAL_AUTHOR
    if not isinstance(out.get("created"), str) or not TIME_RE.match(out["created"]):
        out["created"] = now_iso()
    if previous_sha != fields["sha256"] or not isinstance(out.get("updated"), str) or not TIME_RE.match(out["updated"]):
        out["updated"] = now_iso()
    if "uploader" in out and not valid_uploader(out["uploader"]):
        out["uploader"] = None
    out.setdefault("uploader", None)
    if "ownerKey" in out and not valid_owner_key(out["ownerKey"]):
        del out["ownerKey"]
    if out.get("hiddenBy") == "ci" or out.get("hidden") is not True:
        out["hidden"] = False
        out.pop("hiddenReason", None)
        out.pop("hiddenBy", None)
    return out


def hide(meta: dict | None, folder: str, reason: str) -> dict:
    out = dict(meta or {"id": folder})
    if out.get("hidden") is True and out.get("hiddenBy") in ("reports", "admin"):
        return out
    out["id"] = folder
    out["hidden"] = True
    out["hiddenReason"] = ("自动校验未通过：" + reason)[:300]
    out["hiddenBy"] = "ci"
    return out


def packs_changed_since(root: str, since: str) -> set[str] | None:
    """Folders whose pack.lilitetheme was added or changed after `since` (git), or None if git can't tell."""
    try:
        out = subprocess.run(
            ["git", "-C", root, "diff", "--name-only", "--no-renames", "--diff-filter=AMT", since, "HEAD", "--", "themes/"],
            capture_output=True, text=True, check=True, timeout=300,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    changed = set()
    for line in out.splitlines():
        parts = line.split("/")
        if len(parts) == 3 and parts[0] == "themes" and parts[2] == "pack.lilitetheme":
            changed.add(parts[1])
    return changed


def changed_folders(root: str, base: str) -> tuple[list[str], list[str]]:
    """Folders under themes/ that differ between the PR checkout and the base checkout."""

    def snapshot(top: str) -> dict:
        out = {}
        themes = os.path.join(top, "themes")
        for folder in os.listdir(themes) if os.path.isdir(themes) else []:
            p = os.path.join(themes, folder)
            if folder.startswith(".") or not os.path.isdir(p) or os.path.islink(p):
                continue
            digest = hashlib.sha256()
            for name in sorted(os.listdir(p)):
                fp = os.path.join(p, name)
                digest.update(name.encode() + b"\0")
                if os.path.islink(fp):
                    digest.update(b"link:" + os.readlink(fp).encode())
                elif os.path.isfile(fp):
                    with open(fp, "rb") as fh:
                        digest.update(hashlib.sha256(fh.read()).digest())
            out[folder] = digest.hexdigest()
        return out

    now, before = snapshot(root), snapshot(base)
    changed = sorted(f for f in now if before.get(f) != now[f])
    removed = sorted(f for f in before if f not in now)
    return changed, removed


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate theme folders and normalise meta.json")
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录）")
    parser.add_argument("--write", action="store_true", help="补全 meta.json、生成 preview.png、隐藏不合格的主题")
    parser.add_argument("--base", help="PR 模式：目标分支的检出目录，只检查有改动的主题")
    parser.add_argument("--validator", help="validate_pack.py 的路径（默认与本脚本同目录）")
    parser.add_argument("--since", help="只检查这个提交之后主题包有增改的目录；git 认不出这个提交时检查全部")
    args = parser.parse_args()
    if args.write and args.base:
        print("错误：--write 与 --base 不能同时使用", file=sys.stderr)
        return 2

    root = os.path.abspath(args.root)
    failed_setup = False
    validator = os.path.abspath(args.validator or os.path.join(os.path.dirname(os.path.abspath(__file__)), "validate_pack.py"))
    if not os.path.isfile(validator):
        print(f"错误：找不到校验脚本 {validator}", file=sys.stderr)
        return 2
    themes_dir = os.path.join(root, "themes")
    folders = []
    for f in sorted(os.listdir(themes_dir) if os.path.isdir(themes_dir) else []):
        p = os.path.join(themes_dir, f)
        if f.startswith("."):
            continue
        if os.path.islink(p) or not os.path.isdir(p):
            annotate("error", f"themes/{f}", "themes/ 下只能放主题目录（不能是文件或符号链接）")
            failed_setup = True
            continue
        folders.append(f)
    base_dir = os.path.abspath(args.base) if args.base else None
    if args.since and not base_dir:
        changed = packs_changed_since(root, args.since)
        if changed is None:
            print(f"提示：git 认不出 {args.since}，检查全部主题")
        else:
            folders = [f for f in folders if f in changed]
            print(f"只检查 {args.since[:12]} 之后主题包有变化的 {len(folders)} 个主题")
    if base_dir:
        folders, removed = changed_folders(root, base_dir)
        for folder in removed:
            annotate("notice", f"themes/{folder}", f"此 PR 删除了主题 {folder}，合并前请确认是作者本人的意愿")

    failed = 1 if failed_setup else 0
    summary = []
    for folder in folders:
        rel = f"themes/{folder}"
        if not ID_RE.match(folder):
            annotate("error", rel, "目录名必须是主题 ID（小写反向域名或小写 UUID）")
            summary.append((folder, "目录名无效"))
            failed += 1
            continue
        report = check_folder(root, folder, validator)
        for w in report["warnings"]:
            annotate("warning", rel + "/pack.lilitetheme", w)
        if report.get("bad_cover"):
            if args.write:
                # Not the theme's fault: drop it, make_covers.py makes a new one.
                os.unlink(os.path.join(root, "themes", folder, "cover.jpg"))
                if isinstance(report["meta"], dict):
                    report["meta"].pop("coverOf", None)
                    write_atomic(os.path.join(root, "themes", folder, "meta.json"), dump(report["meta"]))
            else:
                report["errors"].append("cover.jpg 需要是不超过 300 KB 的 JPEG（通常不用自己提交，CI 会生成）")
        if base_dir:
            base_meta, _ = read_meta(os.path.join(base_dir, "themes", folder, "meta.json"))
            if base_meta is not None:
                if "ownerKey" in base_meta:
                    annotate("notice", rel, f"此 PR 修改了已从 App 发布的主题 {folder}（有发布密钥），合并前请确认是发布者本人")
                else:
                    annotate("notice", rel, f"此 PR 修改了已发布的主题 {folder}，合并前请确认作者身份")
            meta = report["meta"] or {}
            if meta.get("uploader") is not None:
                annotate("notice", rel + "/meta.json", "uploader 是 PR 作者自述的 B 站信息，合并前请核实")
            fields = report["fields"] or {}
            for key in ("name", "version", "sha256", "size"):
                if key in meta and key in fields and meta[key] != fields[key]:
                    annotate("warning", rel + "/meta.json", f"{key} 与主题包不一致，合并后 CI 会按主题包改正")
        if report["errors"]:
            for e in report["errors"]:
                annotate("error", rel, e)
            summary.append((folder, report["errors"][0]))
            meta_path = os.path.join(root, "themes", folder, "meta.json")
            if args.write and report["meta"] is not None:
                # Recorded as hidden in meta.json: the index drops it, the job itself succeeds.
                new = hide(report["meta"], folder, report["errors"][0])
                if new != report["meta"]:
                    write_atomic(meta_path, dump(new))
            else:
                # Without a readable meta.json there is nowhere to record it (and an ownerKey
                # may be at stake), so the folder stays as it is and the job fails visibly.
                failed += 1
            continue
        summary.append((folder, "通过"))
        if args.write:
            meta_path = os.path.join(root, "themes", folder, "meta.json")
            new = normalized(report["meta"], report["fields"], folder)
            if ordered(new) != ordered(report["meta"] or {}) or report["meta"] is None:
                write_atomic(meta_path, dump(new))
            preview_path = os.path.join(root, "themes", folder, "preview.png")
            preview = report["preview"]
            if preview is not None:
                current = None
                if os.path.isfile(preview_path):
                    with open(preview_path, "rb") as fh:
                        current = fh.read()
                if current != preview:
                    write_atomic(preview_path, preview)
            elif os.path.exists(preview_path):
                os.unlink(preview_path)

    passed = sum(1 for _, s in summary if s == "通过")
    print(f"检查了 {len(summary)} 个主题：{passed} 个通过，{len(summary) - passed} 个未通过")
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary and summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write("| 主题 | 结果 |\n|---|---|\n")
            for folder, status in summary:
                cell = status.replace("|", "\\|").replace("\n", " ")
                fh.write(f"| `{folder}` | {cell} |\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
