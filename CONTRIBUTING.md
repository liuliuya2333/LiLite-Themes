# 通过 Pull Request 提交主题

在 App 里上传最简单（不需要 GitHub 账号，见 [README](README.md)）。如果你更习惯 GitHub，也可以提交 PR。

## 步骤

1. 按 [docs/theme-pack.md](docs/theme-pack.md) 做好主题包，并在轻哩里导入试用过。主题包不超过 20 MiB。
2. Fork 本仓库，新建目录 `themes/<主题 ID>/`。目录名必须和 `theme.json` 里的 `id` 完全一致（小写反向域名如 `io.github.yourname.sea`，或小写 UUID）。
3. 目录里只放两个文件：
   - `pack.lilitetheme`：主题包
   - `meta.json`：见下文
   不需要放 `preview.png`、`cover.jpg`，也不要改 `index.json`，合并后 CI 会自动生成。
4. 本地检查（可选，需要 Python 3.10+）：

   ```bash
   python3 -I scripts/check_packs.py --root .
   ```

5. 提交 PR。CI 会校验你改动的主题，未通过时会在 PR 里标出原因。维护者确认素材来源后合并。

## meta.json

最少只需要 `id`：

```json
{
    "id": "io.github.yourname.sea"
}
```

可以选填：

| 字段 | 说明 |
|---|---|
| `uploader` | 你的 B 站信息，在商店里显示为发布者：`{"mid": 123456, "name": "昵称", "face": "https://i0.hdslb.com/bfs/face/….jpg", "level": 6}`。四个字段都要有；`face` 必须是 `iN.hdslb.com` 上的头像地址。不填则显示为 `null`（只显示 `theme.json` 里的作者名）。 |
| `ownerKey` | 发布密钥（Base64 编码的 32 字节 Ed25519 公钥）。一般不用填，见下文。 |

`name`、`author`、`version`、`description`、`sha256`、`size`、`created`、`updated`、`layout`、`accent`、`page`、`hasPreview`、`hidden` 等字段由 CI 根据主题包填写，PR 里填了也会被改正。

`official`（移植自哔哩哔哩官方装扮，作者统一显示为「哔哩哔哩官方」）和 `vipOnly`（App 里仅大会员账号可以下载）只由维护者设置，PR 里请不要填。

## 主题归属

- **App 上传的主题**：第一次上传时，App 的发布密钥被记录为 `ownerKey`。之后只有同一把密钥能在 App 里更新或删除它。请不要通过 PR 修改别人从 App 发布的主题；这类 PR 会被标记出来，需要发布者本人确认。
- **PR 提交的主题**（没有 `ownerKey`）：只能继续通过 PR 更新，App 里无法上传同 ID 的主题。之后的 PR 由维护者确认是原作者提交的。
- 想把 PR 主题改为在 App 里管理：在 PR 里填入你 App 的发布密钥作为 `ownerKey`（维护者会核实），之后就能在 App 里更新。
- 主题 ID 先到先得。ID 争议、发布者设备丢失等情况请开 Issue，由维护者处理。

## 更新与删除

- 更新：替换 `pack.lilitetheme`，并修改 `theme.json` 里的 `version`。
- 删除：提交删除整个 `themes/<id>/` 目录的 PR。
