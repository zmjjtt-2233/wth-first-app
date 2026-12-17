# public/js/main.js 逐行说明
对应源文件：`public/js/main.js`（共 257 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 文件头注释：应用外壳负责状态加载、hash 路由、顶栏时钟、主题与壁纸、定时刷新。 |
| 2 | 从 ./api.js 导入 api 封装。 |
| 3 | 从 ./router.js 导入 getRoute、normalizeRoute、onRouteChange。 |
| 4 | 从 ./ui/modal.js 导入 closeModal、isModalOpen、openModal。 |
| 5 | 从 ./ui/toast.js 导入 toast。 |
| 6 | 从 ./ui/form.js 导入 esc 用于转义 HTML。 |
| 7 | 从 ./date-utils.js 导入 formatClock、formatTopbarDate。 |
| 8 | 导入首页模块 homePage。 |
| 9 | 导入课程页模块 coursesPage。 |
| 10 | 导入天气页模块 weatherPage。 |
| 11 | 导入任务页模块 tasksPage。 |
| 12 | 导入重要日子页模块 importantDaysPage。 |
| 13 | 导入设置页模块 settingsPage。 |
| 14 | 空行，分隔导入与页面映射。 |
| 15 | 定义 PAGES 对象，把路由名映射到页面模块。 |
| 16 | 首页路由映射。 |
| 17 | 课程路由映射。 |
| 18 | 天气路由映射。 |
| 19 | 任务路由映射。 |
| 20 | 重要日子路由映射。 |
| 21 | 设置路由映射。 |
| 22 | 关闭 PAGES 对象。 |
| 23 | 定义 ROUTE_LABELS 对象，保存各路由的中文标题。 |
| 24 | 首页中文标题。 |
| 25 | 课程页中文标题。 |
| 26 | 天气页中文标题。 |
| 27 | 任务页中文标题。 |
| 28 | 重要日子中文标题。 |
| 29 | 设置页中文标题。 |
| 30 | 关闭 ROUTE_LABELS 对象。 |
| 31 | 空行，分隔映射与状态变量。 |
| 32 | 声明 state 变量，保存后端返回的应用状态。 |
| 33 | 声明 currentRoute，当前路由，默认 home。 |
| 34 | 声明 tickCallbacks 数组，保存页面注册的定时刷新回调。 |
| 35 | 声明 cleanupCallbacks 数组，保存页面卸载时的清理回调。 |
| 36 | 声明 clockTimer，顶栏时钟定时器句柄。 |
| 37 | 声明 tickTimer，30 秒 tick 定时器句柄。 |
| 38 | 空行，分隔状态变量与 DOM 引用。 |
| 39 | 获取页面主容器 #view。 |
| 40 | 获取顶栏时钟元素 #topbar-clock。 |
| 41 | 空行，分隔引用与函数。 |
| 42 | 定义 setClock()，刷新顶栏日期与时间显示。 |
| 43 | 若时钟元素存在，写入“日期 · 时间”。 |
| 44 | 关闭 setClock 函数。 |
| 45 | 空行，分隔函数定义。 |
| 46 | 定义 applyTheme(theme)，应用主题到文档根节点。 |
| 47 | 设置 html 元素的 data-theme 属性：dark 或 light。 |
| 48 | 关闭 applyTheme 函数。 |
| 49 | 空行，分隔函数定义。 |
| 50 | 定义 base64Url(text)，把文本编码为 URL 安全的 Base64。 |
| 51 | 用 TextEncoder 把文本编码为 UTF-8 字节数组。 |
| 52 | 初始化二进制字符串 binary。 |
| 53 | 遍历字节，逐个转成字符拼接到 binary。 |
| 54 | 用 btoa 编码后把 +、/ 换成 -、_ 并去掉尾部等号。 |
| 55 | 关闭 base64Url 函数。 |
| 56 | 空行，分隔函数定义。 |
| 57 | 定义 webWallpaperUrl(wallpaper)，把网页壁纸路径转换为可嵌入的 URL。 |
| 58 | 取 projectPath，把反斜杠统一成 /，并去掉尾部斜杠。 |
| 59 | 取 mediaPath，同样把反斜杠统一成 /。 |
| 60 | 缺少项目路径或媒体路径时返回空字符串。 |
| 61 | 判断媒体路径是否位于项目目录内（统一小写后比较前缀）。 |
| 62 | 开始计算媒体文件相对项目目录的路径。 |
| 63 | 用 slice 去掉项目路径和分隔斜杠。 |
| 64 | 按 / 拆分相对路径。 |
| 65 | 对每一段做 encodeURIComponent 编码。 |
| 66 | 用 / 重新拼接各段。 |
| 67 | 相对路径为空时返回空字符串。 |
| 68 | 返回 /api/wallpaper-web/项目Base64/相对路径 形式的 URL。 |
| 69 | 关闭 webWallpaperUrl 函数。 |
| 70 | 空行，分隔函数定义。 |
| 71 | 定义 applyWallpaper(wallpaper)，应用背景壁纸。 |
| 72 | 获取壁纸图层元素 #wallpaper-layer。 |
| 73 | 元素不存在时直接返回。 |
| 74 | 清空图层内已有内容。 |
| 75 | 清除图层的内联背景图。 |
| 76 | 移除 has-wallpaper 类，恢复默认背景状态。 |
| 77 | 没有壁纸配置时直接返回。 |
| 78 | 进入 try 块，捕获壁纸应用异常。 |
| 79 | 视频壁纸且有 mediaPath 时走视频分支。 |
| 80 | 创建 video 元素。 |
| 81 | 设置自动播放。 |
| 82 | 设置静音（满足浏览器自动播放策略）。 |
| 83 | 设置循环播放。 |
| 84 | 设置 playsInline，移动端内联播放。 |
| 85 | 再显式设置 muted 属性，确保自动播放。 |
| 86 | 设置视频源为 /api/wallpaper-file 接口并编码路径。 |
| 87 | 把 video 加入图层。 |
| 88 | 给图层加 has-wallpaper 类。 |
| 89 | 网页壁纸分支。 |
| 90 | 调用 webWallpaperUrl 计算可嵌入的网页地址。 |
| 91 | 地址有效时创建 iframe。 |
| 92 | 若存在预览图则先设置图层背景图。 |
| 93 | 构造预览图地址 /api/wallpaper-file?path=...。 |
| 94 | 把预览图设为图层的 backgroundImage。 |
| 95 | 关闭预览图判断块。 |
| 96 | 创建 iframe 元素。 |
| 97 | 设置 iframe 类名 wallpaper-web-frame。 |
| 98 | 设置 iframe title，缺省“网页壁纸”。 |
| 99 | 设置 tabIndex 为 -1，不参与键盘聚焦。 |
| 100 | 设置 aria-hidden=true，对辅助技术隐藏。 |
| 101 | 开始设置 sandbox 属性。 |
| 102 | 把 “sandbox” 作为属性名传入。 |
| 103 | sandbox 允许脚本、同源、表单、弹窗、指针锁定和演示。 |
| 104 | 关闭 sandbox 属性的 setAttribute 调用。 |
| 105 | 设置 allow 属性，允许自动播放和全屏。 |
| 106 | 设置 iframe 地址为计算出的 URL。 |
| 107 | 把 iframe 加入图层。 |
| 108 | 给图层加 has-wallpaper 类。 |
| 109 | 否则如果存在预览图，则用图片作为壁纸。 |
| 110 | 创建 img 元素。 |
| 111 | 图片 alt 设为空。 |
| 112 | 设置图片源为 /api/wallpaper-file 接口。 |
| 113 | 把图片加入图层。 |
| 114 | 给图层加 has-wallpaper 类。 |
| 115 | 关闭预览图判断块。 |
| 116 | 场景或其他类型：有预览图时显示预览图片。 |
| 117 | 创建 img 元素。 |
| 118 | 图片 alt 设为空。 |
| 119 | 设置图片源为 /api/wallpaper-file 接口。 |
| 120 | 把图片加入图层。 |
| 121 | 给图层加 has-wallpaper 类。 |
| 122 | 关闭该分支。 |
| 123 | catch 分支捕获应用壁纸时的异常。 |
| 124 | 在控制台输出“壁纸应用失败”及错误。 |
| 125 | 关闭 catch。 |
| 126 | 关闭 applyWallpaper 函数。 |
| 127 | 空行，分隔函数定义。 |
| 128 | 定义 updateNav()，更新顶部导航的激活状态。 |
| 129 | 遍历所有 .nav-item 导航项。 |
| 130 | 根据 data-route 是否等于当前路由切换 active 类。 |
| 131 | 关闭 forEach 回调。 |
| 132 | 关闭 updateNav 函数。 |
| 133 | 空行，分隔函数定义。 |
| 134 | 定义 runCleanups()，执行并清空页面注册的回调。 |
| 135 | 遍历 cleanupCallbacks 中的清理函数。 |
| 136 | 进入 try 块，避免单个清理异常中断后续清理。 |
| 137 | 调用清理函数。 |
| 138 | catch 捕获清理异常。 |
| 139 | 在控制台输出异常。 |
| 140 | 关闭 try/catch。 |
| 141 | 关闭遍历。 |
| 142 | 清空 cleanupCallbacks 数组。 |
| 143 | 清空 tickCallbacks 数组。 |
| 144 | 关闭 runCleanups 函数。 |
| 145 | 空行，分隔函数定义。 |
| 146 | 定义 showLoadError(message)，在状态加载失败时显示错误页。 |
| 147 | 开始写入错误页 HTML 到 view。 |
| 148 | 页头容器与标题“无法读取本机数据”。 |
| 149 | 副标题提示确认本地服务运行并查看损坏提示。 |
| 150 | 用 esc 转义错误信息并用 error-box 展示。 |
| 151 | 提供“重试”按钮并结束模板字符串赋值。 |
| 152 | 获取重试按钮元素。 |
| 153 | 按钮存在时绑定点击事件。 |
| 154 | 绑定异步 click 监听器。 |
| 155 | 点击后禁用按钮，防止重复点击。 |
| 156 | 等待 loadState 重新加载状态。 |
| 157 | 加载完成后调用 renderCurrent 重新渲染当前页。 |
| 158 | 关闭 click 监听器。 |
| 159 | 关闭按钮存在判断。 |
| 160 | 关闭 showLoadError 函数。 |
| 161 | 空行，分隔函数定义。 |
| 162 | 定义 renderCurrent()，渲染当前路由对应页面。 |
| 163 | 调用 runCleanups 清理上一页面注册的回调。 |
| 164 | 页面容器不存在时直接返回。 |
| 165 | 清空页面容器内容。 |
| 166 | 调用 updateNav 更新导航激活状态。 |
| 167 | 状态尚未加载成功时显示加载错误页。 |
| 168 | 调用 showLoadError 显示无法读取数据的提示。 |
| 169 | 提前返回。 |
| 170 | 关闭状态判断块。 |
| 171 | 根据当前路由取页面模块，未知路由回退首页。 |
| 172 | 设置 document.title 为“页面标题 · 我的首页”。 |
| 173 | 进入 try 块渲染页面。 |
| 174 | 调用页面模块的 render，传入容器与全局 ctx。 |
| 175 | catch 捕获页面渲染异常。 |
| 176 | 在控制台输出异常。 |
| 177 | 用 error-box 在页面中显示渲染失败信息。 |
| 178 | 关闭 catch。 |
| 179 | 关闭 renderCurrent 函数。 |
| 180 | 空行，分隔函数定义。 |
| 181 | 创建全局上下文对象 ctx，供各页面使用。 |
| 182 | 用 getter 暴露当前 state。 |
| 183 | getter 返回 state 变量。 |
| 184 | 关闭 state getter。 |
| 185 | 用 getter 暴露当前路由。 |
| 186 | getter 返回 currentRoute。 |
| 187 | 关闭 route getter。 |
| 188 | 暴露 api 封装供页面调用。 |
| 189 | 定义 navigate(route) 方法，切换页面。 |
| 190 | 用 normalizeRoute 归一化目标路由。 |
| 191 | 目标路由等于当前路由时直接重渲染当前页。 |
| 192 | 调用 renderCurrent。 |
| 193 | 否则更新 window.location.hash 触发路由切换。 |
| 194 | 把 hash 设为 #/路由名。 |
| 195 | 关闭 if/else。 |
| 196 | 关闭 navigate 方法。 |
| 197 | 定义 refresh()，强制重新渲染当前页。 |
| 198 | 调用 renderCurrent。 |
| 199 | 关闭 refresh 方法。 |
| 200 | 定义异步 reload()，重新加载后端状态并重渲染。 |
| 201 | 等待 loadState 重新加载状态。 |
| 202 | 调用 renderCurrent 重新渲染。 |
| 203 | 关闭 reload 方法。 |
| 204 | 暴露 applyTheme 方法。 |
| 205 | 暴露 applyWallpaper 方法。 |
| 206 | 暴露 toast 方法。 |
| 207 | 暴露 openModal 方法。 |
| 208 | 暴露 closeModal 方法。 |
| 209 | 暴露 isModalOpen 方法。 |
| 210 | 定义 onTick(fn)，供页面注册定时刷新回调。 |
| 211 | fn 是函数时加入 tickCallbacks 数组。 |
| 212 | 关闭 onTick 方法。 |
| 213 | 定义 onCleanup(fn)，供页面注册卸载清理回调。 |
| 214 | fn 是函数时加入 cleanupCallbacks 数组。 |
| 215 | 关闭 onCleanup 方法。 |
| 216 | 关闭 ctx 对象。 |
| 217 | 空行，分隔函数定义。 |
| 218 | 定义异步 loadState()，从后端加载应用状态。 |
| 219 | 进入 try 块。 |
| 220 | 等待 api.getState 返回状态并赋给 state。 |
| 221 | 应用状态中的主题设置。 |
| 222 | 应用状态中的壁纸设置。 |
| 223 | 返回 true 表示加载成功。 |
| 224 | catch 捕获加载失败。 |
| 225 | 把 state 置为 null。 |
| 226 | 调用 showLoadError 显示错误信息。 |
| 227 | 返回 false 表示加载失败。 |
| 228 | 关闭 catch。 |
| 229 | 关闭 loadState 函数。 |
| 230 | 空行，分隔函数定义。 |
| 231 | 定义 runTick()，执行页面注册的定时刷新回调。 |
| 232 | 无状态或弹窗打开时跳过，避免在弹窗中刷新。 |
| 233 | 遍历 tickCallbacks 数组。 |
| 234 | 进入 try 块。 |
| 235 | 调用回调函数。 |
| 236 | catch 捕获回调异常。 |
| 237 | 在控制台输出异常。 |
| 238 | 关闭 try/catch。 |
| 239 | 关闭遍历。 |
| 240 | 关闭 runTick 函数。 |
| 241 | 空行，分隔函数定义。 |
| 242 | 定义异步 init()，应用启动入口。 |
| 243 | 立即调用 setClock 显示当前日期时间。 |
| 244 | 启动每秒一次的时钟定时器。 |
| 245 | 读取当前 hash 得到初始路由。 |
| 246 | 调用 updateNav 设置导航激活状态。 |
| 247 | 注册路由变化监听器。 |
| 248 | 路由变化时更新 currentRoute。 |
| 249 | 调用 updateNav 更新导航。 |
| 250 | 调用 renderCurrent 渲染新页面。 |
| 251 | 关闭路由监听器。 |
| 252 | 等待 loadState 加载初始状态。 |
| 253 | 渲染当前页。 |
| 254 | 启动每 30 秒执行一次 runTick 的定时器，用于页面定时刷新。 |
| 255 | 关闭 init 函数。 |
| 256 | 空行，分隔函数定义。 |
| 257 | 调用 init() 启动整个应用。 |
