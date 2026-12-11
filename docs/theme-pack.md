# 轻哩主题包格式

轻哩不内置任何主题包。主题包由作者按本文格式制作，用户自己导入。

主题包是扩展名为 `.lilitetheme` 的 ZIP。在「设置 → 外观与布局 → 主题」中选择「导入主题包」，或在文件管理器中用轻哩打开。预览中可选「仅导入」或「导入并应用」。相同 ID 会替换原版本。覆盖正在使用的主题会立即刷新。删除正在使用的主题会恢复默认外观。设置备份和主题文件独立，换设备时请在主题菜单中分享原包。

请只使用你有权使用的图片。

## 能改什么

| 区域 | 可自定义 |
|---|---|
| 全局配色 | 强调色、页面和卡片底色、主次文字、分隔线、导航栏，浅色深色各一套 |
| 底栏 | 背景图、四个栏目的普通和选中图标、图标和文字两态颜色、切入栏目时播一次的选中动画 |
| 首页顶区 | 头图、搜索和消息图标、前景色、搜索框底色和提示文字、频道栏底色、频道两态文字和下划线 |
| 首页卡片 | 播放数、观看人数、弹幕数、已关注、更多的小图标 |
| 我的 | 账号头部背景图，可以做成卡片里的背景，或从屏幕顶端铺满的大图 |
| 底栏排布 | 只显示图标、不显示栏目文字 |
| 视频详情和评论 | 简介、评论、楼中楼面板的底色 |
| 播放器 | 进度条已播（可两色渐变）、缓冲和滑块颜色，滑块图片和拖动动画，16 个按钮图标 |
| 加载和空状态 | 整页加载、下拉刷新、播放器缓冲的插图或帧动画；空列表、搜索无结果、评论为空、加载失败的插图 |
| 其他图标 | 搜索页、动态、消息中心、我的、设置里的图标 |

每张图片都可以分浅色、深色各给一张。

不能改：字号、卡片圆角、边距等尺寸，状态栏文字颜色，点赞、投币、三连的动画。字号和布局跟随用户设置，`layout` 里的排布选项除外。

## 从一个最小的包开始

```text
my-theme/
  theme.json
  assets/
    home@3x.png
    home-selected.pdf
    header.png
```

```json
{
  "formatVersion": 1,
  "id": "org.example.sea",
  "name": "海风",
  "author": "小海",
  "version": "1.0",
  "description": "海面与礁石的颜色",
  "preview": "assets/header.png",
  "colors": {
    "light": {"accent": "#176D78", "page": "#F2FAF8"},
    "dark": {"accent": "#79DFD1", "page": "#102126"}
  },
  "icons": {
    "tab.home.normal": {"file": "assets/home@3x.png", "template": true},
    "tab.home.selected": {"file": "assets/home-selected.pdf", "template": false}
  },
  "images": {"home.header": "assets/header.png"}
}
```

在包含清单的目录中打包。选用新的输出文件名，避免旧 ZIP 的条目残留。仅提供配色的包可以省略资源目录和命令中的 `assets`。

只有配色、没有任何图片的主题也可以不打包：直接导入 `theme.json` 这一个文件（扩展名 `.json`），或在主题页「从剪贴板导入」粘贴它的全文。这样的清单不能引用任何资源（`preview`、`icons`、`images` 都要省略）。

```sh
cd my-theme
COPYFILE_DISABLE=1 zip -X -r ../sea.lilitetheme theme.json assets -x '*/.*'
```

## 一个用到更多能力的例子

```json
{
  "formatVersion": 1,
  "id": "org.example.forest",
  "name": "竹林",
  "author": "小林",
  "version": "1.0",
  "description": "竹青配墨绿，底栏和加载有小动画",
  "preview": "assets/preview.png",
  "colors": {
    "light": {
      "accent": "#2F9B63", "page": "#F3F7F1", "text": "#17201B",
      "homeChannelSelectedText": "#2F9B63", "homeChannelIndicator": "#2F9B63",
      "playerPlayed": "#3FB97A", "playerPlayedEnd": "#B5E36A"
    },
    "dark": {
      "accent": "#6BD69A", "page": "#0D1310", "text": "#E6F0E9",
      "playerPlayed": "#6BD69A", "playerPlayedEnd": "#E6F59A"
    }
  },
  "icons": {
    "tab.home.normal": {"file": "assets/tab-home.png"},
    "tab.home.selected": {"file": "assets/tab-home-selected.png"},
    "home.search": {"file": "assets/search.png"},
    "player.pause": {"file": "assets/pause.png", "template": false}
  },
  "images": {
    "home.header": {"light": "assets/header.png", "dark": "assets/header-night.png"},
    "tab.background": "assets/tab-bg.png",
    "state.empty": "assets/empty.png",
    "state.loadingStrip": "assets/loading-strip.png",
    "player.thumb": "assets/thumb.png",
    "player.thumbStrip": "assets/thumb-strip.png",
    "tab.home.selectedStrip": "assets/tab-home-strip.png"
  }
}
```

`assets/` 里放且只放清单引用到的文件。

## 清单字段

| 键 | 类型 | 缺省或约束 | 示例 |
|---|---|---|---|
| formatVersion | 数字 | 必填，目前只能是 1 | 1 |
| id | 字符串 | 必填，小写反向域名或标准 UUID，最长 128 字节。UUID 统一小写 | org.example.sea |
| name | 字符串 | 必填，显示名称，最多 128 字 | 海风 |
| author | 字符串 | 必填，作者署名，最多 128 字 | 小海 |
| version | 字符串 | 必填，展示给用户，不作大小比较，最多 128 字 | "1.0" |
| description | 字符串 | 可省略，最多 1024 字 | 海面与礁石的颜色 |
| preview | 路径字符串 | 可省略，预览回落到首页头图，再回落到色块 | assets/header.png |
| colors | 对象 | 默认空对象 | 见上例 |
| colors.light / colors.dark | 对象 | 浅色 / 深色方案 | {"accent":"#176D78"} |
| icons | 对象 | 默认空对象，以图标键索引对象 | 见下表 |
| icons.*.file | 路径字符串 | 每个图标必填 | assets/home@3x.png |
| icons.*.template | 布尔 | 默认 true。false 保留原色 | false |
| images | 对象 | 默认空对象，以图片键索引路径，或配置浅深色路径及帧条选项 | {"home.header":"assets/header.png"} |
| videos | 对象 | 可省略，循环播放的视频背景，见下文「视频背景」 | {"mine.header":"assets/mine.mp4"} |
| layout | 对象 | 可省略，界面排布选项，见下文「排布选项」 | {"tabLabels":"hidden"} |

只给一套配色时，浅色和深色都用这一套。同时给出两套时，每一套独立，缺键使用该模式下轻哩在该位置的默认值。空对象也算一套。图标两种模式共用；图片给路径字符串时也共用。模板图标从所在按钮或文字继承颜色。主题中的 accent 优先于「主题颜色」设置。手动选择的颜色会保留，切回默认主题或当前模式没有 accent 时生效。

### 配色键

每个值都是 sRGB 字符串，支持 `#RRGGBB` 和 `#RRGGBBAA`，最后两位是透明度。

| 键 | 用途及省略时的表现 | 示例 |
|---|---|---|
| accent | 强调色，默认使用已有主题色设置 | #176D78 |
| page | 页面底色（首页、动态、消息、我的、设置等列表页），默认所在页面的系统背景 | #F2FAF8 |
| card | 分组行、面板卡片，默认原卡片底色。要和 page 拉开：浅色比 page 亮几档或直接白色，深色比 page 亮几档。和 page 几乎同色时（每个通道相差不到 12，或亮度几乎一样且相差不到 28），轻哩会自动把卡片调亮一档，免得分组没有边缘 | #FFFFFF |
| separator | 分组分隔线，默认系统分隔线 | #59737455 |
| text | 主文字，默认系统主文字 | #152B30 |
| secondaryText | 说明文字，默认次要文字 | #53656A |
| tabBackground | 底栏材质底色，默认系统或玻璃材质 | #D6EEEBDD |
| tabIcon / tabSelectedIcon | 未选中 / 选中图标，默认原底栏图标色 / 强调色 | #53656A / #005C69 |
| tabText / tabSelectedText | 未选中 / 选中文字，默认原底栏文字色 / 强调色 | #53656A / #005C69 |
| navigationBackground / navigationText | 导航栏底色 / 标题与按钮文字，默认系统导航栏样式。iOS 26 起二级页的导航栏用系统的玻璃样式，滚动时顶边渐变模糊，不画这个底色（「我的」页顶上照旧用它） | #D6EEEB / #123E42 |
| homeForeground | 首页消息铃铛和头像占位图的前景，默认分别为主色文字和次色文字，原色图标保留原色 | #163C43 |
| homeSearchText | 首页搜索入口的放大镜与提示词，默认次色文字 | #184448 |
| homeSearchBackground | 搜索胶囊内的底色，默认透明，沿用材质 | #EDF8F1CC |
| homeChannelBackground | 首页频道栏底色，默认透明；浮动栏裁成胶囊 | #D9F1E9BB |
| homeChannelText | 推荐、热门等未选中频道，默认主色文字 | #335456 |
| homeChannelSelectedText | 当前频道文字，默认强调色 | #004E50 |
| homeChannelIndicator | 滑动跟随的频道短下划线，默认强调色 | #B4531E |
| playerPlayed / playerBuffered / playerThumb | 播放进度条的已播 / 缓冲 / 滑块（详情页、全屏和竖屏视频），省略时使用现有控件颜色 | #17968B / #77AAA766 / #FFFFFF |
| playerPlayedEnd | 已播段右端的颜色，和 playerPlayed 组成从左到右的渐变，也用于应用内悬浮小窗的进度线。省略时已播段为纯色 | #FFB759 |
| commentPage | 视频详情页的简介、评论、楼中楼面板和发评论栏的底色，默认系统背景（浅色白、深色黑）。和 page 用同一色系、略浅一点最协调 | #F7FBFA |

### 图片键

静态图片接受 PNG 或单页 PDF。

| 键 | 位置及省略时的表现 | 推荐 PNG 像素 |
|---|---|---|
| home.header | 首页顶区（连同状态栏、搜索行和频道栏）；省略时为原有顶区。默认只在 iPhone 上显示；iPad 和 iPhone Duo 上要显示，见下文「适配 iPad 和 iPhone Duo」 | 1200 × 465 |
| home.header.large | iPad 和 iPhone Duo 上的首页顶区，给了就在这两种屏幕上代替 home.header，iPhone 上不用。见「适配 iPad 和 iPhone Duo」（1.0.72 及以上） | 2752 × 400 |
| page.background | 列表页的壁纸（首页、动态、消息、我的、设置等），铺满整页、不随列表滚动，盖在 page 颜色下面：给 page 加透明度（例如 `#BAE5F4AA`）才看得见图。图要淡、要柔和，上面还有文字和卡片；配 `layout.cards: "glass"` 最好看。省略时没有壁纸 | 1290 × 2796 |
| mine.header | 我的页账号头部：按卡片宽度缩放、底边对齐头部底边、顶部和左右两侧渐隐，比头部高时只裁掉顶部；`layout.mineHeader` 为 `fullBleed` 时改为从屏幕顶端铺满（见「排布选项」）。省略时为原有账号头部。和 home.header 一样默认只在 iPhone 上显示 | 1200 × 1000（fullBleed 1290 × 1200） |
| mine.header.large | iPad 和 iPhone Duo 上的我的页账号头部，给了就在这两种屏幕上代替 mine.header，排法同 mine.header（卡片式或 fullBleed）。见「适配 iPad 和 iPhone Duo」（1.0.72 及以上） | 1200 × 1000（fullBleed 2460 × 1200） |
| tab.background | 底栏背景，文字区域尽量留白；省略时为原有材质 | 1200 × 192 |
| state.empty | 列表为空时的插图；省略时为原页图标 | 360 × 264 |
| state.empty.search | 搜索无结果；省略时取 state.empty，再取页面图标 | 360 × 264 |
| state.empty.comments | 评论列表为空；省略时取 state.empty，再取页面图标 | 360 × 264 |
| state.failure | 整页加载失败，重试按钮和文字保留；省略时为感叹号 | 360 × 264 |
| state.loading | 整页加载；省略时为系统加载指示 | 288 × 216 |
| player.thumb | 进度条滑块：竖屏刷视频、横屏全屏和详情页播放器，显示在已播边缘，完整图像适配 20 pt；详情播放器隐藏控件后底部的细进度线不显示滑块。省略时保留原滑块 | 60 × 60，最长边 512 |

预览图推荐 900 × 240。首页头图与栏背景居中裁切以填满空间：手机上首页顶区约 402 × 156 pt，左右 10% 和搜索行、频道胶囊所在的位置尽量留白，更宽的 iPad 顶区会裁掉上下而不是左右。我的页头图按卡片宽度等比缩放、底边对齐，不裁左右，左右两侧各约 20 pt 渐隐，头像和昵称在中间，装饰放两侧（离边缘留一点）和底部。插图和图标等比完整显示。播放器等图标只影响实际存在的动作，其可用条件与按钮布局由用户的设置及视频类型决定。图标建议透明底、72 × 72 或 90 × 90 px 的 @3x PNG。也支持 @2x PNG 和单页 PDF。PNG 使用原始像素，文件名以 `@2x.png` 结尾表示二倍率，其余视为三倍率。PDF 按 MediaBox 点数乘 3（文件名以 @2x.pdf 结尾时乘 2）计算像素。图标会适配对应 SF Symbol 的字号和比例。

### 排布选项

`layout` 里的键都可以省略，省略时是轻哩原来的样子。含有 `layout`、`commentPage`、`page.background` 或 `state.refreshPullStrip`、`state.refreshReadyStrip`、`state.refreshFinishStrip` 的包需要轻哩 1.0.70 及以上，更早的版本会拒绝导入。

| 键 | 取值 | 说明 |
|---|---|---|
| tabLabels | `"shown"`（默认）或 `"hidden"` | `hidden`：主底栏只显示图标，不显示「首页」「动态」等文字。iPad 侧栏和旁白仍有栏目名称。配合自己画的图标使用，图标要一眼能看出是哪个栏目 |
| mineHeader | `"card"`（默认）或 `"fullBleed"` | `card`：mine.header 是账号头部卡片里的背景，规则见上表。`fullBleed`：mine.header 从屏幕最顶端铺满整个宽度（状态栏和导航栏下面也是图），随页面滚动，下拉时放大；图片下面 40% 渐隐进页面底色，头像、昵称、等级和动态/关注/粉丝数压在图上。推荐 1290 × 1200 px：头像在正中、距顶约 75–170 pt（对应像素约 225–510），左右两侧和底部放装饰，中间一条竖带留给头像和昵称，不要放高对比的细节。关注粉丝数下面的卡片用 card 颜色，想让图透出来就给 card 加透明度，例如 `#FFFFFF99` |

| cards | `"solid"`（默认）或 `"glass"` | `glass`：分组列表（我的、设置等）的卡片换成磨砂材质，再叠一层 card 颜色作色调；card 要带透明度，例如 `#FFFFFF88`。配 page.background 或通顶头图时卡片能透出底下的颜色，自带边缘，不会和页面融在一起 |
| font | `"default"`（默认）、`"rounded"` 或 `"serif"` | 整个 App 的字形：`rounded` 圆体，适合可爱、软萌的主题；`serif` 衬线，适合书卷、水墨、复古的主题。中文字形由系统决定，变化主要在数字和字母上 |
| largeScreens | `"phoneOnly"`（默认）或 `"adapted"` | 声明首页顶区图和我的页头图也为 iPad、iPhone Duo 画好了。`phoneOnly`：这两张图只在 iPhone 上显示。`adapted`：iPad 和 Duo 上也显示，有 `.large` 图时用 `.large`，没有时用手机那张。需要 1.0.72 及以上，见「适配 iPad 和 iPhone Duo」 |

```json
"layout": {"tabLabels": "hidden", "mineHeader": "fullBleed", "cards": "glass", "font": "rounded"}
```

### 浅色和深色图片

`images` 里的每个键都可以给路径字符串，也可以给对象。普通图片对象的路径写在 `light` 和 `dark` 中，至少给一项。帧条还可指定播放节奏，单动画刷新头的路径写在 `loop` 中，见下节。只给一项时两个模式共用。模式取当前界面的外观，使用深色控件的播放器会取深色图。预览优先使用 `preview`，未给时使用当前外观的首页头图。

```json
"images": {
  "home.header": {"light": "assets/coast.png", "dark": "assets/coast-night.png"},
  "mine.header": {"dark": "assets/night.png"}
}
```

### 视频背景

`videos` 让一张图片动起来：视频叠在同一个键的图片上，按图片的框铺满（多出的部分裁掉），没有声音、循环播放。目前只有 `mine.header` 一个键（我的页账号头部，卡片式和 `fullBleed` 通顶式都可以）。需要**轻哩 1.0.71 及以上**，更早的版本会拒绝导入。

```json
"images": {"mine.header": {"light": "assets/mine.png", "dark": "assets/mine-night.png"}},
"videos": {"mine.header": {"light": "assets/mine.mp4"}}
```

- 必须同时给 `images` 里同名的图片。视频第一帧出来之前、开了「减弱动态效果」或低电量模式、离开这一页或 App 退到后台时，都显示这张图，所以图应该就是视频的某一帧，宽高比和构图都要一致，否则切换时会跳。
- 和图片一样，可以给路径字符串（两个模式共用），也可以给 `light` / `dark`。**只给一项时，另一个模式不播视频，只显示图片**：白天的视频到了深色模式通常太亮。
- 文件：assets 下的 `.mp4`，H.264 或 HEVC，只能有一条画面轨，不能带音轨，0.5 至 30 秒，每边 16 至 2048 像素，单个文件不超过 8 MiB。首尾帧最好能接上，循环时才不会跳。
- 和图片一样默认只在 iPhone 上显示。`mine.header.large` 也可以配视频（键名相同），在 iPad 和 Duo 上播放，见下节。

### 适配 iPad 和 iPhone Duo

iPad 和 iPhone Duo 的页面比手机宽得多，首页顶栏和我的页头部是浮在页面上的玻璃块。照手机画的 home.header、mine.header 拉到这么宽会糊、会被裁，所以默认**只在 iPhone 上显示**，iPad 和 Duo 用轻哩原来的顶栏和头部；主题的颜色、图标、底栏、壁纸、插图在所有设备上照常生效。想在这两种屏幕上也显示头图，二选一（需要**轻哩 1.0.72 及以上**，更早的版本会拒绝导入带这些键的包）：

1. **另画一套宽屏图（推荐）**：在 `images` 里加 `home.header.large`、`mine.header.large`（可以只给其中一张，也可以分浅色和深色）。iPad 和 Duo 上用 `.large`，iPhone 上仍用原来那张。给了 `.large` 就等于声明这张图适配了，不用再写 `largeScreens`。
2. **手机图本来就够用**：图的主体在正中、四周是能随便裁的纯色或纹理时，在 `layout` 里写 `"largeScreens": "adapted"`，iPad 和 Duo 直接用手机那张。

```json
"images": {
  "home.header": "assets/home.png",
  "home.header.large": {"light": "assets/home-wide.png", "dark": "assets/home-wide-night.png"},
  "mine.header": "assets/mine.png",
  "mine.header.large": "assets/mine-wide.png"
},
"layout": {"mineHeader": "fullBleed"}
```

各屏幕的页面宽度（单位 pt，竖着拿 / 横着拿）：

| 屏幕 | 页面宽度 | 说明 |
|---|---|---|
| iPhone | 375–440 | 用 home.header、mine.header |
| iPad mini | 744 / 1133 | 横着拿时左侧多一条侧栏 |
| iPad Air、iPad Pro 11 | 820–834 / 1180–1210 | 同上 |
| iPad Pro 13 | 1032 / 1376 | 同上 |
| iPhone Duo 内屏 | 669 / 951 | 竖着拿时右上角是状态栏，顶栏一行会伸到它左边；屏幕四角圆角约 55 pt，靠边角的地方别放重点 |
| iPhone Duo 外屏 | 窄屏 | 状态栏、按钮和底栏在侧面一列，图只铺在那一列旁边 |

宽屏上首页顶区通常只有一行（搜索和频道并排），连状态栏高约 90–130 pt，比手机矮得多。

画图要点：

- **home.header.large** 推荐 2752 × 400 px（1376 × 200 pt 的二倍图）。按顶区等比放大铺满、居中裁切：宽屏裁上下，窄一点的屏幕（Duo 竖屏 669 pt）裁左右，左右各可能裁掉约 20%。主体放在**中间 60% 宽、垂直居中**的位置；左侧 10% 是头像和搜索框，下方三分之一是频道胶囊，这些地方只放平滑底色。
- **mine.header.large**：页面宽度 820 pt 及以上时（大多数 iPad、横着的 Duo），我的页分成左右两栏，头部在左栏的卡片里，宽度约 320–420 pt，按卡片式的规则画，1200 × 1000 px 即可。更窄时（iPad mini 竖屏、Duo 竖屏、分屏小窗）是单栏，`fullBleed` 时图从顶端铺满 669–819 pt 宽：手机那张 1290 × 1200 会被放大到 700 pt 高，所以宽屏版推荐 **2460 × 1200 px**（约 2:1）。头像在正中，距顶约 75–170 pt；两侧放装饰；下面 40% 自动渐隐进 page 色。
- 浅色、深色、视频的规则和手机那张一样。`videos` 里也可以给 `mine.header.large`，必须同时有同名图片。
- 做完在 iPad 模拟器（竖、横）和 iPhone Duo 模拟器（内屏竖、横，外屏）里各看一遍，没有条件时请有设备的人帮忙看。

### 动画帧条

下面这些键给的是帧条。把动画的每一帧从左到右拼成一张横长 PNG。表中的时长按默认 8 fps 计算。

| 键 | 位置及省略时的表现 | 推荐尺寸 |
|---|---|---|
| state.loadingStrip | 整页加载，延迟出现后循环，显示在 72 pt 方框；省略时依次用 state.loading、系统加载指示 | 768 × 96，8 帧 |
| state.refreshPullStrip | 列表顶部，随手指下拉从左到右选帧，往回推则倒退。末帧表示可以松手。省略时用原来的圆环和箭头 | 960 × 120，8 帧 |
| state.refreshReadyStrip | 拉够距离、还没松手时循环，往回推即退出。省略时停在下拉条末帧；也没给下拉条时用原来的满环 | 480 × 120，4 帧 |
| state.refreshStrip | 普通路径在触发刷新后循环；写成 `{"loop": …}` 可让同一张图接管整个手势（见下文）。省略时用原来的转圈 | 432 × 72，6 帧；与新阶段配套可用 720 × 120，6 帧 |
| state.refreshFinishStrip | 刷新成功后从头播一次，末帧随列表收起。省略时用原来的完成勾；请求失败直接收起 | 480 × 120，4 帧 |
| player.loadingStrip | 视频详情、竖屏视频和直播等待画面，或播放中缓冲时，在原有延迟后循环，显示在 32 pt 方框；省略时用原加载指示 | 576 × 72，8 帧 |
| player.thumbStrip | 拖动进度条时滑块循环播放；静止时用 player.thumb，没给静态图则停在首帧 | 360 × 60，6 帧 |
| tab.home.selectedStrip | 切入首页时播一次，结束回到选中图标 | 576 × 72，8 帧 |
| tab.search.selectedStrip | 切入搜索时播一次，结束回到选中图标 | 576 × 72，8 帧 |
| tab.dynamics.selectedStrip | 切入动态时播一次，结束回到选中图标 | 576 × 72，8 帧 |
| tab.mine.selectedStrip | 切入我的时播一次，结束回到选中图标 | 576 × 72，8 帧 |
| tab.messages.selectedStrip | 切入消息时播一次，结束回到选中图标 | 576 × 72，8 帧 |
| video.like.selectedStrip | 视频详情、剧集、全屏紧凑行和竖屏右栏直接加赞时播一轮。设字形边长为 g，画在 3g 方框内，框中心高于字形中心 0.5g。拇指中心放在帧的 (50%, 66⅔%)，宽约帧的 ⅓，首末帧分别对齐未赞、已赞图标。播放时只替换字形，结束后显示真实状态；省略时沿用按钮缩放 | 768 × 128，6 帧，0.75 秒 |
| player.doubleTapLikeStrip | 竖屏画面双击点赞时播一轮，已赞也可播放。96 pt 方框底边中点贴触点，上方不足时以触点为中心，限制在画面内。右栏同步选中；省略时沿用右栏反馈 | 1280 × 128，10 帧，1.25 秒 |
| video.triple.burstStrip | 长按三连完整成功后，在可见的赞、币、收藏字形中心同时播一轮粒子，各框边长为锚点长边的 2.25 倍，最多 96 pt。中心留透明，保留原字形；省略时显示原生冲击波和火花。蓄力和提前松手沿用原来的进度环 | 1024 × 128，8 帧，1 秒 |
| dynamic.like.selectedStrip | 动态卡和动态详情直接加赞时播一轮。48 pt 方框中心在拇指正上方 8 pt，中心留透明；下方图标和计数照常更新 | 576 × 96，6 帧，0.75 秒 |
| comment.like.selectedStrip | 评论、楼中楼和竖屏评论抽屉直接加赞时播一轮，替换本次字形缩放。36 pt 方框中心在拇指正上方 6 pt，中心留透明；省略时沿用字形缩放 | 384 × 96，4 帧，0.5 秒 |

**帧条规格与内存**

- 横排至少两个等大的正方形。宽度必须是高度的整数倍。接受 8 位 RGB、RGBA 或索引色静态 PNG，可保留透明度。最长边 4096 px，单图最多 4194304 像素，帧数由图片尺寸和预算决定。
- 全包帧条合计 **8 MiB**。同一路径只计一次，两个外观用了不同文件就分别计入。按解码为 RGBA 后每行字节数向上对齐到 64 字节、乘以高度估算；客户端也检查实际位图占用，取较大值。一张 3600 × 180 原条占 2,592,000 字节（约 2.47 MiB），浅深色各一张后还可留约 3 MiB 给其他效果。
- 为兼容已能导入的 v1 包，如果所有帧条都符合原规格（8 位 RGB/RGBA、2–12 帧、每帧 ≤128 px、每张 ≤1 MiB），且没有使用新节奏或单动画头，仍按原整包上限导入。
- 加载动画在加载期间循环；开启「减弱动态效果」时加载和拖动停在首帧，底栏不播动画。
- 底栏动画首次出现、重复点当前栏目、拖动未选定时不播。系统会自行决定搜索栏目和侧栏的呈现。
- 每帧的主体重心和透明留白保持一致，切帧时就不会跳。

**定时播放**

按时间播放的每个图片键可选填 `fps`（1–60 的整数）或 `frameMs`（从左至右每帧的毫秒数，每项为 16–2000 的整数），两者互斥。省略时每帧 125 ms，即 8 fps。逐帧时长的项数须与实际帧数相等，浅深两张图都要匹配。节奏属于图片键，同一个文件在不同位置可有不同节奏。按距离选帧的 `state.refreshPullStrip` 只接受路径和浅深色版本。

```json
"images": {
  "player.loadingStrip": {"dark": "assets/spin.png", "fps": 24},
  "video.like.selectedStrip": {"light": "assets/like.png", "frameMs": [50, 50, 100, 200]}
}
```

**单动画刷新头**

```json
"images": {
  "state.refreshStrip": {"loop": "assets/roll.png", "fps": 20}
}
```

`loop` 接受一个路径，或 `{"light":"assets/day.png","dark":"assets/night.png"}`，只给一种外观时共用。它接管整个刷新手势，优先于另外三个阶段键。首次下拉露出第 0 帧，超过头高即开始循环，松手后接着播。回推到阈值内、请求成功或失败时都停在当时显示的帧，下次开始播放从第 0 帧起。收起时没有箭头、完成勾、文字或额外停留。开启「减弱动态效果」时全程显示首帧。

| 与 `loop` 同级的选项 | 范围与默认值 | 表现 |
|---|---|---|
| `height` | 24–60 的整数，默认 60，单位 pt | 首行上方的头高，也用作松手触发距离。系统刷新控件负责收回列表。 |
| `size` | 16 至 `height` 的整数，默认等于头高，单位 pt | 方形图位在刷新头内水平、垂直居中。 |
| `pull` | `"still"`（默认）或 `"play"` | 默认在阈值前静止；设为 `"play"` 时，从拉开列表起就播放，跨阈值和松手都接着播。 |

新选项沿用 `formatVersion: 1`，需要**轻哩 1.0.70 及以上**，更早的版本会拒绝导入。仅给 `state.refreshStrip` 加节奏时，仍使用下文的旧布局；选用单动画头须明确写 `loop`。

以上五个点赞和三连帧条均可独立省略，也可分别提供浅色和深色版本。含任一新帧条的主题包需要**轻哩 1.0.70 及以上**，旧版会因未知图片键拒绝导入。仅添加静态图标 `icons.video.like.selected` 时，旧版允许导入并忽略此键，1.0.70 起显示已赞图标。

直接加赞时，图标与计数先更新，失败立即撤掉动画并恢复状态。取消点赞、回滚和其他页面同步状态时都不播加赞帧条。开启「减弱动态效果」时直接显示最终状态；触发时资源仍在加载，本次沿用原反馈。竖屏设置为双击暂停时仍执行暂停。

**分阶段刷新头**

下拉刷新的四个键都写在 `images` 中，各自可省略，也可以分别提供 `light` / `dark`。想让达到阈值和松手后的动作连贯，可以让两个键共用一张 PNG：

```json
"images": {
  "state.refreshPullStrip": "assets/pull.png",
  "state.refreshReadyStrip": "assets/loop.png",
  "state.refreshStrip": "assets/loop.png",
  "state.refreshFinishStrip": "assets/done.png"
}
```

提供下拉条或可松手条时，列表顶部拉开 60 pt 即可松手，回推到阈值以下就取消待刷新。提供任一新阶段时，主题图显示在首行正上方水平居中的 60 × 60 pt 方框内，不额外加边。主体所需的留白画进每帧。只提供旧的 `state.refreshStrip` 时，仍按原来的 70 pt 触发，循环图仍占 30 × 30 pt。

开启「减弱动态效果」时，下拉用首帧，可松手用该段首帧（只给下拉条则用其末帧），刷新中停在首帧，成功直接显示收尾末帧约 0.2 秒。使用默认帧率时，4 帧收尾会在 0.5 秒后开始收起，无需另加停顿。新键沿用 `formatVersion: 1`，需要轻哩 1.0.70 及以上；更早的版本不认识这些键，会拒绝导入。

用 ImageMagick 拼帧条（帧文件名补零，保证排序正确）：

```sh
# frame-01.png … frame-08.png 都是 72 × 72 的透明 PNG
magick frame-0*.png +append -depth 8 PNG32:assets/tab-home-strip.png
```

### 图标键

表中每行是一个独立的键。普通按钮使用 SF Symbol 作为回落。视频互动行保留轻哩原有矢量字形，表中给出等义 SF Symbol。图标推荐 72 × 72 或 90 × 90 px 的透明底 PNG，格式和模板规则见上；未给时沿用原有 SF Symbol 或轻哩矢量字形。相同区域内使用同一个键的位置会一起替换。

| 键 | 界面 / 动作 | 默认或等义 SF Symbol |
|---|---|---|
| `tab.home.normal` | 主底栏 普通 | `play.rectangle` |
| `tab.home.selected` | 主底栏 选中 | `play.rectangle` |
| `tab.search.normal` | 主底栏 普通 | `magnifyingglass` |
| `tab.search.selected` | 主底栏 选中 | `magnifyingglass` |
| `tab.dynamics.normal` | 主底栏 普通 | `person.2` |
| `tab.dynamics.selected` | 主底栏 选中 | `person.2` |
| `tab.mine.normal` | 主底栏 普通 | `person.crop.circle` |
| `tab.mine.selected` | 主底栏 选中 | `person.crop.circle` |
| `tab.messages.normal` | 主底栏 普通（「消息」栏目，导航布局里加上才有） | `bell` |
| `tab.messages.selected` | 主底栏 选中 | `bell` |
| `search.magnifyingglass` | 搜索页顶部与输入框 | `magnifyingglass` |
| `search.xmark.circle.fill` | 搜索页顶部与输入框 | `xmark.circle.fill` |
| `search.line.3.horizontal.decrease` | 搜索页顶部与输入框 | `line.3.horizontal.decrease` |
| `search.ellipsis` | 搜索页顶部与输入框 | `ellipsis` |
| `dynamic.number` | 动态页工具栏 | `number` |
| `dynamic.person.2` | 动态页工具栏 | `person.2` |
| `dynamic.square.and.pencil` | 动态页工具栏 | `square.and.pencil` |
| `dynamic.line.3.horizontal.decrease.circle` | 动态页工具栏 | `line.3.horizontal.decrease.circle` |
| `inbox.followers` | 消息中心及会话 | `person.badge.plus` |
| `inbox.more` | 消息中心及会话 | `ellipsis` |
| `inbox.settings` | 消息中心及会话 | `gearshape` |
| `inbox.bubble.left.and.text.bubble.right.fill` | 消息中心及会话 | `bubble.left.and.text.bubble.right.fill` |
| `inbox.at` | 消息中心及会话 | `at` |
| `inbox.hand.thumbsup.fill` | 消息中心及会话 | `hand.thumbsup.fill` |
| `inbox.bell.fill` | 消息中心及会话 | `bell.fill` |
| `video.like` | 视频详情互动行、竖屏视频右侧按钮 | `hand.thumbsup` |
| `video.like.selected` | 视频已赞静态图。推荐单张 72 × 72 px，可用单页 PDF；居中适配原字形框，按 template 着色。用于已赞、帧条收尾和减弱动态效果；省略时取 video.like，再回落到本入口已赞字形 | `hand.thumbsup.fill` |
| `video.dislike` | 视频详情互动行、竖屏视频右侧按钮 | `hand.thumbsdown` |
| `video.coin` | 视频详情互动行、竖屏视频右侧按钮 | `bitcoinsign.circle` |
| `video.favorite` | 视频详情互动行、竖屏视频右侧按钮 | `star` |
| `video.share` | 视频详情互动行、竖屏视频右侧按钮 | `arrowshape.turn.up.right` |
| `home.search` | 首页搜索入口 | `magnifyingglass` |
| `home.messages` | 首页消息；登录后显示 | `bell` |
| `home.scan` | 首页扫一扫按钮（「导航布局 → 首页顶栏」选了扫一扫才有） | `qrcode.viewfinder` |
| `home.portrait` | 首页竖屏刷视频按钮（消息在底栏时默认显示，或在「首页顶栏」里选） | `rectangle.portrait` |
| `card.views` | 首页卡片 · 视频播放数 | `play.rectangle` |
| `card.liveViewers` | 首页卡片 · 直播观看人数 | `person.2` |
| `card.danmaku` | 首页卡片 · 弹幕数 | `list.bullet.rectangle` |
| `card.watched` | 首页卡片 · 已关注标记 | `checkmark.circle.fill` |
| `card.more` | 首页卡片 · 更多操作菜单 | `ellipsis` |
| `player.play` | 播放器 · 播放 | `play.fill` |
| `player.pause` | 播放器 · 暂停 | `pause.fill` |
| `player.danmaku.on` | 播放器 · 弹幕开启状态 | `text.bubble.fill` |
| `player.danmaku.off` | 播放器 · 弹幕关闭状态 | `text.bubble` |
| `player.fullscreen` | 播放器 · 进入或退出全屏 | `arrow.up.left.and.arrow.down.right` |
| `player.portrait` | 播放器 · 进入竖屏刷视频 | `rectangle.portrait` |
| `player.next` | 播放器 · 下一集 | `forward.end.fill` |
| `player.previous` | 播放器 · 上一集 | `backward.end.fill` |
| `player.lock` | 播放器 · 已锁定的锁键 | `lock` |
| `player.unlock` | 播放器 · 未锁定的锁键 | `lock.open` |
| `player.screenshot` | 播放器 · 截图与动图入口 | `camera` |
| `player.more` | 播放器 · 更多设置 | `ellipsis` |
| `player.pip` | 播放器 · 画中画入口 | `pip.enter` |
| `player.cast` | 播放器 · 电视投屏入口 | `airplayvideo` |
| `player.captions` | 播放器 · 字幕菜单，两态共用 | `captions.bubble` |
| `player.queue` | 播放器 · 选集菜单 | `list.bullet` |
| `mac.toolbar.chevron.backward` | Mac 窗口工具栏 | `chevron.backward` |
| `mac.toolbar.chevron.forward` | Mac 窗口工具栏 | `chevron.forward` |
| `mac.toolbar.arrow.clockwise` | Mac 窗口工具栏 | `arrow.clockwise` |
| `mac.toolbar.macwindow.badge.plus` | Mac 窗口工具栏 | `macwindow.badge.plus` |
| `mac.toolbar.sidebar.leading` | Mac 窗口工具栏 | `sidebar.leading` |
| `mac.sidebar.play.rectangle` | Mac 侧栏 | `play.rectangle` |
| `mac.sidebar.flame` | Mac 侧栏 | `flame` |
| `mac.sidebar.chart.bar` | Mac 侧栏 | `chart.bar` |
| `mac.sidebar.square.grid.2x2` | Mac 侧栏 | `square.grid.2x2` |
| `mac.sidebar.film` | Mac 侧栏 | `film` |
| `mac.sidebar.dot.radiowaves.left.and.right` | Mac 侧栏 | `dot.radiowaves.left.and.right` |
| `mac.sidebar.person.2` | Mac 侧栏 | `person.2` |
| `mac.sidebar.bubble.left.and.bubble.right` | Mac 侧栏 | `bubble.left.and.bubble.right` |
| `mac.sidebar.clock` | Mac 侧栏 | `clock` |
| `mac.sidebar.text.badge.plus` | Mac 侧栏 | `text.badge.plus` |
| `mac.sidebar.star` | Mac 侧栏 | `star` |
| `mac.sidebar.arrow.down.circle` | Mac 侧栏 | `arrow.down.circle` |
| `mac.sidebar.person.crop.circle` | Mac 侧栏 | `person.crop.circle` |
| `mac.sidebar.gearshape` | Mac 侧栏 | `gearshape` |
| `mine.arrow.down.circle.fill` | 我的 · 离线缓存 | `arrow.down.circle.fill` |
| `mine.arrow.triangle.2.circlepath` | 我的 · 大会员 · 自动续费管理 | `arrow.triangle.2.circlepath` |
| `mine.bitcoinsign.circle.fill` | 我的页入口或菜单 | `bitcoinsign.circle.fill` |
| `mine.bubble.left.and.bubble.right.fill` | 我的 · 消息中心 | `bubble.left.and.bubble.right.fill` |
| `mine.chart.line.uptrend.xyaxis` | 我的页入口或菜单 | `chart.line.uptrend.xyaxis` |
| `mine.clock.arrow.circlepath` | 我的 · 观看历史、观看历史设置 | `clock.arrow.circlepath` |
| `mine.creditcard.fill` | 我的 · 大会员 · 我的钱包 | `creditcard.fill` |
| `mine.crown.fill` | 我的 · 大会员、开通 / 续费大会员（GitHub 版） | `crown.fill` |
| `mine.ellipsis` | 我的页入口或菜单 | `ellipsis` |
| `mine.eye.slash` | 我的页入口或菜单 | `eye.slash` |
| `mine.gearshape.fill` | 我的 · 设置 | `gearshape.fill` |
| `mine.hand.raised.fill` | 我的 · 空间隐私 | `hand.raised.fill` |
| `mine.headphones` | 我的 · 听视频 | `headphones` |
| `mine.iphone.gen3` | 我的 · 登录设备 | `iphone.gen3` |
| `mine.key.fill` | 我的 · 移动端授权 | `key.fill` |
| `mine.location.fill` | 我的页入口或菜单 | `location.fill` |
| `mine.person.2.fill` | 我的 · 切换账号 | `person.2.fill` |
| `mine.person.crop.circle` | 我的 · 登录轻哩 | `person.crop.circle` |
| `mine.person.crop.circle.badge.checkmark` | 我的 · 账号用途 | `person.crop.circle.badge.checkmark` |
| `mine.person.crop.circle.badge.xmark` | 我的 · 黑名单管理 | `person.crop.circle.badge.xmark` |
| `mine.person.crop.circle.dashed` | 我的 · 切换到游客模式 | `person.crop.circle.dashed` |
| `mine.person.crop.circle.fill` | 我的 · 账号资料、账号管理 | `person.crop.circle.fill` |
| `mine.plus` | 我的 · 添加账号 | `plus` |
| `mine.rectangle.stack.fill` | 我的 · 我的订阅 | `rectangle.stack.fill` |
| `mine.square.grid.2x2.fill` | 我的 · 概览 | `square.grid.2x2.fill` |
| `mine.star.fill` | 我的 · 我的收藏 | `star.fill` |
| `mine.text.badge.plus` | 我的 · 稍后再看 | `text.badge.plus` |
| `settings.airplane.departure` | 设置 · 使用空降助手 | `airplane.departure` |
| `settings.antenna.radiowaves.left.and.right` | 设置 · 蜂窝网络 | `antenna.radiowaves.left.and.right` |
| `settings.app.fill` | 设置 · 应用图标 | `app.fill` |
| `settings.arrow.counterclockwise.circle.fill` | 设置 · 从数据包恢复 | `arrow.counterclockwise.circle.fill` |
| `settings.arrow.down.app.fill` | 设置 · 版本与更新 | `arrow.down.app.fill` |
| `settings.arrow.down.right.and.arrow.up.left` | 设置 · 双指允许缩小画面 | `arrow.down.right.and.arrow.up.left` |
| `settings.arrow.triangle.2.circlepath` | 设置 · 在此设备同步观看进度、恢复原版缓存清单 | `arrow.triangle.2.circlepath` |
| `settings.aspectratio` | 设置 · 视频比例 | `aspectratio` |
| `settings.at` | 设置 · 屏蔽只包含 @ 的评论 | `at` |
| `settings.bag.fill` | 设置 · 空间显示 UP 主的小店 | `bag.fill` |
| `settings.bell.badge` | 设置分类、选项或共用设置行 | `bell.badge` |
| `settings.bell.badge.fill` | 设置 · 未读提醒 | `bell.badge.fill` |
| `settings.bitcoinsign.circle.fill` | 设置分类、选项或共用设置行 | `bitcoinsign.circle.fill` |
| `settings.bolt.fill` | 设置分类、选项或共用设置行 | `bolt.fill` |
| `settings.book.fill` | 设置分类、选项或共用设置行 | `book.fill` |
| `settings.bookmark.fill` | 设置 · 记住播放进度 | `bookmark.fill` |
| `settings.bubble.left.and.bubble.right` | 设置 · 楼中楼 | `bubble.left.and.bubble.right` |
| `settings.bubble.left.and.exclamationmark.bubble.right` | 设置分类、选项或共用设置行 | `bubble.left.and.exclamationmark.bubble.right` |
| `settings.bubble.left.fill` | 设置 · 评论设置 | `bubble.left.fill` |
| `settings.calendar` | 设置 · 番剧首页显示更新日历 | `calendar` |
| `settings.captions.bubble` | 设置 · 同时缓存字幕和弹幕 | `captions.bubble` |
| `settings.cart.badge.minus` | 设置 · 屏蔽带货评论、隐藏带货动态 | `cart.badge.minus` |
| `settings.chevron.left.forwardslash.chevron.right` | 设置 · 项目源码 | `chevron.left.forwardslash.chevron.right` |
| `settings.circle.lefthalf.filled` | 设置 · 外观模式 | `circle.lefthalf.filled` |
| `settings.clock.arrow.circlepath` | 设置 · 保存搜索记录、查看历史记录 | `clock.arrow.circlepath` |
| `settings.crown.fill` | 设置 · 自动领取大会员经验 | `crown.fill` |
| `settings.dial.medium.fill` | 设置 · 播放倍速 | `dial.medium.fill` |
| `settings.doc.badge.plus` | 设置分类、选项或共用设置行 | `doc.badge.plus` |
| `settings.doc.on.clipboard` | 设置 · 复制到剪贴板 | `doc.on.clipboard` |
| `settings.doc.richtext.fill` | 设置分类、选项或共用设置行 | `doc.richtext.fill` |
| `settings.doc.text.fill` | 设置 · 开源许可 | `doc.text.fill` |
| `settings.doc.zipper` | 设置 · 文件格式 | `doc.zipper` |
| `settings.dot.radiowaves.left.and.right` | 设置 · 直播、当前线路、展开正在直播的 UP 主 | `dot.radiowaves.left.and.right` |
| `settings.drop` | 设置 · 液态玻璃底栏 | `drop` |
| `settings.exclamationmark.bubble` | 设置 · 举报用户 | `exclamationmark.bubble` |
| `settings.externaldrive.fill` | 设置 · 导入与导出所有数据、本地数据包 | `externaldrive.fill` |
| `settings.externaldrive.fill.badge.icloud` | 设置分类、选项或共用设置行 | `externaldrive.fill.badge.icloud` |
| `settings.eye.slash` | 设置分类、选项或共用设置行 | `eye.slash` |
| `settings.ferry.fill` | 设置分类、选项或共用设置行 | `ferry.fill` |
| `settings.film` | 设置 · 显示番剧评论 | `film` |
| `settings.film.fill` | 设置分类、选项或共用设置行 | `film.fill` |
| `settings.film.stack` | 设置 · 播放器内核 | `film.stack` |
| `settings.flame.fill` | 设置 · 显示热搜 | `flame.fill` |
| `settings.folder` | 设置 · 选择文件 | `folder` |
| `settings.folder.badge.plus` | 设置 · 选择原版缓存目录 | `folder.badge.plus` |
| `settings.folder.fill` | 设置 · 关注分组 | `folder.fill` |
| `settings.forward.end.alt` | 设置 · 番剧片头片尾 | `forward.end.alt` |
| `settings.forward.end.fill` | 设置 · 空降助手 | `forward.end.fill` |
| `settings.gauge.with.dots.needle.67percent` | 设置 · 刷新率 | `gauge.with.dots.needle.67percent` |
| `settings.gearshape.fill` | 设置分类、选项或共用设置行 | `gearshape.fill` |
| `settings.graduationcap.fill` | 设置分类、选项或共用设置行 | `graduationcap.fill` |
| `settings.hand.draw.fill` | 设置 · 界面与手势 | `hand.draw.fill` |
| `settings.hand.raised` | 设置分类、选项或共用设置行 | `hand.raised` |
| `settings.hand.raised.fill` | 设置 · 黑名单 | `hand.raised.fill` |
| `settings.hand.tap.fill` | 设置 · 点按弹幕时悬停 | `hand.tap.fill` |
| `settings.hand.thumbsup.fill` | 设置 · 隐藏收到的赞 | `hand.thumbsup.fill` |
| `settings.heart.fill` | 设置 · 我的粉丝 | `heart.fill` |
| `settings.icloud.and.arrow.down.fill` | 设置 · 读取并预览数据包 | `icloud.and.arrow.down.fill` |
| `settings.icloud.and.arrow.up` | 设置 · 保存一份当前设置 | `icloud.and.arrow.up` |
| `settings.icloud.and.arrow.up.fill` | 设置分类、选项或共用设置行 | `icloud.and.arrow.up.fill` |
| `settings.icloud.fill` | 设置 · WebDAV 备份 | `icloud.fill` |
| `settings.info.circle` | 设置 · 账号用途说明 | `info.circle` |
| `settings.info.circle.fill` | 设置 · 关于与数据管理 | `info.circle.fill` |
| `settings.keyboard` | 设置 · 手动输入 | `keyboard` |
| `settings.line.3.horizontal.decrease` | 设置 · 弹幕关键词屏蔽、默认分类 | `line.3.horizontal.decrease` |
| `settings.line.3.horizontal.decrease.circle.fill` | 设置 · 推荐过滤 | `line.3.horizontal.decrease.circle.fill` |
| `settings.list.clipboard` | 设置 · 从剪贴板导入 | `list.clipboard` |
| `settings.lock.doc` | 设置 · 上传加密数据包 | `lock.doc` |
| `settings.lock.open.fill` | 设置 · 解锁并预览 | `lock.open.fill` |
| `settings.magnifyingglass` | 设置 · 评论关键词搜索 | `magnifyingglass` |
| `settings.minus` | 设置 · 底部进度条 | `minus` |
| `settings.moon` | 设置 · 消息免打扰 | `moon` |
| `settings.music.note` | 设置分类、选项或共用设置行 | `music.note` |
| `settings.network` | 设置分类、选项或共用设置行 | `network` |
| `settings.network.badge.shield.half.filled` | 设置 · 使用 HTTP 代理 | `network.badge.shield.half.filled` |
| `settings.paintbrush.fill` | 设置分类、选项或共用设置行 | `paintbrush.fill` |
| `settings.paintpalette.fill` | 设置 · 主题颜色 | `paintpalette.fill` |
| `settings.pause.circle` | 设置分类、选项或共用设置行 | `pause.circle` |
| `settings.person.2.crop.square.stack` | 设置 · UP 主面板 | `person.2.crop.square.stack` |
| `settings.person.2.fill` | 设置 · 用户社群、动态筛选、我的关注 | `person.2.fill` |
| `settings.person.3` | 设置 · 显示关注的全部 UP 主 | `person.3` |
| `settings.person.crop.circle` | 设置 · 登录后查看 | `person.crop.circle` |
| `settings.person.crop.circle.fill` | 设置分类、选项或共用设置行 | `person.crop.circle.fill` |
| `settings.person.slash.fill` | 设置分类、选项或共用设置行 | `person.slash.fill` |
| `settings.person.text.rectangle` | 设置 · 查看创作者公示信息 | `person.text.rectangle` |
| `settings.photo.fill` | 设置 · 图片与实况照片 | `photo.fill` |
| `settings.photo.stack.fill` | 设置 · 图片缓存 | `photo.stack.fill` |
| `settings.pin` | 设置 · 置顶聊天 | `pin` |
| `settings.play.rectangle` | 设置 · 视频 | `play.rectangle` |
| `settings.play.rectangle.fill` | 设置 · 画面与音轨、YouTube 视频 | `play.rectangle.fill` |
| `settings.qrcode.viewfinder` | 设置分类、选项或共用设置行 | `qrcode.viewfinder` |
| `settings.quote.bubble` | 设置 · 歌词 | `quote.bubble` |
| `settings.rectangle.bottomhalf.inset.filled` | 设置 · 视频详情默认显示评论 | `rectangle.bottomhalf.inset.filled` |
| `settings.rectangle.bottomthird.inset.filled` | 设置 · 导航布局、显示动态详情操作栏 | `rectangle.bottomthird.inset.filled` |
| `settings.rectangle.expand.vertical` | 设置 · 播放画面延伸到屏幕边缘 | `rectangle.expand.vertical` |
| `settings.rectangle.stack.fill` | 设置分类、选项或共用设置行 | `rectangle.stack.fill` |
| `settings.rectangle.tophalf.inset.filled` | 设置 · 顶栏渐变模糊 | `rectangle.tophalf.inset.filled` |
| `settings.safari` | 设置 · 使用官方编辑器、网页举报、打开原视频 | `safari` |
| `settings.slider.horizontal.3` | 设置 · 详情与播放控制 | `slider.horizontal.3` |
| `settings.sparkle.magnifyingglass` | 设置 · Agent 模式 | `sparkle.magnifyingglass` |
| `settings.sparkles` | 设置 · 显示头像挂件和装扮卡、显示猜你想搜 | `sparkles` |
| `settings.sparkles.rectangle.stack` | 设置分类、选项或共用设置行 | `sparkles.rectangle.stack` |
| `settings.sparkles.tv` | 设置 · 画质、沿用原缓存音画质 | `sparkles.tv` |
| `settings.speaker.wave.2` | 设置 · 播放器音量 | `speaker.wave.2` |
| `settings.square.and.arrow.down` | 设置 · 从文件恢复、保存 JSON 文件 | `square.and.arrow.down` |
| `settings.square.and.arrow.up` | 设置 · 导出设置 | `square.and.arrow.up` |
| `settings.square.and.arrow.up.fill` | 设置分类、选项或共用设置行 | `square.and.arrow.up.fill` |
| `settings.square.and.pencil` | 设置 · 滚动时隐藏发评论按钮 | `square.and.pencil` |
| `settings.square.grid.2x2` | 设置 · 瀑布流布局 | `square.grid.2x2` |
| `settings.square.split.2x1` | 设置 · 瀑布流列数 | `square.split.2x1` |
| `settings.star.bubble` | 设置分类、选项或共用设置行 | `star.bubble` |
| `settings.star.circle.fill` | 设置 · 领取大会员经验 | `star.circle.fill` |
| `settings.star.fill` | 设置分类、选项或共用设置行 | `star.fill` |
| `settings.swatchpalette.fill` | 设置 · 主题 | `swatchpalette.fill` |
| `settings.text.bubble` | 设置 · 主评论、评论、显示跳过提示 | `text.bubble` |
| `settings.text.bubble.fill` | 设置 · 显示弹幕、直播醒目留言 | `text.bubble.fill` |
| `settings.text.cursor` | 设置 · 输入时显示搜索建议 | `text.cursor` |
| `settings.text.magnifyingglass` | 设置 · 显示搜索默认词 | `text.magnifyingglass` |
| `settings.textformat` | 设置 · 弹幕样式与过滤 | `textformat` |
| `settings.textformat.size` | 设置 · 字体与字号 | `textformat.size` |
| `settings.timer` | 设置 · 延长播放控件显示时间、最短片段时长 | `timer` |
| `settings.trash.fill` | 设置 · 清除图片及网络缓存、清空搜索记录 | `trash.fill` |
| `settings.waveform` | 设置 · 音质 | `waveform` |
| `settings.waveform.path.ecg` | 设置 · 错误日志、诊断日志 | `waveform.path.ecg` |
| `settings.wifi` | 设置 · Wi-Fi 与有线网络 | `wifi` |
| `settings.exclamationmark.bubble.fill` | 设置 · 问题反馈 | `exclamationmark.bubble.fill` |
| `settings.gauge.with.dots.needle.100percent` | 设置 · 强制 120Hz | `gauge.with.dots.needle.100percent` |
| `settings.gearshape.2.fill` | 设置 · 设置导入与导出 | `gearshape.2.fill` |
| `settings.link` | 设置 · 打开链接 | `link` |
| `settings.person.2.badge.gearshape.fill` | 设置 · 账号用途 | `person.2.badge.gearshape.fill` |
| `settings.person.badge.key.fill` | 设置 · 登录信息导入与导出 | `person.badge.key.fill` |
| `settings.plus` | 设置 · 添加账号 | `plus` |
| `settings.sidebar.left` | 设置 · 改用侧边栏 | `sidebar.left` |

### 校验规则

- ZIP 不超过 30 MiB，解包后的文件合计也不超过 30 MiB。最多 256 项，目录项也计数。清单不超过 128 KiB，单份资源不超过 8 MiB。
- 根目录只放 UTF-8 的 `theme.json` 与可选的 `assets/`。资源文件直接放在 assets 下，路径总长不超过 128 个 ASCII 字节。文件名以字母或数字开头，其余可用字母、数字、点、下划线、短横线和 @，扩展名为小写 png 或 pdf（`videos` 引用的文件为小写 mp4）。引用需要匹配大小写。禁止符号链接、绝对路径、路径穿越、嵌套目录和大小写重名。所有资源都必须被引用，多处可共用一个文件。
- 清单键区分大小写。必填字段、对象、布尔、字符串和颜色按上表校验。`layout` 只接受上表的键和取值（`largeScreens` 需要 1.0.72 及以上）。反向域名每段以小写英文字母开头，后续允许数字和短横线。字段不接受 null。图标键由字母、数字和分隔符点、短横线、下划线组成，最长 100 字节。允许自定义键，客户端只展示接入过的键。
- 只接受可解码的单帧 PNG 或未加密的单页 PDF。最长边 4096 像素，单图至多 4194304 像素。用作图标时最长边 512。按实际解码位图计，单张上限 16 MiB，合计 64 MiB，新版帧条另受上述 8 MiB 合计预算。整包图片总计最多 16777216 像素，共用资源只计一次。导入前校验文件 CRC、解压长度、引用关系和图片内容；视频按「视频背景」一节的要求逐项检查。
- 空包、非主题 ZIP、缺图、未引用文件、`.DS_Store` 和 `__MACOSX` 都会被拒绝。请直接分享原包，或用上面的命令重新打包。

## 自己先校验一遍

上传前可以用 [`scripts/validate_pack.py`](../scripts/validate_pack.py) 检查主题包，规则和轻哩导入时的一致，只用 Python 3 标准库：

```sh
python3 -I scripts/validate_pack.py 我的主题.lilitetheme
```

退出码 0 表示轻哩能导入。「错误」必须修，「提醒」是对比度、尺寸这类观感问题。想让 AI 帮你画，见 [`skill/`](../skill/)。
