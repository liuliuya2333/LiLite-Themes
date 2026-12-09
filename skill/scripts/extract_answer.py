#!/usr/bin/env python3
"""Turn a model's answer (SKILL.md output format) into a working folder.

    python3 -I extract_answer.py answer.md <workdir>      (use - to read the answer from stdin)

The answer lists each file as a line `文件: <path>` followed by a fenced code block. Only
theme.json and art/<name>.svg are written; anything else is reported and skipped. An existing
workdir is emptied of theme.json and art/ first, so a new answer never mixes with an old one.
"""
import re
import shutil
import sys
from pathlib import Path

HEADER = re.compile(r"^\s*(?:[#>*\-\s]*)(?:\*\*)?\s*(?:文件|File|file)\s*[:：]\s*(?:\*\*)?\s*`?([^`*\s]+)`?\s*(?:\*\*)?\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w+-]*)\s*$")
ALLOWED = re.compile(r"(theme\.json|art/[A-Za-z0-9][A-Za-z0-9_.-]*\.svg)")


def next_header(lines, start):
    """Whether the next non-blank line is a `文件:` header."""
    for line in lines[start:start + 3]:
        if line.strip():
            return HEADER.match(line) is not None
    return False


def parse(text):
    """[(path, body)] in order of appearance."""
    lines = text.splitlines()
    files, i, pending = [], 0, None
    while i < len(lines):
        line = lines[i]
        header = HEADER.match(line)
        if header:
            pending = header.group(1).strip().lstrip("./")
            i += 1
            continue
        fence = FENCE.match(line)
        if fence and pending is None and next_header(lines, i + 1):
            # A fence around the whole answer (or a group of files): look inside it.
            i += 1
            continue
        if fence:
            marker = fence.group(1)
            body = []
            i += 1
            while i < len(lines) and not re.match(r"^\s*" + re.escape(marker[0]) + "{%d,}\\s*$" % len(marker), lines[i]):
                body.append(lines[i])
                i += 1
            i += 1
            content = "\n".join(body).strip("\n") + "\n"
            path = pending
            if path is None:
                # A block without a header: accept a leading "<!-- 文件: art/x.svg -->" comment.
                first = re.match(r"\s*<!--\s*(?:文件|File)\s*[:：]\s*(\S+?)\s*-->", content)
                if first:
                    path = first.group(1)
            if path:
                files.append((path, content))
            pending = None
            continue
        i += 1
    return files


def extract(text, workdir):
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    if (workdir / "theme.json").exists():
        (workdir / "theme.json").unlink()
    if (workdir / "art").exists():
        shutil.rmtree(workdir / "art")
    written, skipped = [], []
    for path, body in parse(text):
        if not ALLOWED.fullmatch(path):
            skipped.append(path)
            continue
        target = workdir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            skipped.append(path + "（重复，保留第一次出现的）")
            continue
        target.write_text(body, encoding="utf-8")
        written.append(path)
    return written, skipped


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("用法：python3 -I extract_answer.py answer.md <workdir>\n")
        return 2
    text = sys.stdin.read() if argv[0] == "-" else Path(argv[0]).read_text(encoding="utf-8")
    written, skipped = extract(text, argv[1])
    print("写入 %d 个文件：%s" % (len(written), "、".join(written)))
    if skipped:
        print("跳过：%s" % "、".join(skipped))
    if "theme.json" not in written:
        print("错误：答案里没有 theme.json")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
