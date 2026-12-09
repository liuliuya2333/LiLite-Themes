# 轻哩主题制作 skill

让任意大模型按 [SKILL.md](SKILL.md) 做出能直接导入轻哩的主题包：模型只写 `theme.json` 和原创 SVG，这里的脚本负责渲染、打包、校验和出预览图。格式说明见 [docs/theme-pack.md](../docs/theme-pack.md)。

## 怎么用

- **普通聊天（DeepSeek、通义、Kimi 等）**：把 SKILL.md 全文作为系统提示词（或第一条消息），再说“做一个以「某某」为主题的轻哩主题，输出所有文件”。把回答存成 `answer.md`，用下面的命令变成主题包。
- **Claude Code / Claude 的 skill**：把整个 `theme-skill` 文件夹放进 skills 目录（例如 `~/.claude/skills/lilite-theme/`）。模型能自己运行脚本、看预览图再修改。
- 用 deepseek-flash 测过：每个主题输出约 1.5–2.5 万 token（含思考），`max_tokens` 至少给 32000。

## 命令

```sh
# 一次性准备（Python 3.9+；3.9 上加 --only-binary :all:，避免从源码编译 resvg）
python3 -m venv ~/.lilite-theme-venv
~/.lilite-theme-venv/bin/pip install --only-binary :all: resvg-py pillow

# 回答 → 工作目录（theme.json + art/*.svg）
python3 -I scripts/extract_answer.py answer.md work/my-theme
# 渲染、打包、校验（退出码 0 = 轻哩能导入）
~/.lilite-theme-venv/bin/python scripts/build_pack.py work/my-theme -o my-theme.lilitetheme
# 只校验（标准库即可；也可校验别人做的包或单独的 theme.json）
python3 -I scripts/validate_pack.py my-theme.lilitetheme [--json]
# 浅色 / 深色模拟截图：首页、我的、视频详情
~/.lilite-theme-venv/bin/python scripts/preview.py my-theme.lilitetheme -o previews
```

Windows 把 `~/.lilite-theme-venv/bin/python` 换成 `%USERPROFILE%\.lilite-theme-venv\Scripts\python`。没有 resvg-py 时 build_pack 也会用 cairosvg 或命令行的 `resvg` / `rsvg-convert`。

`validate_pack.py --json` 输出一个对象：`{"ok", "errors", "warnings", "manifest", "stats": {"files", "bytes", "pixels", …}}`。`errors` 是轻哩会拒绝导入的问题，`warnings` 是能导入但可能难看的地方（对比度、缺深色配色、图片比例或体积）。`manifest` 是能解析时的 theme.json 原文对象。

## 文件

| 路径 | 说明 |
|---|---|
| SKILL.md | 给模型的制作说明（输出格式、配色、画图、自检） |
| scripts/build_pack.py | SVG 按键位渲染成推荐尺寸的 PNG，帧条模板（`{{t}}` 表达式）逐帧渲染拼接，改写路径并打包 |
| scripts/validate_pack.py | 轻哩导入校验的 Python 移植（ZIP 结构、清单、图片解码限制），外加观感提醒 |
| scripts/preview.py | 模拟截图 |
| scripts/extract_answer.py | 把模型回答拆成文件 |
| examples/mint-soda、examples/lighthouse | 两个原创示例主题的源文件（后者用了 fullBleed 和隐藏底栏文字） |

示例构建：`~/.lilite-theme-venv/bin/python scripts/build_pack.py examples/lighthouse -o ../../build/theme-skill-out/lighthouse.lilitetheme`。
