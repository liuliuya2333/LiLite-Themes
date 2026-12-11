#!/usr/bin/env python3
"""Rebuild index.json from themes/*/meta.json (standard library only).

    python3 -I scripts/build_index.py [--root .] [--commit SHA] [--check]

* Lists every theme whose meta.json is well formed and not hidden, newest "updated" first
  (ties by id).
* Drops ownerKey, hiddenReason, hiddenBy and coverOf; adds "pack", "preview" (null without a
  preview), "cover" (cover.jpg while coverOf equals sha256, else null; see make_covers.py) and
  "downloads" (always 0 here, the relay at czryz.ink fills in live counts).
* "commit" names the commit whose themes/ the index describes (default: git rev-parse HEAD).
  It must contain every listed file, so CI runs this after committing its own meta.json fixes.
* index.json is left alone when the list of themes is unchanged, so re-runs make no commits.

Exit status: 0 done (or unchanged), 1 --check found index.json out of date, 2 error.
The field order and the entry rules match Server/themes/lib/Meta.php in the app repository.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

SCHEMA = 1
ID_RE = re.compile(
    r"\A(?:[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+"
    r"|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\Z"
)
SHA_RE = re.compile(r"\A[0-9a-f]{64}\Z")
COMMIT_RE = re.compile(r"\A[0-9a-f]{40}\Z")
TIME_RE = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\Z")
ORDER = [
    "id", "name", "author", "version", "description", "sha256", "size", "created", "updated",
    "uploader", "ownerKey", "hidden", "hiddenReason", "hiddenBy", "layout", "accent", "page", "hasPreview", "coverOf",
]
PRIVATE = {"ownerKey", "hiddenReason", "hiddenBy", "coverOf"}


def warn(message: str) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("::warning title=索引::" + message.replace("%", "%25").replace("\n", "%0A"), file=sys.stderr)
    else:
        print("警告：" + message, file=sys.stderr)


def ordered(meta: dict) -> dict:
    out = {k: meta[k] for k in ORDER if k in meta}
    for k, v in meta.items():
        if k not in out:
            out[k] = v
    return out


def entry(meta: dict) -> dict:
    out = {k: v for k, v in ordered(meta).items() if k not in PRIVATE}
    theme_id = meta["id"]
    out["pack"] = f"themes/{theme_id}/pack.lilitetheme"
    out["preview"] = f"themes/{theme_id}/preview.png" if meta.get("hasPreview") is True else None
    # The store cover (scripts/make_covers.py), only while it was made from the published pack.
    out["cover"] = f"themes/{theme_id}/cover.jpg" if meta.get("coverOf") == meta.get("sha256") else None
    out["downloads"] = 0
    return out


def problem(meta: object, folder: str, root: str) -> str | None:
    """Why this meta.json cannot be listed, or None."""
    if not isinstance(meta, dict):
        return "meta.json 不是 JSON 对象"
    if meta.get("id") != folder:
        return "meta.json 的 id 与目录名不一致"
    for key in ("name", "author", "version"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            return f"meta.json 缺少 {key}"
    if not isinstance(meta.get("sha256"), str) or not SHA_RE.match(meta["sha256"]):
        return "meta.json 的 sha256 无效"
    if not isinstance(meta.get("size"), int) or isinstance(meta.get("size"), bool) or meta["size"] <= 0:
        return "meta.json 的 size 无效"
    for key in ("created", "updated"):
        if not isinstance(meta.get(key), str) or not TIME_RE.match(meta[key]):
            return f"meta.json 的 {key} 不是 ISO 8601 UTC 时间"
    if not os.path.isfile(os.path.join(root, "themes", folder, "pack.lilitetheme")):
        return "缺少 pack.lilitetheme"
    if meta.get("hasPreview") is True and not os.path.isfile(os.path.join(root, "themes", folder, "preview.png")):
        return "hasPreview 为 true 但缺少 preview.png"
    return None


def collect(root: str) -> list[dict]:
    themes_dir = os.path.join(root, "themes")
    themes = []
    for folder in sorted(os.listdir(themes_dir)) if os.path.isdir(themes_dir) else []:
        path = os.path.join(themes_dir, folder)
        if folder.startswith(".") or not os.path.isdir(path):
            continue
        if not ID_RE.match(folder):
            warn(f"跳过 themes/{folder}：目录名不是有效的主题 ID")
            continue
        try:
            with open(os.path.join(path, "meta.json"), "rb") as fh:
                meta = json.loads(fh.read().decode("utf-8"))
        except (OSError, ValueError) as exc:
            warn(f"跳过 themes/{folder}：无法读取 meta.json（{exc}）")
            continue
        reason = problem(meta, folder, root)
        if reason is not None:
            warn(f"跳过 themes/{folder}：{reason}")
            continue
        if meta.get("hidden") is True:
            continue
        if "coverOf" in meta and not os.path.isfile(os.path.join(path, "cover.jpg")):
            meta.pop("coverOf")
        themes.append(entry(meta))
    themes.sort(key=lambda t: t["id"])
    themes.sort(key=lambda t: t["updated"], reverse=True)
    return themes


def head_commit(root: str) -> str:
    try:
        out = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, check=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"错误：无法取得当前提交（{exc}），请用 --commit 指定") from exc
    return out.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild index.json from themes/*/meta.json")
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录）")
    parser.add_argument("--commit", help="索引描述的提交（默认 git rev-parse HEAD）")
    parser.add_argument("--output", help="输出文件（默认 <root>/index.json）")
    parser.add_argument("--check", action="store_true", help="只检查 index.json 是否需要更新")
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    output = os.path.abspath(args.output or os.path.join(root, "index.json"))
    themes = collect(root)

    previous = None
    try:
        with open(output, "rb") as fh:
            previous = json.loads(fh.read().decode("utf-8"))
    except (OSError, ValueError):
        previous = None
    if isinstance(previous, dict) and previous.get("schema") == SCHEMA and previous.get("themes") == themes:
        print(f"index.json 无变化（{len(themes)} 个主题）")
        return 0
    if args.check:
        print("index.json 需要更新", file=sys.stderr)
        return 1

    commit = args.commit or head_commit(root)
    if not COMMIT_RE.match(commit):
        print(f"错误：--commit 需要 40 位十六进制提交号，收到 {commit!r}", file=sys.stderr)
        return 2
    document = {
        "schema": SCHEMA,
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "themes": themes,
    }
    data = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix=".index-", dir=os.path.dirname(output))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, output)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    print(f"index.json 已更新：{len(themes)} 个主题，描述提交 {commit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
