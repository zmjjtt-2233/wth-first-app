# 个人首页 App 源码导读

这份文档回答三个问题：这个应用到底做什么、每个文件为什么存在、代码应该怎么读和怎么改。逐行的中文说明放在 [`docs/code-guide/`](code-guide/) 目录中，一个源文件对应一个 Markdown 文件，行号与当前源文件一一对应。

## 一、这个软件是干什么的

这是一个**只在本机运行的个人首页**：打开浏览器访问 `http://127.0.0.1:8765/`，就能看到今天需要关注的信息。它不依赖账号、云同步或外部服务器，数据保存在本机 `data/app-data.json`。

核心功能：

- **首页总览**：顶部本机壁纸栏、最多 3 条今日课程、未完成任务勾选、天气/任务/课程/重要日子四张摘要卡。
- **今日课程**：按周/日期查看课程，手动增删改，支持 smartcourse 登录导入和课表照片 OCR 导入。
- **天气与出行**：按城市调用 Open-Meteo 获取当前天气、未来 3 天和出行建议；支持缓存、失败重试和自动刷新。
- **任务倒计时**：逾期/今天/未来/已完成分组，倒计时、24 小时提醒、紧急标记、完成/撤销。
- **重要日子**：公历或农历生日、纪念日、考试、节日；自动计算下一次日期、周年、置顶和提前提醒。
- **数据与设置**：主题、城市、天气刷新间隔、壁纸库与背景切换、备份导出/恢复、清空数据。
- **本机壁纸**：扫描 Wallpaper Engine 已有库；视频在背景中播放、网页壁纸通过白名单接口嵌入、场景壁纸显示预览图。

应用的技术架构很简单：

```text
浏览器页面（public/）
  → 前端 JS 调用 /api/*（public/js/api.js）
  → 本机 HTTP 服务（server/app.py）
  → 路由分发（server/api.py）
  → 数据校验（server/validators.py）/ 业务模块 / 原子存储（server/store.py）
  → data/app-data.json（本机文件）
```

天气、壁纸、smartcourse 和 OCR 是四个相对独立的服务模块，各自放在 `server/` 的独立文件里，失败时不会拖垮首页其它模块。

## 二、README 和文档分别有什么用

- **README.md**：面向“使用者”和“第一次打开项目的人”。它说明怎么启动、端口、功能、数据位置、备份恢复、天气和壁纸的使用条件、两种课表导入方式、测试命令、目录结构和已知限制。它不参与程序运行，但决定了别人能否独立使用和维护项目。
- **PRD.md**：产品需求文档，记录为什么做、做到什么程度、字段规则和验收标准（AC-01 到 AC-35）。修改功能前应先看这里，避免“改了代码但违背原来的规则”。
- **docs/ACCEPTANCE.md**：验收记录，说明每条验收标准是如何被验证的，包含自动测试结果、浏览器验证、截图和人工未执行项。
- **docs/smartcourse-protocol.md**：记录 smartcourse/CAS 登录与课表接口的字段、RSA 加密、会话、错误映射和脱敏 fixture，方便接口变化时定位要改哪里。
- **docs/acceptance-shots/**：真实验收截图和交互结果 JSON，是验收记录的图像证据。
- **docs/CODE_GUIDE.md**：你现在读的这份源码导读，解释目录、文件、数据流和开发方式。
- **docs/code-guide/**：每个代码文件的逐行说明。表格中的“行号”是源文件的行号（从 1 开始），可以和编辑器里的行号直接对照。

## 三、目录和每个文件的作用

### 根目录

| 路径 | 作用 | 逐行说明 |
| --- | --- | --- |
| `start.cmd` | Windows 双击启动脚本：切换 UTF-8、按顺序寻找 Python、启动 `server/app.py --open`，出错时暂停窗口。 | [start.cmd.md](code-guide/start.cmd.md) |
| `README.md` | 使用和维护入口文档。 | — |
| `PRD.md` | 产品需求与验收标准。 | — |
| `.gitignore` | 忽略本机数据、Python 缓存、测试临时目录和临时浏览器配置。 | — |
| `server/` | Python 标准库后端。 | — |
| `public/` | 单页前端（HTML + CSS + 原生 JS）。 | — |
| `data/` | 运行时数据与备份，已被 `.gitignore` 排除，不会提交个人数据。 | — |
| `docs/` | 验收、协议、截图和源码导读。 | — |
| `tests/` | Python `unittest` 测试、脱敏 fixture 和临时目录工具。 | — |

### 后端 `server/`

| 文件 | 作用 | 逐行说明 |
| --- | --- | --- |
| `app.py` | 本机 HTTP 服务器：监听 127.0.0.1、端口自动顺延、静态文件、API 请求、文件流式响应和 `--open/--no-open` 参数。 | [server__app.py.md](code-guide/server__app.py.md) |
| `api.py` | `/api/*` 路由总入口：课程、任务、重要日子、设置、天气、壁纸、备份、smartcourse、照片课表和网页壁纸；统一成功/错误响应。 | [server__api.py.md](code-guide/server__api.py.md) |
| `store.py` | 读写 `data/app-data.json`；使用“临时文件 + 替换”的原子写入，提供更新、快照和清空。 | [server__store.py.md](code-guide/server__store.py.md) |
| `validators.py` | 校验设置、课程、任务、重要日子、壁纸和备份结构；公历/农历字段规则也在这里。 | [server__validators.py.md](code-guide/server__validators.py.md) |
| `weather.py` | Open-Meteo 地理编码和天气预报；WMO 天气码到中文、降水/气温/大风出行建议、刷新缓存。 | [server__weather.py.md](code-guide/server__weather.py.md) |
| `wallpapers.py` | 扫描 Wallpaper Engine 三个库目录；构建视频/网页/场景壁纸；路径白名单、网页入口资源解析和启动 Wallpaper Engine。 | [server__wallpapers.py.md](code-guide/server__wallpapers.py.md) |
| `smartcourse.py` | HUST 统一身份认证登录、验证码、RSA 加密、内存会话、课表解析、去重与合并规则。 | [server__smartcourse.py.md](code-guide/server__smartcourse.py.md) |
| `photo_schedule.py` | 校验图片 data URL、调用 OCR 脚本、归一化 OCR 文本、解析课程（星期/时间/节次/教师/地点）和去重。 | [server__photo_schedule.py.md](code-guide/server__photo_schedule.py.md) |
| `ocr_timetable.ps1` | Windows 自带 WinRT OCR 脚本，使用中文语言识别课表图片并按行输出文字。 | [server__ocr_timetable.ps1.md](code-guide/server__ocr_timetable.ps1.md) |

### 前端 `public/`

| 文件 | 作用 | 逐行说明 |
| --- | --- | --- |
| `index.html` | 页面骨架：壁纸层、顶栏、六个导航项、内容挂载点 `#view`、`#modal-root`、`#toast-root`。 | [public__index.html.md](code-guide/public__index.html.md) |
| `css/app.css` | 所有样式：浅色/深色主题变量、玻璃半透明面板、壁纸层、响应式断点、各页面组件和照片导入界面。 | [public__css__app.css.md](code-guide/public__css__app.css.md) |
| `js/main.js` | 应用入口：读取 `/api/state`、应用主题和壁纸、顶栏时钟、hash 路由、每 30 秒 tick、弹窗和通用上下文 `ctx`。 | [public__js__main.js.md](code-guide/public__js__main.js.md) |
| `js/router.js` | 解析和监听 `#/home`、`#/courses` 等路由。 | [public__js__router.js.md](code-guide/public__js__router.js.md) |
| `js/api.js` | 封装 `fetch`，统一处理 `{ok,data}` / `{ok,error}` 和网络错误。 | [public__js__api.js.md](code-guide/public__js__api.js.md) |
| `js/date-utils.js` | 日期拆解、倒计时、课程时间、重复事件、农历转换与下一次农历日期计算。 | [public__js__date-utils.js.md](code-guide/public__js__date-utils.js.md) |
| `js/pages/home.js` | 首页：今日重要日子提示、主卡两态、四张摘要卡、任务勾选和本机壁纸栏。 | [public__js__pages__home.js.md](code-guide/public__js__pages__home.js.md) |
| `js/pages/courses.js` | 课程列表、手动表单、smartcourse 导入弹窗、照片识别导入弹窗和确认删除。 | [public__js__pages__courses.js.md](code-guide/public__js__pages__courses.js.md) |
| `js/pages/weather.js` | 天气展示、手动刷新、自动刷新、缓存失败提示和重试。 | [public__js__pages__weather.js.md](code-guide/public__js__pages__weather.js.md) |
| `js/pages/tasks.js` | 任务分组、倒计时徽章、新建/编辑、完成/撤销、删除确认。 | [public__js__pages__tasks.js.md](code-guide/public__js__pages__tasks.js.md) |
| `js/pages/importantDays.js` | 重要日子主卡、分组、公历/农历表单、周年和提醒高亮。 | [public__js__pages__importantDays.js.md](code-guide/public__js__pages__importantDays.js.md) |
| `js/pages/settings.js` | 城市/主题/刷新间隔/壁纸设置、壁纸库列表、打开 Wallpaper Engine、导入恢复/清空确认。 | [public__js__pages__settings.js.md](code-guide/public__js__pages__settings.js.md) |
| `js/ui/modal.js` | 可堆叠弹窗：ESC、遮罩点击、关闭清理和 `onClose` 回调。 | [public__js__ui__modal.js.md](code-guide/public__js__ui__modal.js.md) |
| `js/ui/form.js` | 表单错误显示/清除、提交忙状态、通用确认对话框 `confirmDialog`。 | [public__js__ui__form.js.md](code-guide/public__js__ui__form.js.md) |
| `js/ui/toast.js` | 右下角短暂提示。 | [public__js__ui__toast.js.md](code-guide/public__js__ui__toast.js.md) |

### 测试 `tests/`

| 文件 | 作用 | 逐行说明 |
| --- | --- | --- |
| `tmp_utils.py` | 在 `tests/_tmp` 下创建/清理测试临时目录，避免 Windows `tempfile.mkdtemp()` 的权限问题。 | [tests__tmp_utils.py.md](code-guide/tests__tmp_utils.py.md) |
| `test_health.py` | 健康检查接口测试。 | [tests__test_health.py.md](code-guide/tests__test_health.py.md) |
| `test_store.py` | 存储读写、默认数据、原子更新测试。 | [tests__test_store.py.md](code-guide/tests__test_store.py.md) |
| `test_api.py` | API 基础路由、错误响应和设置校验测试。 | [tests__test_api.py.md](code-guide/tests__test_api.py.md) |
| `test_backup.py` | 备份导出、恢复、结构校验和清空测试。 | [tests__test_backup.py.md](code-guide/tests__test_backup.py.md) |
| `test_weather.py` | 天气码映射、建议生成、失败缓存和刷新逻辑测试。 | [tests__test_weather.py.md](code-guide/tests__test_weather.py.md) |
| `test_courses.py` | 课程 CRUD、校验和来源字段测试。 | [tests__test_courses.py.md](code-guide/tests__test_courses.py.md) |
| `test_course_import.py` | smartcourse 登录、验证码、课表解析、合并/覆盖导入 API 测试。 | [tests__test_course_import.py.md](code-guide/tests__test_course_import.py.md) |
| `test_photo_schedule.py` | OCR 文本解析、识别器注入、照片导入 API 测试。 | [tests__test_photo_schedule.py.md](code-guide/tests__test_photo_schedule.py.md) |
| `test_tasks.py` | 任务 CRUD、校验、完成/撤销测试。 | [tests__test_tasks.py.md](code-guide/tests__test_tasks.py.md) |
| `test_important_days.py` | 重要日子 CRUD、公历/农历字段校验和切换测试。 | [tests__test_important_days.py.md](code-guide/tests__test_important_days.py.md) |
| `test_wallpapers.py` | 壁纸扫描、构建、路径白名单、网页资源接口和目录穿越防护测试。 | [tests__test_wallpapers.py.md](code-guide/tests__test_wallpapers.py.md) |
| `test_shell.py` | 前端 HTML/JS/CSS 接线与关键交互文本的静态断言。 | [tests__test_shell.py.md](code-guide/tests__test_shell.py.md) |
| `fixtures/smartcourse_timetable.json` | 脱敏课表响应样例，用于离线测试解析和计数。 | [tests__fixtures__smartcourse_timetable.json.md](code-guide/tests__fixtures__smartcourse_timetable.json.md) |

### 文档 `docs/`

| 路径 | 作用 |
| --- | --- |
| `ACCEPTANCE.md` | 验收标准执行记录、自动测试和浏览器验收证据。 |
| `smartcourse-protocol.md` | smartcourse 协议与实现边界说明。 |
| `CODE_GUIDE.md` | 源码总览、文件说明和开发方式。 |
| `code-guide/` | 每个源文件的逐行中文对照表。 |
| `acceptance-shots/` | 真实验收截图、E2E 结果 JSON 和壁纸/农历/照片导入证据。 |

## 四、这个项目是怎么写出来的（开发方式）

### 1. 启动和测试

```powershell
cd C:\Users\27987\Downloads\personal-home

# 启动（默认 8765，被占用会自动顺延）
D:\python\python.exe -X utf8 server\app.py --open

# 全量后端测试
D:\python\python.exe -X utf8 -m unittest discover -s tests -v
```

当前基线是 118 项测试全部通过。测试临时目录必须使用 `tests/tmp_utils.py` 的 `make_tempdir()`，不要改成系统 `tempfile.mkdtemp()`；Windows 下后者的 ACL 可能导致清理失败。

### 2. 前后端的数据流

1. 页面加载：`public/js/main.js` 调用 `getState()`（`/api/state`），得到课程、任务、重要日子、设置和天气缓存。
2. 用户操作：页面模块通过 `ctx.api` 发请求（如 `POST /api/tasks`、`PUT /api/settings`、`POST /api/weather/refresh`）。
3. HTTP 服务：`server/app.py` 读取请求体和查询参数，转交 `server/api.py`。
4. 路由处理：`api.py` 调用校验、业务模块或 `store`，最后返回 `{ "ok": true, "data": ... }` 或统一错误 `{ "ok": false, "error": { "code", "message", "field" } }`。
5. 写入：所有持久数据通过 `store.update/replace/snapshot/clear` 原子写回 `data/app-data.json`；前端收到成功响应后 `reload()` 或 `refresh()` 重新渲染。
6. 跨模块刷新：`main.js` 每 30 秒调用 `runTick()`，页面通过 `ctx.onTick()` 注册自己的刷新/跨天检查；弹窗打开时跳过 tick，避免打断输入。

### 3. 新增一个后端功能

1. 在 `server/validators.py` 写输入校验，拒绝非法字段、长度和范围。
2. 在 `server/api.py` 的 `handle()` 里加路由，处理函数只做参数整理和调用业务逻辑。
3. 把业务逻辑放到独立模块（类似 `weather.py`、`smartcourse.py`），方便测试和替换。
4. 修改数据时使用 `self.store.update(...)`，不要直接写文件。
5. 在 `tests/` 加对应的成功、失败、边界用例；运行全量测试。

### 4. 新增一个前端页面或交互

1. 在 `public/js/pages/` 新建模块，导出 `render(container, ctx)`。
2. 页面用 `ctx.api / ctx.reload / ctx.toast / ctx.openModal`，不要自己拼接全局状态。
3. 在 `public/js/main.js` 的 `PAGES` 映射和 `public/index.html` 导航项中加入入口。
4. 样式写到 `public/css/app.css`，使用已有的 `--panel / --text / --border` 变量和玻璃面板规则，保持浅色、深色和窄屏可用。
5. 在 `tests/test_shell.py` 增加接线断言，至少检查按钮、API 路径、关键文案和事件绑定。

### 5. 常见约定和坑

- **数据文件不能提交**：`data/` 在 `.gitignore` 中，包含真正的课程、任务和生日等个人数据。
- **原子写入**：不要绕过 `store` 直接写 JSON；写一半崩溃会损坏数据。
- **路径白名单**：壁纸文件只能来自配置的壁纸库，网页壁纸资源不能离开工程目录；不要移除 `resolve_allowed_file`/`resolve_web_asset` 的 `..` 与路径校验。
- **凭据不落盘**：smartcourse 的学号、密码、验证码和 Cookie 只在当次内存会话；照片识别图只在当前请求中处理。
- **农历不引入第三方库**：使用浏览器 `Intl.DateTimeFormat("zh-CN-u-ca-chinese")`，闰月、月小 30→29、非闰年回退规则在 `date-utils.js` 中处理。
- **壁纸兼容性**：`scene` 只有预览图；Angular 等 SPA 网页壁纸如果没有默认路由，会显示 `preview` 作为兜底；网页资源通过 `/api/wallpaper-web/<token>/...` 提供。
- **测试文件位置**：前端检查是静态 token 断言，不是浏览器测试；真正浏览器交互证据在 `docs/acceptance-shots/`。
- **Windows 编码**：`ocr_timetable.ps1` 的主体保持 ASCII，输出 UTF-8；`start.cmd` 用 UTF-8 代码页启动 Python。

### 6. 怎么读逐行文档

`docs/code-guide/<文件名>.md` 每个文件包含一张表：

| 行号 | 这一行做什么 |
|---:|---|
| 1 | 该行在程序中的具体作用 |

表中每个源文件的行号与当前 `.py/.js/.css/.html/.ps1/.json/.cmd` 源文件的物理行一一对应，空行也会注明“空行，分隔……”。阅读顺序建议：先看 `README.md` 和本文件，再读 `server/app.py → api.py → store.py → validators.py`，最后看 `public/js/main.js` 和具体页面；每个模块都配有对应测试。
