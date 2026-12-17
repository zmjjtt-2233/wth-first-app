# 个人首页 App

一个只在本机运行的桌面浏览器应用：把今天的课、天气与出行建议、未完成任务倒计时、重要日子和本机数据管理放在同一个首页里。不需要登录、云同步、部署，也没有手机端。

- 需求文档：[PRD.md](PRD.md)
- 验收记录：[docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)
- smartcourse 导入协议说明：[docs/smartcourse-protocol.md](docs/smartcourse-protocol.md)
- 源码导读与每个文件的逐行说明：[docs/CODE_GUIDE.md](docs/CODE_GUIDE.md)
- 公开仓库：<https://github.com/zmjjtt-2233/wth-first-app>

## 启动

### 方式一：双击 `start.cmd`

`start.cmd` 会按顺序尝试 `D:\python\python.exe`、`py -3`、`python`，启动后自动打开默认浏览器。窗口不要关闭；关闭窗口或按 `Ctrl+C` 即停止服务。

### 方式二：命令行

```powershell
cd C:\Users\27987\Downloads\personal-home
D:\python\python.exe -X utf8 server\app.py --open
```

默认地址是 `http://127.0.0.1:8765/`。如果 8765 被占用，程序会从 8765 起自动尝试后面的端口，并以控制台打印的地址为准。

- 只需要 Python 3 标准库，不需要 Node.js、npm 或额外 pip 包。
- 服务只监听 `127.0.0.1`，不对外网开放。
- 停止服务用 `Ctrl+C`；如果浏览器已打开，刷新页面即可重新加载本机数据。

## 页面与功能

| 导航项 | 用途 |
| --- | --- |
| 首页总览 | 顶部「本机壁纸」栏展示本机壁纸库并可点击切换；今天有课时主卡显示今日课程；今天无课时主卡显示未完成任务（可直接勾选完成）；右侧固定四张摘要卡：天气、任务、课程、重要日子 |
| 今日课程 | 按日期查看、按周查看；手动新增/编辑/删除课程；从 smartcourse 导入课表；通过照片识别导入课表 |
| 天气与出行 | 当前天气、体感、湿度、风力、降水概率、2–4 条出行建议、未来 3 天；手动刷新与按间隔自动刷新 |
| 任务倒计时 | 已逾期 / 今天 / 未来 / 已完成分组；倒计时、24 小时内提醒、紧急标记；完成与撤销 |
| 重要日子 | 最近一件倒计时主卡；生日/纪念日/考试/节日/其他；支持公历和农历生日（农历自动计算下一次公历日期）；每年重复、置顶、提前提醒；已过条目折叠 |
| 数据与设置 | 城市、主题、壁纸、天气刷新间隔、Wallpaper Engine 入口、备份导出/恢复、清空全部数据 |

## 数据文件

所有数据保存在：

```text
C:\Users\27987\Downloads\personal-home\data\app-data.json
```

写入采用“临时文件 + 替换”的原子写入方式。刷新页面、关闭浏览器或重启电脑后，数据仍然在该文件中；不依赖登录或云同步。

### 备份与恢复

在「数据与设置」中：

1. 点击「导出备份」下载 JSON 文件。
2. 点击「从备份恢复」选择文件，确认后恢复。
3. 恢复文件会经过严格结构校验；文件损坏、字段不符时显示错误，现有数据不变。
4. 恢复成功后会清空天气缓存，避免旧天气数据与新数据混用。
5. 「清空所有数据」需要二次确认，确认后课程、任务、重要日子为空，设置恢复默认，天气缓存清除，已导出的备份文件不会被删除。

备份包含 `schemaVersion`、`exportedAt`、`meta`、`settings`、`courses`、`tasks`、`importantDays`，不包含天气缓存、smartcourse 学号/密码/验证码或 Cookie。本仓库附带的验收产物为 `data/personal-home-backup-20261216-124228.json`。

## 天气

- 使用 Open-Meteo 的地理编码接口与预报接口，不需要 API Key。
- 城市由用户在「数据与设置」中手动填写；不自动定位。
- 刷新超时 10 秒。刷新失败时保留上一次缓存，并在天气页提示“可能不是最新”，提供重试按钮。
- 刷新间隔支持“仅手动刷新 / 15 / 30 / 60 分钟”，默认 30 分钟；自动刷新只在应用页面打开期间由前端触发，关闭页面后不会在后台请求。
- 断网时天气可能失败，但今日课程、任务、重要日子和首页其余部分仍可正常查看与编辑。

## Wallpaper Engine 壁纸

应用只读取本机已有的 Wallpaper Engine 壁纸库，不下载、不修改壁纸文件：

- `D:\Steam\steamapps\workshop\content\431960`
- `D:\Steam\steamapps\common\wallpaper_engine\projects\defaultprojects`
- `D:\Steam\steamapps\common\wallpaper_engine\projects\myprojects`

也可以在设置中手动填写壁纸库目录。读取逻辑会跳过不支持的类型，按标题去重，并在壁纸文件读取时校验路径属于已配置的库目录（拒绝 `..` 与库外路径）。

首页总览顶部提供「本机壁纸」横向壁纸栏：列出本机壁纸库中的全部项目及缩略图，点击即可立即切换页面背景并保存；当前使用的壁纸会高亮并标注「当前」；可用左右箭头横向滚动，点击「默认背景」恢复默认外观，「管理壁纸」可跳转到完整设置页。壁纸库读取失败或为空时，壁纸栏会显示提示和设置入口，不影响首页其它模块。界面主面板、卡片、侧栏、顶栏与弹窗均使用半透明玻璃背景，壁纸可从各层透出，浅色/深色主题下文字保持可读。

- 视频类（`video`）：在页面背景中静音循环播放。
- 网页类（`web`）：将工程中的 HTML 入口嵌入页面背景（通过 `/api/wallpaper-web/...` 提供工程内静态资源，带路径白名单校验）；无法在浏览器中正常渲染的网页壁纸会自动显示其 `preview` 预览图作为兜底。
- 场景类（`scene`）：浏览器中显示预览图并标注“浏览器中仅预览”，不加载场景渲染引擎。
- 「打开 Wallpaper Engine」优先通过 `steam://rungameid/431960` 启动，失败时尝试 `wallpaper64.exe` / `wallpaper32.exe`；启动失败会给出可见提示。

## smartcourse 导入（仅读取课表）

导入入口在「今日课程」页。弹窗分两步：

1. 输入学号、密码、验证码（验证码图片可点击刷新），提交后通过 HUST 统一身份认证登录；
2. 显示识别到的课程门数与上课时间条数、可滚动预览，并选择：
   - **合并（跳过重复）**：保留现有课程，重复的 `name + weekday + start + end` 不重复添加；
   - **覆盖现有**：用导入结果替换全部课程（包括手动添加的课程，界面会说明）。

导入成功后课程带「导入」来源标记，可继续手动编辑/删除；关闭、取消或超时会清理内存会话。密码与验证码只在当次内存会话中使用，不写入本机数据文件、备份或日志。该功能只读取课表，不提交作业、不代替学生完成课程任务。

> 真实账号的手动登录验收需要用户在本机输入一次学号/密码/验证码（不由代码保存），因此未在自动验收中执行；开发计划中该项保留为人工验收项。当前课表接口依赖 `kb.chaoxing.com` 的课表数据，若学校侧要求额外会话或接口变更，弹窗会给出失败原因，课程仍可手动添加。

## 照片识别导入课表

入口在「今日课程」页的「照片识别导入」按钮（空状态页也提供入口）。

1. 选择一张课表照片或截图（JPG / PNG / BMP / WebP，单张不超过 8MB）。照片只在当前请求中读取，不写入数据文件、备份或日志。
2. 使用 Windows 自带中文 OCR（`zh-Hans-CN`，通过 `server/ocr_timetable.ps1`）识别文字，再由 `server/photo_schedule.py` 解析出课程名、星期、开始/结束时间、地点与教师。
3. 进入预览步骤：顶部显示识别出的文字（可修改后「重新解析文本」），下方逐条列出课程字段，可修改、移除或添加一行；支持重新选择照片。
4. 选择「合并（保留现有课程，跳过同名同时间段的重复课程）」或「覆盖（用本次结果替换全部现有课程）」后确认导入，课程来源标记为「导入」，后续可继续编辑或删除。

识别或解析失败时显示原因并可重试；没有识别到课程时也可修改文字重新解析。OCR 依赖 Windows 英文之外的“中文（简体）”语言/OCR 组件；若系统未安装，接口会返回明确的不可用提示，课程仍可手动添加。

## 测试

在项目目录执行：

```powershell
D:\python\python.exe -X utf8 -m unittest discover -s tests -v
```

当前全部用例（118 项）应显示 `OK`。前端 JavaScript 语法检查（开发环境有 Node.js 时可做）：

```powershell
$node = 'E:\dsh\resources\runtime\primary-runtime\dependencies\node\bin\node.exe'
# 将 public/js 下 .js 复制为 .mjs 后逐个执行：
# & $node --check <file.mjs>
```

说明：测试使用的临时目录统一由 `tests/tmp_utils.py` 建在项目 `tests/_tmp/` 下；Windows 上 `tempfile.mkdtemp()` 生成的目录可能带受限 ACL，不要改回系统临时目录。极少数早期遗留的 `tests/_tmp/case-*` 目录因 ACL 限制无法删除，不影响运行，可手动清理。

## 目录结构

```text
personal-home/
├─ server/
│  ├─ app.py              # 本地 HTTP 服务与静态资源
│  ├─ api.py              # /api/* 路由与统一响应
│  ├─ store.py            # app-data.json 原子读写
│  ├─ validators.py       # 数据校验与备份校验
│  ├─ weather.py          # Open-Meteo 与出行建议
│  ├─ wallpapers.py       # Wallpaper Engine 库扫描/文件读取/网页资源/启动
│  ├─ smartcourse.py      # CAS 登录、验证码、课表解析与会话
│  ├─ photo_schedule.py   # 课表照片 OCR 与文本解析
│  └─ ocr_timetable.ps1   # Windows OCR 调用脚本

├─ public/
│  ├─ index.html
│  ├─ css/app.css
│  └─ js/                 # main / router / api / date-utils / ui / pages
├─ data/
│  ├─ app-data.json       # 本机数据文件（当前为干净初始状态）
│  └─ personal-home-backup-20261216-124228.json
├─ docs/
│  ├─ smartcourse-protocol.md
│  ├─ ACCEPTANCE.md
│  ├─ CODE_GUIDE.md       # 应用说明、文件作用和开发方式
│  ├─ code-guide/         # 每个源文件的逐行中文说明
│  └─ acceptance-shots/   # 真实浏览器截图与交互验收结果
├─ tests/                 # Python unittest 测试与脱敏 fixture
├─ PRD.md
├─ README.md
└─ start.cmd
```
