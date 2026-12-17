# tests/test_shell.py 逐行说明
对应源文件：`tests/test_shell.py`（共 327 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 模块文档字符串，说明这是 P1 前端外壳测试：静态 HTML、六个导航项和 JS 资源。 |
| 2 | 导入 sys，用于调整模块搜索路径。 |
| 3 | 导入 threading，用于在后台线程启动测试服务器。 |
| 4 | 导入 unittest，作为测试框架。 |
| 5 | 导入 urllib.request，用于请求静态页面与资源。 |
| 6 | 导入 HTMLParser，用于解析首页 HTML 的导航与 id。 |
| 7 | 导入 Path，用于拼接项目与前端资源路径。 |
| 8 | 空行，分隔导入与路径设置。 |
| 9 | 计算项目根目录（tests 目录的上一级）。 |
| 10 | 把 server 目录加入模块搜索路径。 |
| 11 | 把 tests 目录加入模块搜索路径，便于导入测试辅助模块。 |
| 12 | 空行，分隔路径设置与业务模块导入。 |
| 13 | 导入 app 模块，用其 create_server 创建测试服务。 |
| 14 | 导入 Store 类，用临时文件创建存储。 |
| 15 | 导入临时目录辅助函数，用于创建与清理测试目录。 |
| 16 | 空行，分隔导入与导航期望常量。 |
| 17 | 定义 EXPECTED_NAV，按顺序列出六个导航项的路由与文案。 |
| 18 | 导航项：首页总览，路由 home。 |
| 19 | 导航项：今日课程，路由 courses。 |
| 20 | 导航项：天气与出行，路由 weather。 |
| 21 | 导航项：任务倒计时，路由 tasks。 |
| 22 | 导航项：重要日子，路由 days。 |
| 23 | 导航项：数据与设置，路由 settings。 |
| 24 | 结束 EXPECTED_NAV 列表。 |
| 25 | 空行，分隔常量与解析器类。 |
| 26 | 空行，保持类定义前空两行的格式。 |
| 27 | 定义 ShellParser，基于 HTMLParser 抽取导航项与元素 id。 |
| 28 | 定义构造函数，初始化收集容器。 |
| 29 | 调用父类 HTMLParser 的初始化。 |
| 30 | 初始化 nav_items 列表，保存每个导航项。 |
| 31 | 初始化 ids 集合，保存页面中出现的所有 id。 |
| 32 | 初始化 _current 为 None，表示当前不在导航链接内。 |
| 33 | 空行，分隔构造函数与开始标签处理。 |
| 34 | 定义 handle_starttag，处理 HTML 开始标签。 |
| 35 | 把 attrs 属性列表转换为字典便于查询。 |
| 36 | 若标签带有 id 属性。 |
| 37 | 把该 id 加入 ids 集合。 |
| 38 | 若是 class 为 nav-item 的 a 标签，则识别为导航项。 |
| 39 | 创建当前导航项字典，记录 data-route、href 与空文本。 |
| 40 | 把该导航项加入 nav_items。 |
| 41 | 空行，分隔开始标签与文本数据处理。 |
| 42 | 定义 handle_data，处理标签内文本。 |
| 43 | 若当前正处于导航项链接内部。 |
| 44 | 把文本片段追加到当前导航项的 text 字段。 |
| 45 | 空行，分隔文本处理与结束标签处理。 |
| 46 | 定义 handle_endtag，处理结束标签。 |
| 47 | 若结束的是 a 标签且当前处于导航项中。 |
| 48 | 对导航文本做首尾空白清理。 |
| 49 | 重置 _current，表示离开该导航项。 |
| 50 | 空行，分隔解析器类与测试类。 |
| 51 | 空行，保持类定义前空两行的格式。 |
| 52 | 定义外壳测试类 ShellTests。 |
| 53 | 标记 setUpClass 为类方法。 |
| 54 | 定义类级初始化，启动共享测试服务器。 |
| 55 | 创建测试类专用临时目录。 |
| 56 | 用临时存储文件启动端口为 0 的服务器。 |
| 57 | 读取服务器实际绑定的端口号。 |
| 58 | 创建后台守护线程运行服务器事件循环。 |
| 59 | 启动后台线程。 |
| 60 | 空行，分隔 setUpClass 与 tearDownClass。 |
| 61 | 标记 tearDownClass 为类方法。 |
| 62 | 定义类级清理，关闭服务器并清理临时目录。 |
| 63 | 停止服务器的 serve_forever 循环。 |
| 64 | 关闭服务器监听套接字。 |
| 65 | 等待后台线程结束，最多 3 秒。 |
| 66 | 递归清理临时目录。 |
| 67 | 空行，分隔类级清理与请求辅助方法。 |
| 68 | 定义 get 辅助方法，请求指定路径并返回状态、头与正文。 |
| 69 | 用 urlopen 请求本机测试服务器，超时 5 秒。 |
| 70 | 返回状态码、响应头对象与响应正文字节。 |
| 71 | 空行，分隔辅助方法与测试。 |
| 72 | 定义测试：首页导航恰有六个且顺序、路由、链接与文案正确。 |
| 73 | 请求首页“/”，丢弃状态与头，只取正文。 |
| 74 | 创建 ShellParser 实例。 |
| 75 | 把 UTF-8 解码后的首页 HTML 喂给解析器。 |
| 76 | 断言解析出的导航项数量为 6。 |
| 77 | 同时遍历实际导航项与期望列表，逐一校验。 |
| 78 | 断言导航项的 data-route 等于期望路由。 |
| 79 | 断言 href 等于“#/路由”。 |
| 80 | 断言导航文本等于期望中文文案。 |
| 81 | 空行，分隔两个测试方法。 |
| 82 | 定义测试：首页外壳的关键节点 id 与资源引用存在。 |
| 83 | 请求首页“/”并取得正文。 |
| 84 | 创建 ShellParser 实例。 |
| 85 | 解码并喂入首页 HTML。 |
| 86 | 遍历六个关键元素 id：壁纸层、顶栏时钟、侧栏、视图、弹窗与提示容器。 |
| 87 | 断言当前 id 出现在页面 id 集合中。 |
| 88 | 把正文解码为 HTML 字符串。 |
| 89 | 断言页面包含 type="module" 的模块脚本声明。 |
| 90 | 断言页面引用了 /js/main.js。 |
| 91 | 断言页面引用了 /css/app.css。 |
| 92 | 空行，分隔两个测试方法。 |
| 93 | 定义测试：所有前端资源都能以正确类型与缓存策略返回。 |
| 94 | 定义资源路径到期望 Content-Type 子串的映射。 |
| 95 | 期望 /css/app.css 为 text/css。 |
| 96 | 期望 /js/main.js 为 javascript。 |
| 97 | 期望 /js/api.js 为 javascript。 |
| 98 | 期望 /js/router.js 为 javascript。 |
| 99 | 期望 /js/date-utils.js 为 javascript。 |
| 100 | 期望 /js/ui/modal.js 为 javascript。 |
| 101 | 期望 /js/ui/toast.js 为 javascript。 |
| 102 | 期望 /js/ui/form.js 为 javascript。 |
| 103 | 期望 /js/pages/home.js 为 javascript。 |
| 104 | 期望 /js/pages/courses.js 为 javascript。 |
| 105 | 期望 /js/pages/weather.js 为 javascript。 |
| 106 | 期望 /js/pages/tasks.js 为 javascript。 |
| 107 | 期望 /js/pages/importantDays.js 为 javascript。 |
| 108 | 期望 /js/pages/settings.js 为 javascript。 |
| 109 | 结束资源映射字典。 |
| 110 | 遍历每个资源路径与期望类型。 |
| 111 | 请求该资源，取得状态、响应头与正文。 |
| 112 | 断言资源请求返回状态 200。 |
| 113 | 断言 Content-Type 头包含期望类型。 |
| 114 | 断言资源正文长度大于 0。 |
| 115 | 断言 Cache-Control 为 no-store。 |
| 116 | 空行，分隔两个测试方法。 |
| 117 | 定义测试：各页面模块包含标题文案并默认导出。 |
| 118 | 定义页面文件名到期望标题的映射。 |
| 119 | 期望 home.js 包含“首页总览”。 |
| 120 | 期望 courses.js 包含“今日课程”。 |
| 121 | 期望 weather.js 包含“天气与出行”。 |
| 122 | 期望 tasks.js 包含“任务倒计时”。 |
| 123 | 期望 importantDays.js 包含“重要日子”。 |
| 124 | 期望 settings.js 包含“数据与设置”。 |
| 125 | 结束标题映射。 |
| 126 | 定位前端页面模块目录 public/js/pages。 |
| 127 | 遍历每个页面文件名与标题。 |
| 128 | 读取该页面源文件为文本。 |
| 129 | 断言文件包含期望标题文案。 |
| 130 | 断言文件包含“export default”。 |
| 131 | 空行，分隔两个测试方法。 |
| 132 | 定义测试：P7 阶段 smartcourse 导入的前端接线检查。 |
| 133 | 定位前端页面模块目录。 |
| 134 | 读取 courses.js 源文件。 |
| 135 | 开始遍历期望出现在课程页中的接线 token。 |
| 136 | 期望存在打开导入弹窗的函数 openImportModal。 |
| 137 | 期望课程页请求 /api/smartcourse/captcha。 |
| 138 | 期望课程页请求 /api/smartcourse/login。 |
| 139 | 期望课程页请求 /api/smartcourse/import。 |
| 140 | 期望课程页请求 /api/smartcourse/cancel。 |
| 141 | 期望存在学号输入框 id="sc-student-id"。 |
| 142 | 期望存在密码输入框 id="sc-password"。 |
| 143 | 期望存在验证码输入框 id="sc-captcha"。 |
| 144 | 期望存在验证码图片 id="sc-captcha-img"。 |
| 145 | 期望存在按钮文案“登录并识别课表”。 |
| 146 | 期望存在识别结果提示片段“识别到”。 |
| 147 | 期望存在提示后缀“条上课时间”。 |
| 148 | 期望存在导入模式单选组 name="mode"。 |
| 149 | 期望存在合并模式值 value="merge"。 |
| 150 | 期望存在覆盖模式值 value="overwrite"。 |
| 151 | 期望存在确认按钮文案“确认导入”。 |
| 152 | 期望存在隐私说明“不会保存到数据文件或备份”。 |
| 153 | 结束 token 元组。 |
| 154 | 断言当前 token 出现在 courses.js 中，缺失时报告该 token。 |
| 155 | 断言旧的占位提示“smartcourse 导入将在后续阶段接入”已不存在。 |
| 156 | 空行，分隔两个测试方法。 |
| 157 | 定义测试：农历生日功能的前端接线检查。 |
| 158 | 定位前端根目录 public/js。 |
| 159 | 读取 date-utils.js 源文件。 |
| 160 | 开始遍历农历工具函数期望 token。 |
| 161 | 期望使用带日历扩展的 locale “zh-CN-u-ca-chinese”。 |
| 162 | 期望存在 nextLunarOccurrence 函数。 |
| 163 | 期望存在 lunarParts 辅助函数。 |
| 164 | 期望存在 formatLunarDate 函数。 |
| 165 | 期望存在 isLunarSupported 特性检测函数。 |
| 166 | 结束工具函数 token 元组。 |
| 167 | 断言当前 token 出现在 date-utils.js 中。 |
| 168 | 读取 importantDays.js 源文件。 |
| 169 | 开始遍历重要日子页的农历 UI 期望 token。 |
| 170 | 期望存在日历类型选择 id="day-calendar"。 |
| 171 | 期望存在农历选项 value="lunar"。 |
| 172 | 期望存在农历月份输入 id="day-lunar-month"。 |
| 173 | 期望存在农历日期输入 id="day-lunar-day"。 |
| 174 | 期望存在闰月复选框 name="lunarLeapMonth"。 |
| 175 | 期望存在“下次公历”提示文案。 |
| 176 | 期望存在说明“农历生日按每年重复计算”。 |
| 177 | 期望设置农历标记 calendar: "lunar"。 |
| 178 | 期望存在 lunarMonth 字段引用。 |
| 179 | 结束页面 token 元组。 |
| 180 | 断言当前 token 出现在 importantDays.js 中。 |
| 181 | 空行，分隔两个测试方法。 |
| 182 | 定义测试：P8 阶段弹窗确认与首页功能接线检查。 |
| 183 | 定位前端根目录 public/js。 |
| 184 | 读取 ui/modal.js 源文件。 |
| 185 | 开始遍历弹窗模块的期望 token。 |
| 186 | 期望 KeyboardEscape 关闭判断包含 event.key !== "Escape"。 |
| 187 | 期望点击遮罩判断包含 event.target === overlay。 |
| 188 | 期望尊重 controller.dismissible 配置。 |
| 189 | 期望关闭时调用 onClose 回调。 |
| 190 | 结束弹窗 token 元组。 |
| 191 | 断言当前 token 出现在 modal.js 中。 |
| 192 | 读取 ui/form.js 源文件。 |
| 193 | 开始遍历表单模块的确认弹窗 token。 |
| 194 | 期望存在 confirmDialog 确认对话框函数。 |
| 195 | 期望取消时 resolve(false)。 |
| 196 | 期望把取消与确认按钮追加到弹窗页脚。 |
| 197 | 期望给取消按钮绑定 click 监听。 |
| 198 | 结束表单 token 元组。 |
| 199 | 断言当前 token 出现在 form.js 中。 |
| 200 | 读取 pages/home.js 源文件。 |
| 201 | 开始遍历首页的期望 token。 |
| 202 | 期望包含主卡“今日课程”。 |
| 203 | 期望包含主卡“未完成任务”。 |
| 204 | 期望包含“天气摘要”。 |
| 205 | 期望包含“任务摘要”。 |
| 206 | 期望包含“课程摘要”。 |
| 207 | 期望包含今日横幅相关类名 today-banner。 |
| 208 | 期望包含完成任务接口路径 /api/tasks/${task.id}/complete。 |
| 209 | 期望包含 ctx.onTick 刷新钩子。 |
| 210 | 结束首页 token 元组。 |
| 211 | 断言当前 token 出现在 home.js 中。 |
| 212 | 遍历需要确认弹窗的四个页面：课程、任务、重要日子、设置。 |
| 213 | 读取当前页面源文件。 |
| 214 | 断言该页面包含 confirmDialog 调用。 |
| 215 | 读取 courses.js 源文件。 |
| 216 | 遍历课程页空状态与操作按钮的 token。 |
| 217 | 断言当前空状态 token 出现在 courses.js 中。 |
| 218 | 空行，分隔两个测试方法。 |
| 219 | 定义测试：P6 阶段设置页与相关前端资源接线检查。 |
| 220 | 定位前端根目录 public/js。 |
| 221 | 读取 pages/settings.js 源文件。 |
| 222 | 开始遍历设置页的期望 token。 |
| 223 | 期望存在主题选择控件 id="theme-select"。 |
| 224 | 期望存在刷新间隔选择控件 id="refresh-select"。 |
| 225 | 期望存在选择壁纸按钮 id="choose-wallpaper"。 |
| 226 | 期望存在打开壁纸引擎按钮 id="open-we"。 |
| 227 | 期望存在导出备份按钮 id="export-backup"。 |
| 228 | 期望存在恢复备份按钮 id="restore-backup"。 |
| 229 | 期望存在清空数据按钮 id="clear-all"。 |
| 230 | 期望存在当前壁纸显示 id="wallpaper-current"。 |
| 231 | 期望存在壁纸搜索框 id="wp-search"。 |
| 232 | 期望包含提示“浏览器中仅预览”。 |
| 233 | 期望设置页请求 /api/backup。 |
| 234 | 期望设置页请求 /api/backup/restore。 |
| 235 | 期望设置页请求 /api/clear。 |
| 236 | 期望设置页请求 /api/wallpapers。 |
| 237 | 期望设置页请求 /api/settings/wallpaper。 |
| 238 | 期望设置页请求 /api/system/open-wallpaper-engine。 |
| 239 | 期望存在壁纸选项“不使用壁纸”。 |
| 240 | 期望存在壁纸类型“场景壁纸”。 |
| 241 | 期望存在刷新选项“仅手动刷新”。 |
| 242 | 期望存在刷新间隔数组 [0, 15, 30, 60]。 |
| 243 | 结束设置页 token 元组。 |
| 244 | 断言当前 token 出现在 settings.js 中。 |
| 245 | 读取 main.js 源文件。 |
| 246 | 断言 main.js 使用壁纸文件接口 /api/wallpaper-file?path=。 |
| 247 | 断言 main.js 不再使用旧接口 /api/wallpaper/media?path=。 |
| 248 | 断言 main.js 不再使用旧接口 /api/wallpaper/preview?path=。 |
| 249 | 空行，分隔两个测试方法。 |
| 250 | 定义测试：照片课表导入功能的前端接线检查。 |
| 251 | 定位前端页面模块目录 public/js/pages。 |
| 252 | 读取 courses.js 源文件。 |
| 253 | 开始遍历照片课表相关的期望 token。 |
| 254 | 期望存在打开照片导入弹窗的 openPhotoImportModal。 |
| 255 | 期望存在入口文案“照片识别导入”。 |
| 256 | 期望存在按钮类名或 id 标记 js-photo-import-btn。 |
| 257 | 期望课程页请求 /api/course-photo/ocr。 |
| 258 | 期望课程页请求 /api/course-photo/parse。 |
| 259 | 期望课程页请求 /api/course-photo/import。 |
| 260 | 期望存在文件输入 type="file"。 |
| 261 | 期望声明接受的图片类型 png、jpeg、bmp、gif、webp。 |
| 262 | 期望存在大小限制文案“8MB”。 |
| 263 | 期望存在“重新解析文本”按钮文案。 |
| 264 | 期望存在合并模式说明“合并：保留现有课程”。 |
| 265 | 期望存在覆盖模式说明“覆盖：用本次识别结果替换全部现有课程”。 |
| 266 | 期望存在导入模式单选组 name="mode"。 |
| 267 | 期望存在合并模式值 value="merge"。 |
| 268 | 期望存在覆盖模式值 value="overwrite"。 |
| 269 | 结束 token 元组。 |
| 270 | 断言当前 token 出现在 courses.js 中。 |
| 271 | 读取样式文件 public/css/app.css。 |
| 272 | 遍历照片导入相关的 CSS 类名 token。 |
| 273 | 断言当前样式类名出现在 app.css 中。 |
| 274 | 空行，分隔两个测试方法。 |
| 275 | 定义测试：网页壁纸功能的前端接线检查。 |
| 276 | 定位前端根目录 public/js。 |
| 277 | 读取 main.js 源文件。 |
| 278 | 开始遍历 main.js 的网页壁纸 token。 |
| 279 | 期望存在 base64Url 编码辅助函数。 |
| 280 | 期望存在 webWallpaperUrl 生成函数。 |
| 281 | 期望请求 /api/wallpaper-web/ 接口。 |
| 282 | 期望存在网页壁纸 iframe 的标识 wallpaper-web-frame。 |
| 283 | 期望存在壁纸类型判断 type === "web"。 |
| 284 | 期望 iframe 沙箱包含 allow-same-origin。 |
| 285 | 期望 iframe 允许特性包含 autoplay; fullscreen。 |
| 286 | 期望通过 layer.style.backgroundImage 设置普通壁纸。 |
| 287 | 期望使用 wallpaper.previewPath 作为预览路径。 |
| 288 | 结束 main.js token 元组。 |
| 289 | 断言当前 token 出现在 main.js 中。 |
| 290 | 读取 pages/settings.js 源文件。 |
| 291 | 遍历设置页网页壁纸相关的三个 token。 |
| 292 | 断言当前 token 出现在 settings.js 中。 |
| 293 | 读取 app.css 源文件。 |
| 294 | 断言样式表包含壁纸 iframe 的规则 .wallpaper-layer iframe。 |
| 295 | 空行，分隔两个测试方法。 |
| 296 | 定义测试：首页壁纸条功能的前端接线检查。 |
| 297 | 读取 pages/home.js 源文件。 |
| 298 | 开始遍历首页壁纸条的期望 token。 |
| 299 | 期望存在区块类名 home-wallpaper-section。 |
| 300 | 期望存在条带容器类名 home-wallpaper-strip。 |
| 301 | 期望存在初始化函数 initWallpaperBar。 |
| 302 | 期望请求 /api/wallpapers 获取壁纸列表。 |
| 303 | 期望请求 /api/settings/wallpaper 保存壁纸设置。 |
| 304 | 期望存在 wallpaperLibraryPath 字段。 |
| 305 | 期望使用 ctx.api.request("POST", "/api/settings/wallpaper", null) 重置设置。 |
| 306 | 期望存在壁纸条目类名 home-wallpaper-item。 |
| 307 | 期望存在默认背景选项文案“默认背景”。 |
| 308 | 期望存在“管理壁纸”入口文案。 |
| 309 | 结束 home.js token 元组。 |
| 310 | 断言当前 token 出现在 home.js 中。 |
| 311 | 读取 app.css 源文件。 |
| 312 | 开始遍历首页壁纸条与主题相关的 CSS token。 |
| 313 | 期望存在样式类 .home-wallpaper-section。 |
| 314 | 期望存在样式类 .home-wallpaper-strip。 |
| 315 | 期望存在样式类 .home-wallpaper-item。 |
| 316 | 期望存在样式类 .home-wallpaper-thumb。 |
| 317 | 期望存在样式类 .home-wallpaper-arrow。 |
| 318 | 期望定义变量 --panel 为半透明白色 0.34。 |
| 319 | 期望定义变量 --panel-solid 为半透明白色 0.54。 |
| 320 | 期望使用 backdrop-filter 模糊并饱和背景。 |
| 321 | 期望存在浅色主题下带壁纸的遮罩选择器规则。 |
| 322 | 结束 CSS token 元组。 |
| 323 | 断言当前 token 出现在 app.css 中。 |
| 324 | 空行，分隔测试类与文件入口。 |
| 325 | 空行，保持入口判断前空两行的格式。 |
| 326 | 判断当前模块是否作为主程序运行。 |
| 327 | 调用 unittest.main() 运行本文件中的测试。 |
