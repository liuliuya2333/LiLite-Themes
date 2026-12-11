---
name: lilite-theme
description: 为轻哩（LiLite，iOS 上的哔哩哔哩客户端）制作主题包：按一个概念配出浅色和深色两套颜色，画原创 SVG 底栏图标、首页头图、我的页头图和插图，写出 theme.json，再用脚本渲染、打包成 .lilitetheme 并校验。用户说“做一个轻哩主题 / 主题包 / 皮肤”时使用。
---

# 轻哩主题制作

你要交付一个**工作目录的全部文件**：`theme.json` 和 `art/` 下的 SVG。脚本会把 SVG 渲染成 PNG、改写路径、打包成 `.lilitetheme` 并校验。你只写文本文件，不需要也不能输出 PNG。

## 0. 输出格式（必须照做）

每个文件先写一行 `文件: 路径`，下一行起是一个代码块，里面是文件的**完整**内容。先写 theme.json，再按下面清单的顺序写 SVG。不要写“其余同上”“省略”，不要把两个文件放进一个代码块，也不要把整个回答再包进一个大代码块（下面外层的四个反引号只是为了展示）。最后可用 2–3 句话介绍设计。

思考阶段只做规划（概念、两套颜色、每张图的构图和坐标），**不要在思考里把文件完整写一遍**，完整内容只在回答里写一次，否则容易写到一半被截断。

````
文件: theme.json
```json
{ …完整 JSON… }
```

文件: art/tab-home.svg
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 90">…</svg>
```
````

固定文件清单（文件名照抄，theme.json 里的引用和它一一对应）：

| 文件 | 用途 | viewBox | 必需 |
|---|---|---|---|
| art/tab-home.svg / art/tab-home-on.svg | 首页 普通 / 选中 | 0 0 90 90 | 是 |
| art/tab-search.svg / art/tab-search-on.svg | 搜索 | 0 0 90 90 | 是 |
| art/tab-dynamics.svg / art/tab-dynamics-on.svg | 动态 | 0 0 90 90 | 是 |
| art/tab-mine.svg / art/tab-mine-on.svg | 我的 | 0 0 90 90 | 是 |
| art/tab-messages.svg / art/tab-messages-on.svg | 消息 | 0 0 90 90 | 是 |
| art/header.svg / art/header-dark.svg | 首页头图 浅色 / 深色 | 0 0 1200 465 | 是 |
| art/mine.svg / art/mine-dark.svg | 我的页头图 浅色 / 深色 | 0 0 1200 1000 | 是 |
| art/empty.svg | 空列表插图 | 0 0 360 264 | 推荐 |
| art/loading.svg | 加载动画（帧模板） | 0 0 96 96 | 推荐 |
| art/page.svg / art/page-dark.svg | 列表页壁纸（见 3.6） | 0 0 1290 2796 | 否，概念需要时才加 |

## 1. 定概念（先想清楚，再动笔）

用一句话写下：**主色**（一个色相）、**辅色**（点缀用，和主色对比明显）、**一个原创小图案**（例如：气泡、竹叶、星星、波浪、小灯笼、像素方块）和**一个远景**（例如：海面、山丘、城市天际线、花枝、云带）。之后所有图都围绕它们，不要再加第三种主色。

颜色要有这个主题的个性：浅色 page 带明显的主色倾向（暖橙 `#FFF4E8`、嫩绿 `#F0F7EC`、樱粉 `#FFF3F5`、米黄 `#FAF6EC`），而不是谁都用的灰白蓝。不要照抄第 4 节示例的蓝色，除非主题本来就是蓝色。

## 2. 配色

### 2.1 浅色、深色各一套，都要写全下面 24 个键

键名区分大小写，只能用这些：`accent page card separator text secondaryText commentPage tabBackground tabIcon tabSelectedIcon tabText tabSelectedText navigationBackground navigationText homeForeground homeSearchText homeSearchBackground homeChannelText homeChannelSelectedText homeChannelIndicator playerPlayed playerPlayedEnd playerBuffered playerThumb`（共 24 个；`homeChannelBackground` 可省略，省略最好看）。

值只能是 `#RRGGBB` 或 `#RRGGBBAA`（6 位或 8 位十六进制，最后两位是透明度）。

### 2.2 键之间的关系（按这个公式取色）

| 键 | 浅色模式 | 深色模式 |
|---|---|---|
| page | 主色极浅的底，以 `#F` 开头，如 `#F3F8FB`，但要比白色暗几档（至少一个通道 ≤ `F3`），不要 `#FAFAFA` 这种近白 | 主色极深的底，以 `#0` 或 `#1` 开头，如 `#0E141B`，不要纯黑 |
| card | `#FFFFFF`，或比 page 亮几档 | 比 page 亮几档（各通道 +10 到 +18，至少一个通道 +12 以上），如 page `#0E141B` → card `#18212B` |
| commentPage | 介于 page 和 card 之间 | 介于 page 和 card 之间 |
| text | 主色极深，以 `#1` 或 `#2` 开头 | 主色极浅，以 `#E` 或 `#F` 开头 |
| secondaryText | 主色中深，如 `#4A5A6A` | 主色中浅，如 `#9AAABB` |
| separator | text 加透明度 `1F`，如 `#1B2A3A1F` | text 加透明度 `1F` |
| accent | 下表“浅色”列（够深，能在浅底上当文字用） | 下表“深色”列（提亮、柔和） |
| tabBackground | card 加透明度 `E6` | card 加透明度 `E6` |
| tabIcon / tabText | 同 secondaryText | 同 secondaryText |
| tabSelectedIcon / tabSelectedText | 同 accent | 同 accent |
| navigationBackground / navigationText | 同 page / 同 text | 同 page / 同 text |
| homeForeground | 同 text（头图上的头像、铃铛） | 同 text |
| homeSearchBackground | `#FFFFFFB3`（半透明白） | `#FFFFFF1F` |
| homeSearchText | 同 secondaryText | 同 secondaryText |
| homeChannelText | 同 secondaryText 或 text | 同 secondaryText |
| homeChannelSelectedText | 同 accent 或 text | 同 accent 或 text |
| homeChannelIndicator | 辅色（频道下划线） | 辅色提亮 |
| playerPlayed / playerPlayedEnd | accent / 辅色（进度条渐变） | 两者提亮 |
| playerBuffered | `#FFFFFF66` | `#FFFFFF55` |
| playerThumb | `#FFFFFF` | `#FFFFFF` |

accent 参考（左列放浅色模式，右列放深色模式；这些都已验证对比度够）：

| 色相 | 浅色 accent | 深色 accent | | 色相 | 浅色 accent | 深色 accent |
|---|---|---|---|---|---|---|
| 红 | #C62828 | #FF8A80 | | 青 | #00796B | #5EEAD4 |
| 粉 | #C2185B | #F48FB1 | | 蓝 | #1565C0 | #90CAF9 |
| 橙 | #B45309 | #FDBA74 | | 靛 | #3949AB | #A5B4FC |
| 金 | #8A6A00 | #FFD54F | | 紫 | #7B1FA2 | #D8B4FE |
| 绿 | #2E7D32 | #81C784 | | 黑白 | #374151 | #E5E7EB |

### 2.3 硬规则

- 浅色：深字浅底。text 对 page 的对比度至少 4.5:1；accent 不能是浅粉、浅黄这种亮色（亮色只能做 playerPlayedEnd、homeChannelIndicator 或插图里的点缀）。
- 深色：浅字深底，**重新取色**，不是把浅色反过来。page/card 带一点主色的暗色，accent 用提亮版。
- tabIcon 和 tabSelectedIcon 必须不同色，选中要一眼看出来。
- 浅色和深色的 page、card、text 必须不同。
- **card 必须从 page 上跳出来**：我的、设置这些分组列表靠 card 和 page 的色差显出卡片边缘。两者几乎同色（每个通道相差不到 12）时卡片会没有边，轻哩会自动换一张调亮的卡片，校验也会提醒。浅色用白卡片配略暗的 page，深色让 card 比 page 亮几档；不要让 card 和 page 取同一个值。

## 3. 画图（SVG 通用规则）

- 根元素写 `<svg xmlns="http://www.w3.org/2000/svg" viewBox="…">`，viewBox 用上表的尺寸。不写 width/height。
- 只用 `path circle ellipse rect polygon polyline line g defs linearGradient radialGradient mask clipPath`，可用 `opacity`、`fill-opacity`、`stroke-*`、`transform`。
- **禁止**：`<text>` 和任何文字、字母、数字、emoji；`<image>`、外部链接、`<style>`、`<script>`、`<animate>`、CSS 动画、`filter`。
- 每个 `id` 在同一个文件里唯一（如 `sky`、`cut`）。
- 形状简洁：图标每个 ≤ 12 行，头图 ≤ 50 行。用大块形状和渐变，不要几百个小点。
- **只画原创图案**。不画任何现成的动漫/游戏/影视角色、吉祥物（包括 B 站的小电视、22 娘 33 娘）、品牌 logo、商标。用户点名某个角色时，改成同一气质的原创图案（例如“猫咪剑客”画一只原创小猫和小剑），并在最后说明。

### 3.1 底栏图标（10 个，viewBox 0 0 90 90）

- 只用纯黑 `#000`，背景透明（不要铺满画布的底色矩形）。App 会按 tabIcon / tabSelectedIcon 给它染色，所以颜色写什么都只取形状。
- 图形画在 10–80 之间，左右居中，视觉大小一致。
- **普通态 = 描边**：根上写 `fill="none" stroke="#000" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"`。
- **选中态 = 同一个形状的实心版**：`fill="#000"`。实心里要露出的细节（播放三角、眼睛等）用 `<mask>` 挖空：mask 里先放白色全画布矩形，再用黑色画要挖掉的部分。**不能用白色画细节**（白色也会被染成同一颜色，变成实心块）。
- 一眼能认出栏目：首页 = 屏幕/电视加播放三角；搜索 = 放大镜；动态 = 两个人像或星星气泡；我的 = 圆框里的人像；消息 = 铃铛或信封。主题味道只加一个小点缀（屋顶一片叶子、角上一颗星），不改变轮廓。

```svg
<!-- 普通态：art/tab-home.svg -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 90" fill="none" stroke="#000" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
  <rect x="12" y="24" width="66" height="48" rx="13"/>
  <path d="M39 38 L54 48 L39 58 Z"/>
  <path d="M34 13 L45 24 L56 13"/>
</svg>
```

```svg
<!-- 选中态：art/tab-home-on.svg（实心 + mask 挖出播放三角） -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 90">
  <defs>
    <mask id="cut">
      <rect width="90" height="90" fill="#fff"/>
      <path d="M39 37 L56 48 L39 59 Z" fill="#000"/>
    </mask>
  </defs>
  <rect x="9" y="21" width="72" height="54" rx="15" fill="#000" mask="url(#cut)"/>
  <path d="M34 11 L45 21 L56 11" fill="none" stroke="#000" stroke-width="6" stroke-linecap="round"/>
</svg>
```

### 3.2 首页头图（header.svg 浅色 + header-dark.svg 深色，viewBox 0 0 1200 465）

头图铺在首页最上面，状态栏、搜索行、频道栏都压在它上面。界面元素的位置：

```
y   0–170  状态栏：时间 x 120–300，黑色灵动岛 x 400–800（y 30–150），信号和电池 x 880–1110。
           空隙：x 0–120、x 300–400、x 800–880、x 1110–1200。
y 175–330  头像 x 40–150，搜索框 x 170–1030，铃铛 x 1050–1160。
y 330–465  频道文字“推荐 热门 番剧…”从 x 90 往右排。
```

按三层画，头图才不空、也不乱：

1. **底色**：第一个元素铺满画布 `<rect width="1200" height="465" fill="url(#sky)"/>`，主色的竖向渐变，越往下越接近 page，最底下 y 440–465 基本等于 page。
2. **远景**：一条横贯全宽的大剪影（波浪、山丘、云带、天际线、花枝），放在 y 220–465，颜色只比底色深或浅一点点（像水印），浅色版不要比底色暗太多。
3. **点缀**：3–6 个主题小图案，清楚但不大（直径 40–110），只放在状态栏的空隙 x 300–400、x 800–880 和最左最右边 x 0–110、x 1120–1200；时间、灵动岛、电池、搜索框背后不放点缀。

- header.svg 整体要**浅**：浅色模式状态栏文字是黑色、频道文字是 text 色。header-dark.svg 整体要**深**：状态栏文字是白色。深色版是同一构图的夜景，不是把颜色反过来。
- 不要高对比的细线和密集花纹；搜索框和频道文字背后只能是渐变和淡淡的远景。

### 3.3 我的页头图（mine.svg 浅色 + mine-dark.svg 深色，viewBox 0 0 1200 1000）

默认是卡片式：图片缩放到卡片宽度、底边对齐，上部约 30% 会被裁掉并渐隐，左右边缘渐隐。头像在 (600, 500) 附近、半径约 130，昵称和等级在 x 380–820、y 640–900。

- 中间竖带 x 380–820 留空（只允许很淡的底色）。
- 左边 x 40–340、右边 x 860–1160 各放一组**完整、看得清**的主题图案（每组 2–4 个，最大的直径 160–260），y 在 400–1000；底部 y 900–1000 可以加一条横贯的远景（草地、波浪、花枝）。
- 背景透明（下面是 card 色），或只铺一层淡淡的径向渐变。
- **要看得见**：图案用 accent、辅色和主色，`opacity` 0.7–1，不要用浅灰、不要整体 0.2–0.4 的透明度。mine.svg 用浅色模式的颜色；mine-dark.svg 同一构图，换成深色模式的提亮颜色（在深色 card 上要亮）。

想要更有冲击力的大图时，改用铺满式：在 theme.json 加 `"layout": {"mineHeader": "fullBleed"}`，两张图的 viewBox 都改成 `0 0 1290 1200`，并铺满底色。这时图从屏幕最顶端铺满：y 0–180 是状态栏（浅色版上浅、深色版上深），头像在 x 645、y 225–510，昵称和数字在 x 380–910、y 540–760（这一竖带只放平滑底色），装饰放左右两侧 x 0–360 和 x 930–1290；下面 40% 会自动渐隐进 page 色，所以底部颜色接近 page。

### 3.4 空列表插图（empty.svg，viewBox 0 0 360 264，推荐）

一个居中的小场景或原创小生物，占画布 60% 左右，背景透明。浅色和深色模式共用这一张，所以主体要用**中等亮度**的颜色（如 `#E07B39`、`#3BA4A0`、`#8B7FD6`，黑白主题用 `#8A8F98`），再加粗描边（stroke-width 5–8）。白底和黑底上都要看得清：不要用接近黑或接近白的颜色做主体，也不要只用浅灰。

### 3.5 加载动画（loading.svg，viewBox 0 0 96 96，推荐）

这是**一帧的模板**：脚本把 `{{表达式}}` 按帧算出来，渲染 8 帧并拼成帧条。可用变量：`t`（0 到 1，不含 1，循环动画用）、`i`（帧号 0–7）、`n`（帧数）、`pi`，函数 `sin cos abs min max sqrt`，运算 `+ - * / %`。根上可写 `data-frames="8"`（至少 2 帧，受横条 4096 px 和整包帧条 8 MiB 预算限制）。

- 动作要能无缝循环：用 `sin(t*2*pi)`、`rotate({{t*360}} 48 48)` 或 `(t + 0.5) % 1`。
- 背景透明，主体居中，每帧大小一致。
- 和插图一样两种模式共用：用中等亮度的主色、辅色，不要用接近黑、接近白或浅灰的颜色。

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" data-frames="8">
  <circle cx="48" cy="48" r="30" fill="none" stroke="#1565C0" stroke-opacity="0.25" stroke-width="8"/>
  <g transform="rotate({{t*360}} 48 48)">
    <circle cx="48" cy="18" r="9" fill="#1565C0"/>
  </g>
  <circle cx="48" cy="48" r="{{8 + 3*sin(t*2*pi)}}" fill="#FFB74D"/>
</svg>
```

### 3.6 可选工具：壁纸、磨砂卡片、字体（不是默认，概念真的需要时才用）

不加这些也是完整好看的主题。下面三个都要轻哩 1.0.70 及以上。

- **列表页壁纸** `images."page.background"`：铺在我的、设置、消息、动态等列表页背后，固定不滚动，按比例铺满。画 `art/page.svg`（深色另画 `art/page-dark.svg`），viewBox `0 0 1290 2796`。上面压着文字和卡片，所以要**低对比、柔和**：大块渐变、几团很淡的大色块或远景轮廓，不要细碎图案、不要高饱和、不要人物。轻哩会把 page 色盖在图上，所以 page 必须带透明度，如浅色 `#F3F8FBCC`、深色 `#0E141BCC`（`CC` 约 80%，图透出 20%；想让图更明显用 `B3`）。page 不透明时图会被完全盖住。navigationBackground 仍用不透明的颜色。
- **磨砂卡片** `layout.cards`：`"solid"`（默认）或 `"glass"`。glass 让分组卡片和面板变成按 card 色着色的毛玻璃，适合配壁纸或 fullBleed 我的页头图。用 glass 时 card 要带透明度 `66` 到 `AA`，如浅色 `#FFFFFF99`、深色 `#18212B99`。没有壁纸、没有通顶头图时用 solid。
- **字体** `layout.font`：`"default"`（默认）、`"rounded"`（圆体，适合可爱、糖果、萌宠类）、`"serif"`（衬线，适合书卷、水墨、复古文艺类）。只在和概念很贴时才改。

写法示例（三个都用时）：

```json
"images": { "page.background": { "light": "art/page.svg", "dark": "art/page-dark.svg" } },
"layout": { "cards": "glass", "font": "serif" }
```

### 3.7 适配 iPad 和 iPhone Duo（用户提到 iPad、Duo、平板、折叠屏时才做）

首页头图和我的页头图默认**只在 iPhone 上显示**，iPad 和 iPhone Duo 用轻哩原来的顶栏（颜色、图标、底栏、壁纸照常生效）。用户要求适配大屏时，另画宽屏版：

- `art/header-large.svg`（深色 `art/header-large-dark.svg`），viewBox `0 0 2752 400`，键 `home.header.large`。iPad 和 Duo 上首页顶区只有一行、很扁，按高度铺满后左右可能各裁掉约 20%：主体放在中间 60% 宽、垂直居中；最左 10%（头像、搜索框）和下方三分之一（频道胶囊）只放平滑底色。
- 我的页：用卡片式（不写 mineHeader）时宽屏版和手机一样画 `0 0 1200 1000`，键 `mine.header.large`；用 `fullBleed` 时宽屏版 viewBox `0 0 2460 1200`，头像在正中（x 1230、y 225–510），两侧放装饰，下面 40% 会渐隐进 page 色。
- 写法：`"images": { "home.header.large": { "light": "art/header-large.svg", "dark": "art/header-large-dark.svg" }, "mine.header.large": ... }`。给了 `.large` 就等于声明适配，不用写别的。
- 手机图主体在正中、四周是能随便裁的纯色或纹理时，也可以不画宽屏版，只写 `"layout": { "largeScreens": "adapted" }`，大屏直接用手机那张。拿不准就画宽屏版。
- 这些键需要轻哩 1.0.72 及以上，旧版会拒绝导入。用户没提大屏时不要加。

## 4. theme.json（完整示例，颜色要按你的概念重新取，不要照抄）

```json
{
  "formatVersion": 1,
  "id": "com.example.sea-salt",
  "name": "海盐",
  "author": "你的名字",
  "version": "1.0",
  "description": "海盐蓝配沙滩金，一句话介绍主题",
  "colors": {
    "light": {
      "accent": "#1565C0", "page": "#F3F8FB", "card": "#FFFFFF", "commentPage": "#F8FBFD",
      "separator": "#1B2A3A1F", "text": "#1B2A3A", "secondaryText": "#4F6273",
      "tabBackground": "#FFFFFFE6", "tabIcon": "#5A6B7B", "tabSelectedIcon": "#1565C0",
      "tabText": "#5A6B7B", "tabSelectedText": "#1565C0",
      "navigationBackground": "#F3F8FB", "navigationText": "#1B2A3A",
      "homeForeground": "#1B2A3A", "homeSearchText": "#4F6273", "homeSearchBackground": "#FFFFFFB3",
      "homeChannelText": "#4F6273", "homeChannelSelectedText": "#1565C0", "homeChannelIndicator": "#E0A100",
      "playerPlayed": "#1565C0", "playerPlayedEnd": "#FFC94D", "playerBuffered": "#FFFFFF66", "playerThumb": "#FFFFFF"
    },
    "dark": {
      "accent": "#90CAF9", "page": "#0E141B", "card": "#18212B", "commentPage": "#131B24",
      "separator": "#E3EDF51F", "text": "#E3EDF5", "secondaryText": "#9DB0C1",
      "tabBackground": "#18212BE6", "tabIcon": "#93A6B8", "tabSelectedIcon": "#90CAF9",
      "tabText": "#93A6B8", "tabSelectedText": "#90CAF9",
      "navigationBackground": "#0E141B", "navigationText": "#E3EDF5",
      "homeForeground": "#E3EDF5", "homeSearchText": "#9DB0C1", "homeSearchBackground": "#FFFFFF1F",
      "homeChannelText": "#9DB0C1", "homeChannelSelectedText": "#90CAF9", "homeChannelIndicator": "#FFD54F",
      "playerPlayed": "#90CAF9", "playerPlayedEnd": "#FFD54F", "playerBuffered": "#FFFFFF55", "playerThumb": "#FFFFFF"
    }
  },
  "icons": {
    "tab.home.normal": {"file": "art/tab-home.svg"},
    "tab.home.selected": {"file": "art/tab-home-on.svg"},
    "tab.search.normal": {"file": "art/tab-search.svg"},
    "tab.search.selected": {"file": "art/tab-search-on.svg"},
    "tab.dynamics.normal": {"file": "art/tab-dynamics.svg"},
    "tab.dynamics.selected": {"file": "art/tab-dynamics-on.svg"},
    "tab.mine.normal": {"file": "art/tab-mine.svg"},
    "tab.mine.selected": {"file": "art/tab-mine-on.svg"},
    "tab.messages.normal": {"file": "art/tab-messages.svg"},
    "tab.messages.selected": {"file": "art/tab-messages-on.svg"}
  },
  "images": {
    "home.header": {"light": "art/header.svg", "dark": "art/header-dark.svg"},
    "mine.header": {"light": "art/mine.svg", "dark": "art/mine-dark.svg"},
    "state.empty": "art/empty.svg",
    "state.loadingStrip": "art/loading.svg"
  }
}
```

字段规则：
- `id`：全小写，像 `com.你的拼音.主题英文名`，至少两段，每段以字母开头，只用 `a-z 0-9 -`。
- `name`、`author`、`version` 必填，是非空字符串；`version` 写成 `"1.0"`（带引号）。
- `images` 的插图及播放器键包括：`home.header mine.header page.background tab.background state.empty state.empty.search state.empty.comments state.failure state.loading player.thumb state.loadingStrip state.refreshStrip player.loadingStrip player.thumbStrip`；下拉刷新还可以分阶段给 `state.refreshPullStrip state.refreshReadyStrip state.refreshFinishStrip`（见 docs/theme-pack.md「动画帧条」，需要 1.0.70），不做就不写。
- 做单动画刷新头时，只给 `"state.refreshStrip": {"loop":"art/roll.png","fps":20}` 即可。原始 PNG 直接复制；也可用 SVG 帧模板。默认 60 pt 居中，阈值前静止、越过即循环、松手续播、结束停住收起。可在同一对象中设置 `height`、`size`、`pull`，范围见格式文档。
- 所有定时帧条可写 `fps`（整数 1–60）或 `frameMs`（每帧 16–2000 ms，项数与各外观的帧数一致），省略均为 8 fps。普通帧条对象用 `light` / `dark` 指定路径；单动画头的路径或浅深色对象写在 `loop` 中。按距离选帧的 `state.refreshPullStrip` 不填节奏。新选项需要支持新版帧条的客户端。
- 我的页头图可以加循环视频：`"videos": {"mine.header": "assets/mine.mp4"}`，同时必须有 `images.mine.header` 静态图（取视频的一帧，宽高比一致）。H.264/HEVC、无音轨、0.5–30 秒、每边 ≤2048、≤8 MiB；只给 light 时深色模式不播。需要轻哩 1.0.71 及以上，见 docs/theme-pack.md「视频背景」。
- 点赞特效放在 `images`，按需给 `video.like.selectedStrip`、`player.doubleTapLikeStrip`、`video.triple.burstStrip`、`dynamic.like.selectedStrip`、`comment.like.selectedStrip`，建议分别画 6、10、8、6、4 帧。视频加赞条要画完整拇指，中心在 (50%, 66⅔%)；双击条画在手指上方，三连、动态和评论只画透明粒子。默认 8 fps，可用图片对象中的 `fps` 或 `frameMs` 调整，具体留白和锚点见 docs/theme-pack.md「动画帧条」。含这些帧条的包需要轻哩 1.0.70 及以上，旧版拒绝导入。
- 已赞收尾可在 `icons` 中单独给 `video.like.selected`，建议 72 × 72 px。原色图设 `template: false`，单色图可继承按钮颜色。只给此图标的旧版兼容包可以导入，旧版忽略这个键。
- 不写 `preview`（会自动用首页头图）。没有某个文件就删掉对应的键，不要留空字符串或 null。
- `layout` 可选，只能有这五个键：`"tabLabels": "hidden"` 只显示图标不显示文字（图标必须非常好认）；`"mineHeader": "fullBleed"` 见 3.3；`"cards": "glass"` 和 `"font": "rounded"`/`"serif"` 见 3.6；`"largeScreens": "adapted"` 见 3.7。值只能取文中列出的字符串，用不到就整个不写。

## 5. 构建和校验（有终端时执行；只在对话里回答时跳过，交给用户）

```sh
# 一次性准备：Python 3.9+。Python 3.9 请加 --only-binary :all:，避免从源码编译
python3 -m venv ~/.lilite-theme-venv
~/.lilite-theme-venv/bin/pip install --only-binary :all: resvg-py pillow

# 把回答拆成工作目录（theme.json + art/）
python3 scripts/extract_answer.py answer.md my-theme
# 渲染 SVG、打包、校验，生成 my-theme.lilitetheme
~/.lilite-theme-venv/bin/python scripts/build_pack.py my-theme -o my-theme.lilitetheme
# 只校验（标准库，可用于任何 .lilitetheme 或单独的 theme.json）
python3 -I scripts/validate_pack.py my-theme.lilitetheme
# 浅色、深色模拟截图，检查好不好看
~/.lilite-theme-venv/bin/python scripts/preview.py my-theme.lilitetheme -o previews
```

`build_pack.py` 退出码 0 表示 App 能导入。“错误”必须修；“提醒”是对比度、尺寸等观感问题，尽量修。改的时候只改出问题的文件，再构建一次。能看图时打开 previews 里的两张图检查：头图点缀没压住时间和电池，我的页两侧图案看得清，深色模式整体是深的，加载动画在两种底色上都看得见。

## 6. 交付前自检（逐条核对后再输出）

1. 每个文件都是 `文件: 路径` + 一个完整代码块；清单里的必需文件都在，文件名和 theme.json 里的引用一字不差。
2. theme.json 是严格 JSON：没有注释，没有尾随逗号，没有重复的键，`true/false` 和数字不加引号，字符串用英文双引号。
3. `formatVersion` 是数字 `1`；`id` 全小写、两段以上、每段字母开头。
4. `colors.light` 和 `colors.dark` 都有，键名都在 2.1 的列表里，每个值是 6 位或 8 位十六进制颜色。
5. 浅色：page 以 `#F` 开头、text 以 `#1/#2` 开头；深色：page 以 `#0/#1` 开头、text 以 `#E/#F` 开头；accent 取自 2.2 的表或同等深浅。
6. 每个 SVG 有 `xmlns` 和正确的 viewBox；没有 `<text>`、`<image>`、`<style>`、`filter`、动画、外部链接。
7. 10 个图标只用 `#000`、背景透明；普通态是描边，选中态是实心（细节用 mask 挖空，不用白色画）。
8. header.svg 浅、header-dark.svg 深；点缀只在状态栏空隙和左右边缘，时间、灵动岛、电池、搜索框背后是空的；头图底边接近 page 色。
9. mine.svg 和 mine-dark.svg 中间竖带 x 380–820 是空的，两侧的图案颜色饱满、看得清（不是浅灰、不是很低的透明度）。
10. empty.svg 和 loading.svg 的主体是中等亮度的颜色，在白底和黑底上都看得见。
11. loading.svg 是正方形一帧模板，至少一个 `{{…}}` 表达式，动作循环。
12. 全部图案原创，没有现成角色、logo、文字。
13. 两种模式下 card 和 page 都明显不同（浅色白卡配略暗的 page，深色 card 比 page 亮几档）。
14. 用了 page.background 时 page 带透明度；用了 `"cards": "glass"` 时 card 带透明度 `66`–`AA`；没用就不写这些。
