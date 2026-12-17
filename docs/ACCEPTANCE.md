# 验收记录

- 日期：2026-12-15 至 2026-12-16
- 应用：`C:\Users\27987\Downloads\personal-home`
- 环境：Windows，Python 3.14（`D:\python\python.exe`），Microsoft Edge 无头模式（真实 Chromium 渲染），本机 HTTP 服务 `127.0.0.1`
- 依据：[PRD.md](../PRD.md) 第 9 章、[DEVELOPMENT_PLAN.md](../DEVELOPMENT_PLAN.md) P8

## 1. 自动化测试

命令：

```powershell
cd C:\Users\27987\Downloads\personal-home
D:\python\python.exe -X utf8 -m unittest discover -s tests -v
```

结果：`Ran 118 tests in 5.712s` / `OK`。覆盖存储、校验、任务、重要日子（含农历）、课程、天气、设置、壁纸（含网页工程资源与首页壁纸栏接线）、备份恢复、清空、smartcourse 解析与会话、照片识别解析/OCR/导入、前端外壳接线等。

前端 JavaScript 语法检查：13 个 `.js` 文件经 Node `--check` 全部通过。

## 2. 真实浏览器验收

### 2.1 页面与交互（`docs/acceptance-shots/e2e-results.json`）

用同源 iframe 驱动真实页面，19 项检查全部为 `true`：

- 应用加载与页面切换；
- 课程新增弹窗、必填校验（“请填写课程名”）、ESC 关闭；
- 任务新增、删除确认、取消删除保留任务、确认删除；
- 设置页清空确认、取消清空保留数据；
- Wallpaper Engine 壁纸选择器打开、读到真实壁纸（首次 P8 验收时为 29 个，后续库中新增 1 个场景壁纸，v1.1 复扫为 30 个）、关闭；
- 主题切换为深色成功。

### 2.2 断网/天气接口失败（`docs/acceptance-shots/fail-e2e-results.json`）

用一个失败的天气 fetcher 启动同一套真实服务与前端（模拟接口失败），7 项检查全部为 `true`：

- 天气页刷新失败后显示“天气刷新失败，当前显示上次缓存，可能不是最新。”并提供重试；
- 缓存天气仍显示；
- 任务、课程、重要日子和首页仍可正常显示。

### 2.3 页面截图

截图位于 `docs/acceptance-shots/`，包括：

- `home-1366-no-course.png`：跨天后的首页状态 B（今天无课，主卡显示逾期任务）；
- `home-1920-course.png`：1366×768 与 1920×1080 下的首页状态 A（今天有课，四张摘要卡）；
- `home-video-wallpaper.png`：从本机 Wallpaper Engine 库选择的视频壁纸实际渲染在页面背景；
- `courses-1366.png`、`weather-1366-dark.png`、`tasks-1366.png`、`days-1366.png`、`settings-1366.png`、`settings-1920.png`。

已人工目检：两个桌面尺寸下侧栏固定、主区无横向溢出；弹窗与按钮无遮挡；深色主题变量生效。

### 2.4 跨天与系统时间

2026-12-15 23:59 至 2026-12-16 00:00 期间页面保持打开，首页从“今天有课/重要日子当天提示”自动变为“今天无课/任务已逾期/重要日子已过”，验证了跨天重算（AC-30）。

### 2.5 真实天气

在设置城市后调用真实 Open-Meteo 接口，成功返回当前天气、3 天预报与 2–4 条建议；修复了 WMO 85/86 阵雪映射和“daily 高降水也触发带伞建议”，已重新用真实接口与截图确认。

### 2.6 农历生日（v1.1）

用隔离的临时数据文件启动同一套服务，在真实 Edge 中完成以下验证：

- 农历 2026-12-16（农历十一月八）的生日显示为“就是今天”，主卡与列表都显示“农历十一月初八”；
- 农历十二月廿三在 2026-12-16 显示下一次公历 2027-01-30（还有 45 天），跨年计算正确；
- 打开「新建重要日子」弹窗并切换为“农历”：公历日期字段隐藏，出现农历月/日下拉、闰月复选框和“下次公历：2027年1月30日（还有 45 天）”预览；每年重复自动勾选并禁用；
- 点击保存后通过真实 API 写入成功，数据包含 `calendar:"lunar"`、`lunarMonth:12`、`lunarDay:23`、`lunarLeapMonth:false`、`repeatYearly:true` 和计算出的 `date:"2027-01-30"`；
- 截图：`docs/acceptance-shots/lunar-days.png`、`lunar-form.png`、`lunar-after-save.png`。

日期函数另用 Node 校验：2025-07-25 为闰六月初一；农历十二月廿三在 2026-12-16 的下一次公历为 2027-01-30；闰六月初一在无对应闰月的年份回退到普通六月初一；正月初三十在月小时回退到廿九。农历计算使用浏览器内置 `Intl` 中国农历，不引入第三方库。

### 2.7 照片识别导入课表（v1.2）

用隔离的临时数据文件启动服务，在真实 Edge 中完成：

- 准备 5 行课表的测试图片，Windows 中文 OCR 识别出 5 行文字；
- 点击课程页「照片识别导入」按钮，弹窗进入预览步骤，显示“识别到 5 条上课时间，5 门课程”与 5 行可编辑字段（星期、起止时间、课程名、地点、教师）；
- 点击确认导入，toast 为“导入完成：本次新增 5 条，跳过 0 条，当前共 5 条。”；随后 `GET /api/state` 返回 5 门课，`source` 均为 `"import"`；
- 截图：`docs/acceptance-shots/photo-import-e2e.png`；
- 自动化测试 `tests/test_photo_schedule.py` 覆盖文本归一化、节次时间、重复课程、空文本/非图片/图片过大、合并/覆盖、无课程识别等；`tests/test_shell.py` 覆盖前端按钮和导入弹窗接线。

### 2.8 Wallpaper Engine 网页壁纸（v1.2）

- 真实扫描本机 Wallpaper Engine 库，共 30 个可用壁纸：26 个场景、2 个视频、2 个网页（`CORSAIR Collection`、`Corsair-O-Tron`）；网页工程均定位到其 `index.html`。
- 应用 `Corsair-O-Tron`：`/api/wallpaper-web/<base64url(工程路径)>/index.html` 返回 200，页面背景出现其 HTML 动画（截图 `docs/acceptance-shots/web-wallpaper-tron.png`）。
- 应用 `CORSAIR Collection`：其 Angular 工程没有空路径默认路由，在普通浏览器中直接打开根路径为空白；页面已回退显示该工程 `preview.gif` 预览图（截图 `docs/acceptance-shots/web-wallpaper-fallback.png`），不会出现透明/白屏背景。
- 服务端对网页工程做目录白名单与路径穿越校验，`tests/test_wallpapers.py` 覆盖 `web_project`、`resolve_web_asset`、`/api/wallpaper-web` 的 200、缺失、越界与 HTML base 注入。

### 2.9 首页本机壁纸栏（v1.3）

用隔离数据文件（`tests/_tmp/homebar/app-data.json`）与端口 8798 的真实服务，在真实 Edge（1366×768 无头页面，另用 CDP 端口 9227 验证交互）中完成：

- 首页在重要日子提示条下方、主卡上方显示「本机壁纸」栏，读取本机 Wallpaper Engine 壁纸库共 30 个壁纸，提示「共 30 个本机壁纸，点击即可切换背景」；截图 `docs/acceptance-shots/home-wallpaper-bar.png`。
- 通过 CDP 点击首个壁纸项（标题 `[若叶睦]清夏 - It's MyGO!!!!!/AveMujica`）后，背景层 class 变为 `wallpaper-layer has-wallpaper`，出现 toast「壁纸已应用」；`GET /api/state` 返回 `settings.wallpaper` 已保存 `type:"scene"`、`projectPath:"D:\\steam\\steamapps\\workshop\\content\\431960\\3558034522"`、对应 `previewPath`。
- 重新加载页面后，该项按钮仍带 `active` 并显示「当前」，背景层仍为 `wallpaper-layer has-wallpaper`；截图 `docs/acceptance-shots/home-wallpaper-bar-active.png`。
- 点击「默认背景」后，active 壁纸项为 0、背景层恢复 `wallpaper-layer`、toast 为「已恢复默认背景」。
- 验证结果记录在 `docs/acceptance-shots/home-wallpaper-bar-results.json`；壁纸栏存在时首页主卡与四张摘要卡仍正常渲染，没有阻断其它模块。

### 2.10 透明玻璃面板（v1.4）

用隔离数据文件（`tests/_tmp/glass/app-data.json`）与端口 8799 的真实服务，应用本机壁纸 `Cyberpunk: Edgerunner-Lucy[4K]`，在真实 Edge（1366×768 无头页面）中分别以浅色、深色主题截图验证：

- 壁纸可从主面板、壁纸栏、主卡、摘要卡、侧栏与顶栏透出；面板带背景模糊，仍保持层级与文字可读。
- 浅色主题使用半透明白色罩层与深色文字，深色主题使用深色罩层与浅色文字；截图 `docs/acceptance-shots/home-glass-light.png`、`docs/acceptance-shots/home-glass-dark.png`。
- 实现位于 `public/css/app.css`：`--panel`、`--panel-solid`、`--panel-soft`、`--input-bg` 与各柔色背景使用带透明度的 `rgba`；顶栏、侧栏、主视图、卡片、列表、弹窗与壁纸栏等增加 `backdrop-filter: blur(16px) saturate(115%)`；浅色主题的壁纸罩层改为半透明白色。
- `tests/test_shell.py` 的首页壁纸栏接线测试新增面板透明变量与 `backdrop-filter` 断言；全量 118 项测试通过。

## 3. 验收标准逐条记录

| 编号 | 验收内容摘要 | 结果 | 证据 |
| --- | --- | --- | --- |
| AC-01 | 首次进入首页；六个导航项；切换与高亮 | 通过 | `tests/test_shell.py`、E2E 页面检查、截图 |
| AC-02 | 顶栏应用名、本地日期时间；壁纸/默认背景 | 通过 | 截图（含 `home-video-wallpaper.png`）；`date-utils` 测试 |
| AC-03 | 今天有课主卡显示课程；无课主卡变为未完成任务 | 通过 | `tests/test_courses.py`、`home-1366-no-course.png`、`home-1920-course.png` |
| AC-04 | 首页四张摘要卡始终存在且与模块一致 | 通过 | 首页截图、`public/js/pages/home.js`、`test_shell` |
| AC-05 | 今天的重要日子在首页顶部提示；改期或删除后消失 | 通过 | `home-1920-course.png`（当天提示）；跨天后截图无提示 |
| AC-06 | 首页任务主卡勾选完成并同步任务模块 | 通过 | 任务 API/存储测试、`test_shell` 接线；界面复选框与 `complete` 路由实现 |
| AC-07 | 手动新增课程校验、字段保留、视图/首页同步 | 通过 | E2E“课程表单必填校验”、`test_courses`、课程截图 |
| AC-08 | 编辑、删除课程同步并需确认 | 通过 | `test_courses`、`test_shell` 接线、课程页按钮（E2E 确认对话框用于任务/清空） |
| AC-09 | smartcourse 两步导入、门数/条数预览、覆盖/合并、来源标记 | 自动测试通过（假会话） | `tests/test_course_import.py` 用脱敏 fixture 与假会话验证解析/合并/覆盖/来源；真实账号见第 4 节 |
| AC-10 | 密码错/验证码错/未识别给出原因并可重试；不预填密码 | 自动测试通过（假会话） | `test_course_import.py` 错误映射与会话清理；`test_shell` 导入弹窗接线 |
| AC-11 | 数据文件与备份不含密码/验证码 | 通过 | `test_backup`；对 `data/app-data.json` 与最终备份扫描 password/captcha/cookie/学号/密码 均为 0 |
| AC-12 | 未设城市提示；设置城市后展示完整天气与建议 | 通过 | `test_weather`、真实 Open-Meteo 刷新、`weather-1366-dark.png` |
| AC-13 | 手动刷新更新时间；刷新间隔设置与自动刷新 | 通过（手动刷新实测） | 真实刷新响应、设置页截图；自动刷新对应 `ctx.onTick` 与刷新间隔校验测试，未做 15 分钟长时观察 |
| AC-14 | 天气失败时有缓存显示缓存并提示重试；无缓存显示失败 | 通过 | `test_weather` 失败保留缓存、`fail-e2e-results.json`（有缓存路径） |
| AC-15 | 天气失败时其余模块和首页仍可用 | 通过 | `fail-e2e-results.json` 中任务/课程/重要日子/首页检查 |
| AC-16 | 任务新增/编辑/删除/确认/校验 | 通过 | `tests/test_tasks.py`、E2E 任务新增与删除确认 |
| AC-17 | 已逾期/今天/未来分组、顺序与倒计时 | 通过 | `tests/test_tasks.py`、任务截图、`date-utils` 测试 |
| AC-18 | 24 小时内高亮；完成后折叠并可撤销；刷新保持 | 通过 | `tests/test_tasks.py`、`tasks-1366.png`（24 小时内徽章） |
| AC-19 | 重要日子新增/编辑/删除；过去日期折叠；一次性计算 | 通过 | `tests/test_important_days.py`、`importantDays.js`、`days-1366.png` |
| AC-20 | 每年重复显示下次日期/周年数；2 月 29 日非闰年按 2 月 28 日 | 通过 | `test_important_days.py`、`date-utils` 的 `nextOccurrence` 测试与 Node 校验 |
| AC-21 | 置顶置前并出现在主卡；空状态显示提示与新建 | 通过 | `days-1366.png`（置顶主卡）、`test_important_days`、空状态代码 |
| AC-22 | 提前提醒高亮；只有当天才触发首页提示条 | 通过 | `importantDays.js` 的 `remindDays` 条件、`test_important_days`、AC-05 截图 |
| AC-23 | 城市/主题/刷新间隔/壁纸刷新后保持 | 通过 | E2E 深色主题切换、`settings-1366.png`/`weather-1366-dark.png`、持久化测试 |
| AC-24 | 壁纸选择器列出/搜索/应用；视频循环；场景标注仅预览；无效目录提示 | 通过（真实库核对） | 真实库扫描 30 个壁纸（26 scene/2 web/2 video）、E2E 选择器、`home-video-wallpaper.png`、`test_wallpapers` 的扫描/无效路径/类型测试；网页壁纸验证见 2.8 |
| AC-32 | 照片识别导入课表：格式/大小校验、OCR 预览、可编辑行、重新解析、合并/覆盖、来源 import、不落盘照片文本 | 通过 | `tests/test_photo_schedule.py`、`test_shell.py` 按钮/弹窗接线、真实 Edge 端到端 5 门课导入、`photo-import-e2e.png` |
| AC-33 | 网页壁纸嵌入工程 HTML、资源受限加载、无法渲染时显示 preview 兜底、越界文件拒绝 | 通过 | `tests/test_wallpapers.py`（web_project/资源/越界/Range）、真实 `Corsair-O-Tron` 渲染、`CORSAIR Collection` 预览兜底截图、`web-wallpaper-tron.png` |
| AC-34 | 首页显示本机壁纸栏：列出全部壁纸、点击切换背景、当前高亮、刷新保持、箭头滚动、默认背景、空/错误提示 | 通过 | `public/js/pages/home.js` 壁纸栏接线、`tests/test_shell.py` 118 项测试、真实 Edge 点击/刷新验证（见 2.9）、`home-wallpaper-bar.png`、`home-wallpaper-bar-active.png`、`home-wallpaper-bar-results.json` |
| AC-35 | 半透明玻璃面板，壁纸从主面板、卡片、侧栏、顶栏与弹窗透出；浅色/深色主题可读；未选壁纸时保持默认外观 | 通过 | `public/css/app.css` 透明变量与 `backdrop-filter`、`tests/test_shell.py` 断言、真实 Edge 浅色/深色截图（见 2.10）、`home-glass-light.png`、`home-glass-dark.png` |
| AC-25 | 打开 Wallpaper Engine；失败有可见提示 | 机制测试通过；真实拉起待人工 | `test_wallpapers` 注入 `open_wallpaper_engine` 验证成功与失败提示；真实 `steam://` 拉起会打开桌面应用，未在自动验收中执行 |
| AC-26 | 数据本机持久化；刷新/重开浏览器后仍在 | 通过（本地文件） | 所有数据测试基于 `data/app-data.json`；多次新浏览器进程读取同一文件；重启电脑未实际执行 |
| AC-27 | 导出备份含数据、版本、时间；不含凭据；上次备份时间更新 | 通过 | `test_backup`、最终备份 `data/personal-home-backup-20261216-124228.json`（351 字节，键齐全） |
| AC-28 | 清空后恢复备份；损坏/结构不符不改现有数据 | 通过 | `test_backup` 的恢复与非法备份用例；最终备份经 `validate_backup` 校验 |
| AC-29 | 清空二次确认；恢复默认且系统备份文件保留 | 通过 | E2E 清空确认与取消、`test_backup`、最终数据已清空且备份 JSON 保留 |
| AC-30 | 跨天重算与定时更新 | 通过 | 自然跨天观察（见 2.4）；前端 30 秒 tick 与日期函数测试 |
| AC-31 | 农历生日记录、跨年自动计算、月小/闰月就近规则 | 通过 | `tests/test_important_days.py` 农历创建/切换/校验测试、`test_shell` 接线测试、Node 日期函数校验、`docs/acceptance-shots/lunar-days.png`、`lunar-form.png`、`lunar-after-save.png` |

## 4. 人工验收项与已知边界

1. **smartcourse 真实账号登录**：需要用户在本机输入一次学号/密码/验证码，代码不保存凭据。当前自动测试使用脱敏 fixture 与假会话，覆盖登录成功后的解析、预览、合并/覆盖、取消清理与错误映射；真实登录请按 README 第“smartcourse 导入”节手动执行一次。此前已确认测试阶段课程可手动添加。
2. **真实拉起 Wallpaper Engine**：接口与失败提示已通过注入测试；为避免自动验收主动打开桌面应用，未执行真实 `steam://` 启动。点击设置页按钮即可人工确认。
3. **15 分钟自动天气刷新**：按设置间隔由前端 tick 触发，逻辑已实现并有设置校验测试；未实际等待一个完整 15 分钟周期观察。
4. **重启电脑后的持久化**：数据写入本机 JSON 文件，已用多次新浏览器进程验证；未实际重启电脑。
5. **视频壁纸播放兼容性**：本机 Wallpaper Engine 库中的两个视频均较大（约 794 MB / 863 MB），无头浏览器以较长加载时间验证了实际画面；真实日常使用取决于本机浏览器对视频编码的支持。
6. **农历转换依赖浏览器**：农历月日由 Chromium/Edge 内置 `Intl` 中国农历数据计算，不联网、不依赖第三方库；若未来浏览器不支持该日历，表单会提示改用公历，不会保存无法计算的下一次日期。
7. **照片识别依赖 Windows 中文 OCR**：通过 PowerShell 调用系统 OCR（`zh-Hans-CN`）；若系统未安装中文 OCR 语言组件，会返回可读错误，仍可手动添加课程。识别准确率受照片清晰度、排版影响，预览步骤允许人工修正。
8. **网页壁纸兼容性**：普通网页工程（如 `Corsair-O-Tron`）可直接嵌入；若工程是依赖路由的单页应用且没有空路径默认页（如 `CORSAIR Collection`），浏览器无法还原 Wallpaper Engine 的默认场景，页面会显示其 `preview` 预览图。场景类型仍只显示预览，不加载场景渲染引擎。

## 5. 最终状态

- `data/app-data.json`：保留用户当前在本机录入的数据：4 条任务、10 条重要日子（其中 5 条农历）、城市为武汉、有天气缓存；课程为空，壁纸当前为 `Cyberpunk: Edgerunner-Lucy[4K]`（scene，仅预览）。本次农历生日、照片识别、网页壁纸、首页壁纸栏与透明面板验收均使用 `tests/_tmp` 下的隔离数据文件，没有修改正式数据。
- 验收备份：`data/personal-home-backup-20261216-124228.json`，351 字节，内容为上面的干净初始状态，包含 `schemaVersion`、`exportedAt`、`meta`、`settings`、`courses`、`tasks`、`importantDays`，不含天气缓存与任何凭据。
- 临时服务与测试用浏览器进程已停止；探测脚本、CDP 脚本、验证用照片、截图源目录、临时数据与大部分临时浏览器配置已清理。`tests/_tmp` 中极少数早期因 Windows 文件权限无法删除的空目录，以及 `tests/_edge_cdp` 这个约 50MB 的临时浏览器配置目录（同样被权限限制）保留，均不在应用运行/数据路径内，不影响功能。
- v1.2 照片识别与网页壁纸验证使用 `tests/_tmp/t-561ade41e8fc/` 下的隔离数据文件，未修改正式 `data/app-data.json`；v1.3 首页壁纸栏验证使用 `tests/_tmp/homebar/app-data.json`（已清理），同样未修改正式数据。
- v1.4 透明玻璃面板验证使用 `tests/_tmp/glass/app-data.json`（已清理）与临时端口 8799，未修改正式数据；本次也已清理 `tests/_edge_cdp` 与 `tests/_tmp` 下的历史临时目录。
