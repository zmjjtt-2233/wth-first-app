# tests/test_wallpapers.py 逐行说明
对应源文件：`tests/test_wallpapers.py`（共 364 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 模块文档字符串：说明这是 P6 的壁纸测试，覆盖 Wallpaper Engine 扫描、白名单、Range 请求、应用壁纸与打开引擎。 |
| 2 | 导入 base64，用于把 web 壁纸项目路径编码成 URL 安全的令牌。 |
| 3 | 导入 json，用于写入 project.json 和解析接口响应。 |
| 4 | 导入 sys，用于把 server、tests 目录加入模块搜索路径。 |
| 5 | 导入 threading，用于在后台线程启动测试用 HTTP 服务。 |
| 6 | 导入 unittest，作为测试用例与断言的基础框架。 |
| 7 | 导入 urllib.parse，用于对文件路径做 URL 编码。 |
| 8 | 导入 urllib.request，用于发起真实 HTTP 请求。 |
| 9 | 导入 Path，用于构造临时壁纸库和项目文件路径。 |
| 10 | 空行，分隔导入语句与路径配置。 |
| 11 | 计算项目根目录 ROOT，即 tests 目录的上一级目录。 |
| 12 | 把项目根目录下的 server 目录插入 sys.path，以便导入 app、wallpapers、api、store。 |
| 13 | 把项目根目录下的 tests 目录插入 sys.path，以便导入 tmp_utils。 |
| 14 | 空行，分隔路径配置与项目模块导入。 |
| 15 | 导入 app 模块（即 server/app.py），用于在 HTTP 测试中创建服务。 |
| 16 | 导入 wallpapers 模块，直接测试扫描、白名单、Range 解析、web 资源解析等辅助函数。 |
| 17 | 从 api 模块导入 Api 类，可在不启动 HTTP 服务的情况下直接调用接口处理函数。 |
| 18 | 从 store 模块导入 Store 类，用于构造临时设置存储。 |
| 19 | 从 tmp_utils 导入创建和清理临时目录的两个辅助函数。 |
| 20 | 空行，分隔导入区与测试辅助函数。 |
| 21 | 空行，分隔导入区与测试辅助函数。 |
| 22 | 定义 write_project：在指定库目录下创建一个壁纸项目，写入 project.json 与资源文件。 |
| 23 | 用 root 与 name 拼出本次项目的目录对象。 |
| 24 | 创建项目目录（含父目录），已存在时忽略。 |
| 25 | 把 meta 字典以 JSON 文本写入 project.json，ensure_ascii=False 保留中文。 |
| 26 | 遍历 files 中待写入的相对路径与数据。 |
| 27 | 把相对路径拼成项目内的目标文件路径。 |
| 28 | 若目标文件位于子目录则创建其父目录，已存在时忽略。 |
| 29 | 判断该文件内容是否是 bytes 类型。 |
| 30 | 是 bytes 时按二进制写入，适合模拟视频、图片等二进制资源。 |
| 31 | 否则按文本处理。 |
| 32 | 按 UTF-8 文本写入，适合 index.html、CSS、JS 等文本资源。 |
| 33 | 返回创建好的项目目录，便于调用方继续操作。 |
| 34 | 空行，分隔辅助函数与壁纸库构造函数。 |
| 35 | 空行，分隔辅助函数与壁纸库构造函数。 |
| 36 | 定义 build_library：构造一个包含 video、scene、web 项目及应被跳过项目的临时壁纸库。 |
| 37 | 为编号 1001 的项目调用 write_project。 |
| 38 | 项目位于壁纸库根目录 root 下。 |
| 39 | 项目目录名为 1001。 |
| 40 | project.json 内容：标题 Cyb，类型 video，媒体文件 video.mp4，预览图 preview.jpg。 |
| 41 | 写入 1024 字节的模拟视频 binary（bytes(range(256)) 重复 4 次）与图片文件 preview.jpg。 |
| 42 | 结束 1001 项目的 write_project 调用。 |
| 43 | 为编号 1002 的 scene 项目调用 write_project。 |
| 44 | 项目位于壁纸库根目录 root 下。 |
| 45 | 项目目录名为 1002。 |
| 46 | project.json 内容：中文标题“星空”，类型 scene，预览图 preview.jpg，无主媒体文件。 |
| 47 | 写入 scene 项目的预览图数据。 |
| 48 | 结束 1002 项目的 write_project 调用。 |
| 49 | 为编号 1003 的 web 项目调用 write_project。 |
| 50 | 项目位于壁纸库根目录 root 下。 |
| 51 | 项目目录名为 1003。 |
| 52 | project.json 内容：标题“山水”，类型 web，预览图 preview.png。 |
| 53 | 开始传入 web 项目的文件字典。 |
| 54 | 开始定义 index.html 内容，键名 index.html 对应一个由多段字符串拼接的值。 |
| 55 | index.html 第一段，包含引用 /style.css 的 link 标签。 |
| 56 | index.html 第二段，包含引用 /app.js 的 script 标签，结束字符串拼接。 |
| 57 | 结束 index.html 字符串值定义。 |
| 58 | 写入 style.css 样式文件，模拟 web 壁纸自身资源。 |
| 59 | 写入 app.js 脚本文件，模拟 web 壁纸自身脚本。 |
| 60 | 写入 web 项目预览图 preview.png 的二进制数据。 |
| 61 | 结束 web 项目文件字典。 |
| 62 | 结束 1003 项目的 write_project 调用。 |
| 63 | 注释说明：标题重复的 1004 项目应被扫描跳过。 |
| 64 | 为标题重复的 video 项目调用 write_project。 |
| 65 | 项目位于壁纸库根目录 root 下。 |
| 66 | 项目目录名为 1004。 |
| 67 | project.json 内容：标题也是 Cyb，类型 video，使用 video.mp4。 |
| 68 | 写入同名视频文件，用于验证去重时该项目的文件不应被采纳。 |
| 69 | 结束 1004 项目的 write_project 调用。 |
| 70 | 注释说明：类型不受支持的 1005 项目应被扫描跳过。 |
| 71 | 创建标题 App、类型 application 的项目，附带一个 x.bin 文件，验证不支持类型的排除。 |
| 72 | 空行，分隔壁纸库构造与辅助函数测试类。 |
| 73 | 空行，分隔壁纸库构造与辅助函数测试类。 |
| 74 | 定义 WallpaperHelperTests 测试类，直接测试 wallpapers 模块的辅助函数。 |
| 75 | 定义 setUp：每个测试前建立独立的临时壁纸库和库外目录。 |
| 76 | 创建一个临时根目录，测试结束后可整体清理。 |
| 77 | 把临时目录下的 library 目录作为壁纸库根。 |
| 78 | 创建 library 目录。 |
| 79 | 向 library 写入上面构造的 video、scene、web 以及应被跳过的项目。 |
| 80 | 把临时目录下的 outside 目录作为库外目录，用于验证白名单拒绝。 |
| 81 | 创建 outside 目录。 |
| 82 | 在库外放一个 secret.txt，作为越权访问测试的目标文件。 |
| 83 | 空行，分隔 setUp 与 tearDown。 |
| 84 | 定义 tearDown：每个测试结束后删除临时目录。 |
| 85 | 递归清理 setUp 创建的临时根目录。 |
| 86 | 空行，分隔 tearDown 与扫描测试。 |
| 87 | 定义 test_scan_finds_video_scene_web_and_dedupes：验证扫描到 3 个有效项目并去除重复标题与不支持类型。 |
| 88 | 以 library 为根调用 wallpapers.scan，得到扫描后的壁纸条目列表。 |
| 89 | 断言只得到 3 个条目，1004（重复标题）和 1005（不支持类型）被跳过。 |
| 90 | 按标题建索引，便于按下标断言各项目字段。 |
| 91 | 断言标题 Cyb 的项目类型为 video。 |
| 92 | 断言 Cyb 的 mediaPath 指向一个实际存在的文件。 |
| 93 | 断言 Cyb 的 projectName 为 1001（保留先出现的那个项目）。 |
| 94 | 断言“星空”的 previewPath 以 preview.jpg 结尾。 |
| 95 | 断言 scene 项目没有主媒体文件，mediaPath 为空字符串。 |
| 96 | 断言“山水”的项目类型为 web。 |
| 97 | 断言 web 项目的 mediaPath 以其入口 index.html 结尾。 |
| 98 | 断言 web 项目的 previewPath 以 preview.png 结尾。 |
| 99 | 遍历扫描返回的每个条目。 |
| 100 | 断言每个条目的 projectPath 都是真实存在的目录。 |
| 101 | 空行，分隔扫描成功测试与缺失库测试。 |
| 102 | 定义 test_scan_missing_library_raises：验证扫描不存在的壁纸库时抛出错误。 |
| 103 | 用 assertRaises 捕获预期的 WallpaperError。 |
| 104 | 以临时目录下不存在的 nope 目录为根调用 scan。 |
| 105 | 断言异常错误码为 NO_LIBRARY。 |
| 106 | 空行，分隔缺失库测试与构建壁纸测试。 |
| 107 | 定义 test_build_wallpaper_and_outside_project_rejected：验证构建 scene 壁纸成功且库外项目被拒绝。 |
| 108 | 扫描壁纸库并按标题取出 scene 项目“星空”的条目。 |
| 109 | 调用 wallpapers.build_wallpaper 构建壁纸。 |
| 110 | 传入该项目的 projectPath、类型 scene 与标题“星空”。 |
| 111 | 把允许根限定为壁纸库 [self.root]。 |
| 112 | 结束 build_wallpaper 调用。 |
| 113 | 断言构建结果的类型为 scene。 |
| 114 | 断言构建结果的 previewPath 指向存在的预览文件。 |
| 115 | 用 assertRaises 捕获预期的 WallpaperError。 |
| 116 | 传入位于库外的 outside 目录作为 projectPath 调用 build_wallpaper。 |
| 117 | 参数：类型 scene、标题“x”，允许根仍仅为 library。 |
| 118 | 结束调用，预期因路径不在白名单内而失败。 |
| 119 | 断言异常错误码为 FORBIDDEN。 |
| 120 | 空行，分隔构建壁纸测试与文件白名单测试。 |
| 121 | 定义 test_resolve_allowed_file_rejects_outside_and_traversal：验证允许文件的解析与越权、路径穿越、文件缺失的拒绝。 |
| 122 | 构造壁纸库内的合法视频文件路径 1001/video.mp4。 |
| 123 | 调用 resolve_allowed_file 解析该文件，允许根为壁纸库。 |
| 124 | 断言返回值等于解析后的真实路径，说明合法文件被放行。 |
| 125 | 用 assertRaises 捕获预期异常。 |
| 126 | 解析壁纸库之外的 secret.txt，验证白名单拒绝。 |
| 127 | 断言异常错误码为 FORBIDDEN。 |
| 128 | 用 assertRaises 捕获预期异常。 |
| 129 | 用带 .. 的路径穿越访问库外 secret.txt，验证穿越被拒绝。 |
| 130 | 断言异常错误码为 FORBIDDEN。 |
| 131 | 用 assertRaises 捕获预期异常。 |
| 132 | 解析壁纸库内并不存在的 1001/missing.mp4。 |
| 133 | 断言异常错误码为 NOT_FOUND，说明文件缺失与越权错误被区分。 |
| 134 | 空行，分隔文件白名单测试与 web 项目测试。 |
| 135 | 定义 test_web_project_entry_and_asset_guard：验证 web 项目入口解析与资源路径的越权防护。 |
| 136 | 扫描壁纸库并按标题取出 web 项目“山水”的条目。 |
| 137 | 调用 web_project 取得项目根目录和入口文件（index.html）的解析结果。 |
| 138 | 断言入口等于 project/index.html 的解析路径。 |
| 139 | 断言请求 index.html 时 resolve_web_asset 返回该入口。 |
| 140 | 断言资源名为空字符串时也回退到入口文件。 |
| 141 | 断言请求 style.css 时解析到项目内的 style.css。 |
| 142 | 遍历一组非法资源名及对应的期望错误码。 |
| 143 | 用例：向上跳目录访问 1001/video.mp4，期望 FORBIDDEN。 |
| 144 | 用例：用 Windows 反斜杠做目录穿越，期望 FORBIDDEN。 |
| 145 | 用例：绝对路径 /etc/passwd，期望 BAD_PATH。 |
| 146 | 用例：库外绝对路径 secret.txt，期望 BAD_PATH。 |
| 147 | 结束非法资源名与期望错误码的遍历。 |
| 148 | 用 assertRaises 捕获预期异常。 |
| 149 | 以当前非法资源名调用 resolve_web_asset，断言被拒绝。 |
| 150 | 断言异常错误码与用例期望值一致。 |
| 151 | 用 assertRaises 捕获预期异常。 |
| 152 | 解析 web 项目中不存在的 missing.css。 |
| 153 | 断言异常错误码为 NOT_FOUND。 |
| 154 | 空行，分隔 web 资源防护测试与 web 壁纸构建测试。 |
| 155 | 定义 test_build_web_wallpaper_stores_entry：验证构建 web 壁纸时保存入口文件信息。 |
| 156 | 扫描壁纸库并按标题取出 web 项目“山水”的条目。 |
| 157 | 调用 build_wallpaper 构建 web 类型壁纸。 |
| 158 | 传入该项目的 projectPath、类型 web、标题“山水”以及允许根 [self.root]。 |
| 159 | 结束 build_wallpaper 调用。 |
| 160 | 断言构建结果的类型为 web。 |
| 161 | 断言构建结果的 mediaPath 以 index.html 结尾。 |
| 162 | 断言构建结果的 previewPath 以 preview.png 结尾。 |
| 163 | 空行，分隔 web 壁纸构建测试与 Range 解析测试。 |
| 164 | 定义 test_parse_range_variants：验证 HTTP Range 头的各种合法与非法形式。 |
| 165 | 断言没有 Range 头时 parse_range 返回 None。 |
| 166 | 断言 bytes=0-3 被解析为 (0, 3)。 |
| 167 | 断言开区间 bytes=90- 被解析为 (90, 99)，结束位置补到文件末尾。 |
| 168 | 断言后缀形式 bytes=-10 被解析为最后 10 字节 (90, 99)。 |
| 169 | 断言结束位置超过文件总长的 bytes=50-200 被截断为 (50, 99)。 |
| 170 | 断言后缀长度超过文件总长的 bytes=-500 被截断为整个文件 (0, 99)。 |
| 171 | 遍历一组非法 Range 头：错误单位、起始越界、起止颠倒、多段、非数字、缺少结束符。 |
| 172 | 用 assertRaises 断言每个非法 Range 都会抛出 ValueError，msg 记录当前用例。 |
| 173 | 用总长 100 调用 parse_range，验证非法输入被拒绝。 |
| 174 | 空行，分隔辅助函数测试类与接口测试类。 |
| 175 | 定义 WallpaperApiTests 测试类，直接调用 Api.handle 测试壁纸相关接口。 |
| 176 | 定义 setUp：每个测试前构造临时壁纸库、库外目录、Api 实例并设置壁纸库路径。 |
| 177 | 创建一个临时目录，测试结束后整体清理。 |
| 178 | 把临时目录下的 library 作为壁纸库根目录。 |
| 179 | 创建 library 目录。 |
| 180 | 向 library 写入 video、scene、web 及应跳过的项目。 |
| 181 | 把临时目录下的 outside 作为库外目录，用于越权测试。 |
| 182 | 创建 outside 目录。 |
| 183 | 在库外写入 secret.txt，作为禁止访问的目标文件。 |
| 184 | 初始化 opened 列表，用来记录打开 Wallpaper Engine 的调用。 |
| 185 | 构造 Api 实例，注入临时存储与可替换的打开引擎回调。 |
| 186 | 把临时目录下的 app-data.json 路径传入 Store，作为接口持久化存储。 |
| 187 | 用 lambda 把 open_wallpaper_engine 替换为向 opened 追加 True 的假实现。 |
| 188 | 结束 Api 构造。 |
| 189 | 直接调用接口处理函数 PUT /api/settings 设置壁纸库路径。 |
| 190 | HTTP 方法为 PUT。 |
| 191 | 请求路径为 /api/settings。 |
| 192 | 查询参数传空字典。 |
| 193 | 请求头传空字典。 |
| 194 | 请求体为包含 wallpaperLibraryPath 的 JSON 字节串，指向临时壁纸库。 |
| 195 | 结束接口调用。 |
| 196 | 断言设置接口返回 200，确保后续测试的壁纸库路径已生效。 |
| 197 | 空行，分隔 setUp 与 tearDown。 |
| 198 | 定义 tearDown：每个测试结束后清理临时目录。 |
| 199 | 递归删除 setUp 创建的临时目录。 |
| 200 | 空行，分隔 tearDown 与 call 辅助方法。 |
| 201 | 定义 call 辅助方法：支持 JSON 负载、原始字节负载、查询参数与请求头直接调用 Api.handle。 |
| 202 | 若传入 raw 原始请求体。 |
| 203 | 则直接把 raw 作为请求体，不做 JSON 序列化。 |
| 204 | 否则若传入了 payload 字典。 |
| 205 | 把 payload 序列化为 JSON 字节串（保留中文非 ASCII 字符）。 |
| 206 | 否则使用默认分支。 |
| 207 | 没有请求体时使用空字节串。 |
| 208 | 调用 Api.handle 处理请求，查询参数与请求头为空时用空字典代替。 |
| 209 | 返回 Api 处理后的响应对象，供测试断言状态码、头和主体。 |
| 210 | 空行，分隔 call 辅助方法与列表/应用测试。 |
| 211 | 定义 test_list_apply_and_open_engine：验证列出壁纸、应用壁纸、取消应用与打开引擎接口。 |
| 212 | 调用 GET /api/wallpapers 并传入 path 查询参数指向壁纸库。 |
| 213 | 断言列表接口返回 200。 |
| 214 | 解析响应体并取出 data 字段。 |
| 215 | 断言扫描到 3 个可用壁纸条目。 |
| 216 | 断言返回的 path 字段非空，回显所用壁纸库路径。 |
| 217 | 按标题取出 video 项目“Cyb”的条目。 |
| 218 | 调用 POST /api/settings/wallpaper 应用壁纸。 |
| 219 | HTTP 方法为 POST。 |
| 220 | 请求路径为 /api/settings/wallpaper。 |
| 221 | 应用负载包含该项目的 projectPath、类型 video 与标题“Cyb”。 |
| 222 | 结束接口调用。 |
| 223 | 断言应用壁纸返回 200。 |
| 224 | 解析响应并取出已保存的 settings.wallpaper 配置。 |
| 225 | 断言已保存壁纸类型为 video。 |
| 226 | 断言已保存壁纸的 mediaPath 以 video.mp4 结尾。 |
| 227 | 调用同一接口并传入原始请求体 b"null"，用于清除已应用的壁纸。 |
| 228 | 断言清除壁纸返回 200。 |
| 229 | 断言 settings.wallpaper 变回 None。 |
| 230 | 调用 POST /api/system/open-wallpaper-engine 触发打开引擎。 |
| 231 | 断言打开引擎接口返回 200。 |
| 232 | 断言注入的假打开回调恰好被调用一次，opened 为 [True]。 |
| 233 | 空行，分隔列表/应用测试与壁纸文件测试。 |
| 234 | 定义 test_wallpaper_file_and_range：验证壁纸文件读取、Range 响应、越界与越权拒绝。 |
| 235 | 扫描壁纸库并按标题取出 video 项目“Cyb”的条目。 |
| 236 | 调用 GET /api/wallpaper-file 请求完整视频文件。 |
| 237 | 同一请求内传入方法 GET、路径 /api/wallpaper-file 以及指向视频 mediaPath 的 path 查询参数。 |
| 238 | 结束接口调用。 |
| 239 | 断言完整文件请求返回 200。 |
| 240 | 断言响应头未设置 Content-Range（完整响应不含分段信息）。 |
| 241 | 断言响应头声明 Accept-Ranges 为 bytes，支持分段读取。 |
| 242 | 断言响应的 range 元组为 (0, 1024)，即完整文件 1024 字节。 |
| 243 | 调用同一文件接口并携带 Range: bytes=2-5 请求头。 |
| 244 | HTTP 方法为 GET。 |
| 245 | 请求路径仍为 /api/wallpaper-file。 |
| 246 | 查询参数仍指向视频文件 mediaPath。 |
| 247 | 请求头携带 Range: bytes=2-5，请求第 2 至第 5 字节。 |
| 248 | 结束接口调用。 |
| 249 | 断言分段请求返回 206 Partial Content。 |
| 250 | 断言 Content-Range 为 bytes 2-5/1024。 |
| 251 | 断言响应的 range 元组为 (2, 4)（起始 2、长度 4）。 |
| 252 | 调用同一文件接口并携带越界的 Range: bytes=9999-。 |
| 253 | HTTP 方法为 GET。 |
| 254 | 请求路径为 /api/wallpaper-file。 |
| 255 | 查询参数指向同一视频文件。 |
| 256 | 请求头携带从文件末尾之后开始的 Range，应无法满足。 |
| 257 | 结束接口调用。 |
| 258 | 断言无法满足的 Range 返回 416 Range Not Satisfiable。 |
| 259 | 调用文件接口并传入库外 secret.txt 的路径。 |
| 260 | 同一请求内传入方法 GET、路径 /api/wallpaper-file 以及指向库外 secret.txt 的 path 查询参数。 |
| 261 | 结束接口调用。 |
| 262 | 断言库外文件被白名单拒绝，返回 403。 |
| 263 | 空行，分隔文件/range 测试与 web 路由测试。 |
| 264 | 定义 test_wallpaper_web_route_serves_html_and_assets：验证 web 壁纸路由返回 HTML、重写资源地址并防护路径。 |
| 265 | 扫描壁纸库并按标题取出 web 项目“山水”的条目。 |
| 266 | 把项目路径进行 URL 安全 base64 编码并去掉结尾等号，得到 web 路由令牌。 |
| 267 | 调用 GET /api/wallpaper-web/{token}/index.html 请求 web 壁纸入口。 |
| 268 | 断言入口请求返回 200。 |
| 269 | 断言响应 Content-Type 包含 text/html。 |
| 270 | 把响应体按 UTF-8 解码为 HTML 文本。 |
| 271 | 断言 HTML 中注入了指向该令牌的 base 标签，使相对资源指向本路由。 |
| 272 | 断言样式表引用被重写为带令牌的 /api/wallpaper-web/{token}/style.css。 |
| 273 | 断言脚本引用被重写为带令牌的 /api/wallpaper-web/{token}/app.js。 |
| 274 | 空行，分隔入口测试与静态资源测试。 |
| 275 | 调用 GET /api/wallpaper-web/{token}/style.css 请求 web 项目资源。 |
| 276 | 断言资源请求返回 200。 |
| 277 | 断言响应 Content-Type 包含 text/css。 |
| 278 | 断言响应体包含 background 样式，说明返回的是实际 CSS 内容。 |
| 279 | 空行，分隔资源测试与路径防护测试。 |
| 280 | 调用带 ../1001 穿越段的 web 路由地址，试图访问其他项目文件。 |
| 281 | 断言目录穿越被拒绝，返回 403。 |
| 282 | 调用指向不存在的 missing.css 的 web 资源路由。 |
| 283 | 断言资源缺失返回 404。 |
| 284 | 调用令牌不是合法 base64 的 web 路由 /api/wallpaper-web/not-a-token/index.html。 |
| 285 | 断言非法令牌返回 400。 |
| 286 | 空行，分隔 web 路由测试与错误场景测试。 |
| 287 | 定义 test_missing_library_and_bad_apply：验证缺失壁纸库和应用库外项目的错误响应。 |
| 288 | 调用 GET /api/wallpapers 并把 path 指向不存在的 nope 目录。 |
| 289 | 断言缺失壁纸库返回 400。 |
| 290 | 断言错误码为 WALLPAPER_PATH。 |
| 291 | 调用 POST /api/settings/wallpaper 应用库外项目。 |
| 292 | HTTP 方法为 POST。 |
| 293 | 请求路径为 /api/settings/wallpaper。 |
| 294 | 负载包含库外 outside 路径、类型 video 与标题“x”。 |
| 295 | 结束接口调用。 |
| 296 | 断言应用库外项目被拒绝，返回 400。 |
| 297 | 空行，分隔接口测试类与 HTTP 测试类。 |
| 298 | 空行，分隔接口测试类与 HTTP 测试类。 |
| 299 | 定义 WallpaperHttpTests 测试类，通过真实 HTTP 服务验证 Range 流式响应与备份下载。 |
| 300 | 标注 setUpClass 为类方法，整个测试类只执行一次服务准备。 |
| 301 | 定义 setUpClass(cls)：创建临时壁纸库、临时存储并启动真实 HTTP 服务。 |
| 302 | 创建一个临时目录，测试类结束后整体清理。 |
| 303 | 把临时目录下的 library 作为壁纸库根目录。 |
| 304 | 创建 library 目录。 |
| 305 | 向 library 写入各个测试项目。 |
| 306 | 创建临时 Store，数据文件位于临时目录的 app-data.json。 |
| 307 | 用随机端口创建 app 服务并注入该 Store。 |
| 308 | 把服务对象保存到类属性，供其他方法与清理使用。 |
| 309 | 从服务地址取出实际监听端口，供 request 方法拼接 URL。 |
| 310 | 直接在服务背后的 Api 上调用 PUT /api/settings 设置壁纸库路径。 |
| 311 | HTTP 方法为 PUT。 |
| 312 | 请求路径为 /api/settings。 |
| 313 | 查询参数为空字典。 |
| 314 | 请求头为空字典。 |
| 315 | 请求体为包含 wallpaperLibraryPath 的 JSON 字节串，指向临时壁纸库。 |
| 316 | 结束接口调用。 |
| 317 | 用 assert 断言设置返回 200，失败时把响应体作为错误信息输出。 |
| 318 | 创建后台线程，target 为服务的 serve_forever，daemon=True。 |
| 319 | 启动后台线程，让真实 HTTP 服务开始接受请求。 |
| 320 | 空行，分隔类级准备与类级清理。 |
| 321 | 标注 tearDownClass 为类方法，测试类结束时只执行一次清理。 |
| 322 | 定义 tearDownClass(cls)：停止服务、回收线程并删除临时目录。 |
| 323 | 调用服务 shutdown 停止请求循环。 |
| 324 | 调用服务 server_close 释放监听套接字。 |
| 325 | 等待后台线程结束，最多等待 3 秒。 |
| 326 | 递归删除临时目录。 |
| 327 | 空行，分隔类级清理与请求辅助方法。 |
| 328 | 定义 request 方法：用 urllib 向测试服务发送 GET 请求并返回状态码、响应头与响应体。 |
| 329 | 构造指向本机测试服务地址加目标路径的 Request，请求头为空时用空字典。 |
| 330 | 用 5 秒超时发送请求，并用上下文管理器确保响应关闭。 |
| 331 | 返回 (状态码, 响应头对象, 原始响应体字节)。 |
| 332 | 空行，分隔 request 方法与 Range 流式测试。 |
| 333 | 定义 test_http_video_range_streaming：验证通过真实 HTTP 请求视频文件时的 Range 流式响应。 |
| 334 | 从扫描结果中筛选壁纸条目。 |
| 335 | 筛选条件为类型等于 video，得到视频项目列表。 |
| 336 | 结束列表推导式。 |
| 337 | 断言壁纸库中恰好只有一个视频项目。 |
| 338 | 取该视频的 mediaPath 并用 urllib.parse.quote 编码（整段路径作为查询参数值转义）。 |
| 339 | 用编码后的路径请求 /api/wallpaper-file，并携带 Range: bytes=2-5。 |
| 340 | 组装请求地址 f"/api/wallpaper-file?path={path}" 与 Range 请求头。 |
| 341 | 结束 request 调用。 |
| 342 | 断言分段请求返回 206。 |
| 343 | 断言响应头 Content-Range 为 bytes 2-5/1024。 |
| 344 | 断言响应头 Accept-Ranges 为 bytes。 |
| 345 | 断言响应头 Content-Length 为 4，对应本次分段长度。 |
| 346 | 注释说明期望的响应体是模拟视频数据 bytes(range(256))*4 的第 2 至第 5 字节。 |
| 347 | 断言响应体等于 bytes(range(256))*4 的第 2..5 字节切片 [2:6]。 |
| 348 | 再次请求同一视频文件但不携带 Range 头，验证完整下载。 |
| 349 | 断言完整文件请求返回 200。 |
| 350 | 断言响应头 Accept-Ranges 仍为 bytes。 |
| 351 | 断言完整响应体长度为 1024，与模拟视频文件大小一致。 |
| 352 | 断言响应头 Content-Length 为 1024。 |
| 353 | 空行，分隔 Range 测试与备份下载测试。 |
| 354 | 定义 test_http_backup_download_headers：验证备份下载接口返回附件响应头与 JSON 内容。 |
| 355 | 请求 GET /api/backup 获取备份下载响应。 |
| 356 | 断言备份接口返回 200。 |
| 357 | 断言 Content-Disposition 响应头包含 attachment，说明按附件下载。 |
| 358 | 把响应体按 UTF-8 解码并解析为 JSON。 |
| 359 | 断言备份 JSON 的 schemaVersion 为 1。 |
| 360 | 断言备份 JSON 包含 settings 字段。 |
| 361 | 空行，分隔测试类与脚本入口。 |
| 362 | 空行，分隔测试类与脚本入口。 |
| 363 | 仅当脚本作为主程序运行时执行后续入口。 |
| 364 | 调用 unittest.main() 自动发现并运行本文件中的测试。 |
