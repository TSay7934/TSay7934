# TSay7934 的终端主页

## 发布到 GitHub

1. 登录 TSay7934，[创建公开仓库 TSay7934](https://github.com/new?name=TSay7934&visibility=public)。如果同名仓库已存在，先保留原来的内容再合并。
2. 解压项目，将 **README.md 所在目录里的全部内容** 放进仓库根目录。包括隐藏的 `.github/workflows/profile.yml`。不要直接上传 ZIP，也不要额外套一层目录。
3. 推送到默认分支。第一次提交已经带了渲染好的 SVG，主页可以立即显示。到 Actions → Render profile 查看更新记录，也可点 Run workflow 手动刷新。若网页上传遗漏隐藏目录，可以在 GitHub 的 Add file → Create new file 输入完整路径 `.github/workflows/profile.yml`，粘贴包中对应文件后提交。
4. 查看 [GitHub 主页](https://github.com/TSay7934)。如果提示 Actions 无权推送，请检查仓库是否允许工作流写入内容、默认分支是否禁止直接提交。不要把个人令牌写入配置文件。

工作流在修改配置、图片、生成脚本、工作流或依赖后运行，也在每天 UTC 02:23 和 14:23 定时刷新。生成结果保存在默认分支，文件内容不变就不提交。刷新失败时仍保留上一次的图片。工作流更新生成的图片、数据和 README.md 内 `<!-- terminal:start -->` 到 `<!-- terminal:end -->` 的内容。手写段落放在标记之外即可保留。

## 改一份 profile.toml

- **[profile]** 的 rows 每行由图标、名称、内容组成。编辑第三项即可，例如 `["code", "Editor", "Neovim"]`。内容为空的行会隐藏，顺序可调。可用图标有 stack、user、calendar、repo、box、cpu、terminal、code、star、pin、snake、branch、file、chevron。
- **公开资料占位符** 包括 `{login}` 用户名、`{name}` 昵称、`{bio}` 签名、`{joined}` 注册日期、`{repos}` 公开仓库数、`{followers}`、`{following}`、`{stack}` 技术栈、`{projects}` 有序公开项目列表、`{theme}` 主题名。旧占位符 `{project}` 仍可显示首个项目。
- **[theme]** 设置背景、描边、前景、强调色、贡献等级和月相。颜色用六位 HEX。将 animation 改为 false 可关闭全部动画。系统减少动态效果的偏好也有静态样式。
- **[fonts]** 的 latin 为 Consolas、Hack，chinese 为 Noto Sans SC。对齐的 fastfetch 字段与底部状态栏使用 mono，英文仍优先 Consolas、Hack，中文依次尝试 Maple Mono Normal NF CN、Noto Mono SC、Noto Sans Mono CJK SC。SVG 使用查看者本机的字体，不包含字体文件，缺少指定字体时会回退。
- **[typing]** 的 `lines = ["{bio}", "Hello, world."]` 让两句话循环出现。留空数组可隐藏。中文、英文均可，短句更适合手机，太长会在末尾加省略号。cursor 支持 vintage（复古下半块）、block（整块）和 bar（竖线）。
- **[snake]** 的 length 控制蛇身长度，steps_per_second 控制每秒移动的格数。每一列对应一个星期。默认 order = "count" 按每日实际次数从低到高吃，同一档内就近寻路。改成 "level" 可按四个亮度等级排序。经过未解锁的活跃日时该格保持点亮，吃过的格子在下轮恢复。
- **[languages]** 按语言汇总本人仓库的字节数，默认包含已授权的私密仓库，排除 Fork 和同名主页仓库。只保存合并占比，语言超过 limit 时将最后一栏留给 Other。ignore 可排除语言。exclude 是仓库名列表，配置文件会随仓库发布，请不要填入保密名称。fastfetch 的 Repos 始终是公开仓库数。

## 自定义 Stack 和 Nerd Fonts

Stack 按你设定的顺序展示语言、框架、工具等。它与 Most Used Languages 的代码量统计互相独立。在现有 `[profile]` 下修改下面的数组。每个元素可单独换图标，超过行宽会自动换行。写 `stack = []` 可隐藏整行。

```toml
stack = [
  { name = "C++",    icon = "nf-seti-cpp" },
  { name = "ROS 2",  icon = "local-ros2" },
  { name = "Python", icon = "nf-dev-python" },
]
```

C++ 默认使用 `nf-seti-cpp`，可切换为六边形图标 `nf-custom-cpp`。ROS 2 的 `local-ros2` 是项目内绘制的九点加数字 2 标志，参考 JaehyunShim 的 VS Code ROS2 扩展。

可从 [Nerd Fonts 图标表](https://www.nerdfonts.com/cheat-sheet) 复制名称、图标字符或编码，例如 ROS 可用 `nf-dev-ros`、`dev-ros` 或 `U+E893`，也可以换成机器人 `nf-md-robot`。只填名称也能使用，例如 `stack = ["C++", "ROS 2", "Python"]`。找不到对应的 Devicon 时用通用代码图标。手动填写的图标名无效时构建会提示修改，不会发布错误图片。

图标目录 data/nerd-icons.json.gz 由 [Nerd Fonts 3.5.1](https://github.com/ryanoasis/nerd-fonts/tree/v3.5.1) 的 SymbolsNerdFont-Regular.ttf 与 glyphnames.json 转为矢量轮廓。详见 [授权说明](data/NERD-FONTS-LICENSE.txt)。正常构建会在 SVG 内直接绘制选中的图标，无需安装字体或联网。更新图标库时可另装 fonttools 后运行 `python scripts/make_icons.py SymbolsNerdFont-Regular.ttf glyphnames.json`。

## 选择 fastfetch 的 Projects

在 `profile.toml` 现有的 `[profile]` 下修改 `projects`，保留 rows 中的 `["box", "Projects", "{projects}"]`。快照只收录本人公开的非 Fork 项目，排除同名主页仓库。

- `projects = []` 或省略该项时，按 GitHub 的 `pushed_at` 从新到旧取前三个。时间相同按仓库名排序，没有推送时间的排在最后。
- `projects = ["KReader-releases", "second-repo", "third-repo"]` 按数组顺序展示，使用仓库短名称。只填一个就只显示一个，不额外补位。
- 大小写不敏感，忽略重复、无效或非公开的项目，最多取前三个有效项，不显示编号。没有可用项目时隐藏整行。配置文件会随仓库发布，请只填写公开名称。

GitHub 中每个项目独占一行，点击带箭头的项目名或所在横行即可进入对应仓库。完整 SVG 用作本地预览，README 使用 assets/readme 下的图片分段及 HTML 链接。

本地重绘使用最近一次公开快照。新建项目或修改仓库可见性后，请先运行 `python scripts/build.py --refresh` 或触发 Actions 更新列表。

## 私密仓库语言统计

语言图中的数字是所有入选仓库的合计占比。工作流读取公开资料和贡献日历时会保留上一次已授权的语言快照。若日后将主页仓库改为公开，这些占比和历史快照也会随之公开。

- 只更新合并语言统计时，先在当前进程提供仅允许读取目标仓库语言信息的 GitHub 令牌 PROFILE_LANG_TOKEN，再运行 `python scripts/build.py --refresh-languages`。本地运行后提交 data/public.json 和两张 SVG。不要将令牌保存在仓库文件中。
- 如果希望工作流也能定期刷新合并占比，可在该仓库的 Settings → Secrets and variables → Actions 中单独配置 PROFILE_LANG_TOKEN。默认 GITHUB_TOKEN 只能访问当前私密仓库。未设置单独令牌时将沿用已保存的比例。只授权部分私密仓库时，合并范围会相应缩小。
- 要恢复仅统计公开仓库，将 include_private 改为 false 并用 --refresh 更新。这个操作不会清除已提交的历史版本。

## 更换字标或头像

默认 `source = "github"` 使用 GitHub 公开头像。要使用自己的图片，把图片放进 images/，在现有的 [art] 下改这几项，不要重复添加分组。

```toml
source = "images/me.png"
mode = "pixel"
pixel_width = 64
```

| 模式 | 适用场景 | 调整方式 |
| --- | --- | --- |
| braille | 点阵字标、人像 | columns 越大，点越细。dither 设为 "on" 保留照片层次 |
| pixel | 方块像素画 | pixel_width 越小，方块越大 |
| original | 直接显示原图 | trim 设为 false 可保留四周留白 |

支持 PNG、JPG、WebP，图片不要超过 3200 万像素。白底黑字可以启用 invert。orbit 控制星轨。optical_center 默认根据点阵或像素的亮度重心自动校准。若需要手动微调，可修改 offset_x 和 offset_y，正值向右、向下移动字标，轨道不动。自选图片在公开仓库中可见，提交前请检查原图及元数据。

## 在本机生成

在仓库根目录用 Python 3.11 或更新版本运行。建议用虚拟环境。

```sh
python -m pip install -r requirements.txt
python scripts/build.py
```

默认只读取 data/ 中的公开快照，断网也能重画。用浏览器打开 assets/profile.svg 或 assets/mobile.svg 查看动画。assets/braille.txt 是同时导出的 UTF-8 盲文点阵文本，可用于本地 fastfetch。

更新账号、仓库过滤条件或公开数据时运行：

```sh
python scripts/build.py --refresh
```

本机匿名请求有 GitHub 配额限制。遇到限流可以等待配额恢复，或在仓库 Actions 中手动运行。Actions 使用 GitHub 自动提供的令牌，不需要额外服务或单独的输出分支。贡献图优先读取 GitHub GraphQL 的贡献日历；无令牌时从公开贡献页面读取日期、次数和等级。合并语言比例由 GitHub GraphQL 的语言字节数计算。仅公开模式使用 [GitHub REST API](https://docs.github.com/en/rest/repos/repos#list-repository-languages)。

桌面与手机共用同一份配置。README 使用 picture 切换两张本地 SVG，断点为 600px。图标由 SVG 路径绘制，正文使用系统字体回退，访客无需安装 Nerd Fonts。
