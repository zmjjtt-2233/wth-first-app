# tests/test_api.py 逐行说明
对应源文件：`tests/test_api.py`（共 130 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 模块文档字符串：P1 API 测试，覆盖状态接口与设置校验、持久化。 |
| 2 | 导入 json，用于构造请求体和解析响应。 |
| 3 | 导入 sys，用于修改模块搜索路径。 |
| 4 | 导入 threading，用于在后台线程启动测试服务器。 |
| 5 | 导入 unittest 测试框架。 |
| 6 | 导入 urllib.error，用于捕获 HTTPError。 |
| 7 | 导入 urllib.request，用于发起 HTTP 请求。 |
| 8 | 导入 Path，用于处理文件路径。 |
| 9 | 空行，分隔导入语句与路径配置。 |
| 10 | 计算项目根目录 ROOT（tests 目录的上一级）。 |
| 11 | 把 server 目录插入 sys.path，以便导入 app、store。 |
| 12 | 把 tests 目录插入 sys.path，以便导入 tmp_utils。 |
| 13 | 空行，分隔路径配置与模块导入。 |
| 14 | 导入 server/app.py 中的 app 模块；noqa 忽略导入顺序告警。 |
| 15 | 从 store 模块导入 Store 类。 |
| 16 | 从 tmp_utils 导入创建与清理临时目录的辅助函数。 |
| 17 | 空行。 |
| 18 | 空行，分隔导入与测试类定义。 |
| 19 | 定义 ApiTestCase 基类，封装测试服务器与请求方法。 |
| 20 | @classmethod 装饰器，标记 setUpClass 为类方法。 |
| 21 | 定义 setUpClass，在测试类启动时执行一次。 |
| 22 | 创建本测试类专用的临时目录。 |
| 23 | 在临时目录内指定 app-data.json 存储路径。 |
| 24 | 用该路径创建 Store 实例。 |
| 25 | 以端口 0（自动分配）启动应用 HTTP 服务器。 |
| 26 | 读取服务器实际绑定的端口。 |
| 27 | 创建守护线程，在线程中运行 serve_forever。 |
| 28 | 启动服务器线程。 |
| 29 | 空行，分隔启动与清理。 |
| 30 | @classmethod 装饰器，标记 tearDownClass 为类方法。 |
| 31 | 定义 tearDownClass，在测试类结束后清理。 |
| 32 | 关闭服务器，停止 serve_forever 循环。 |
| 33 | 关闭服务器套接字，释放端口。 |
| 34 | 等待服务器线程退出，最多 3 秒。 |
| 35 | 删除临时目录。 |
| 36 | 空行，分隔类方法与请求辅助方法。 |
| 37 | 定义 request 辅助方法，用于发送 HTTP 请求。 |
| 38 | 初始化请求体 data 为 None（GET 请求无 body）。 |
| 39 | 初始化请求头字典。 |
| 40 | 若传入了 payload。 |
| 41 | 将 payload 序列化为 JSON 并编码为 UTF-8 作为请求体。 |
| 42 | 设置 Content-Type 为 application/json。 |
| 43 | 构造 urllib 的 Request 对象（跨行调用开始）。 |
| 44 | 指向本地测试服务器端口与指定路径，设置 data、headers、method。 |
| 45 | 结束 Request 构造。 |
| 46 | try 块开始，用于捕获 HTTP 错误状态。 |
| 47 | 发起请求（超时 5 秒），并在响应上下文内读取。 |
| 48 | 返回状态码与解析后的 JSON 响应体。 |
| 49 | 捕获 urllib 抛出的 HTTPError。 |
| 50 | 从错误响应中读取状态码与 JSON 响应体并返回。 |
| 51 | 空行。 |
| 52 | 空行，分隔基类与测试类。 |
| 53 | 定义 StateAndSettingsTests 测试类，继承 ApiTestCase。 |
| 54 | 测试：GET /api/state 返回完整默认状态。 |
| 55 | 发起 GET /api/state 请求。 |
| 56 | 断言状态码为 200。 |
| 57 | 断言响应 ok 字段为真。 |
| 58 | 取出 data 字段。 |
| 59 | 断言 schemaVersion 为 1。 |
| 60 | 遍历必需顶层字段 meta、settings、courses、tasks、importantDays、weatherCache。 |
| 61 | 断言每个字段都存在于 data 中。 |
| 62 | 断言默认主题为 light。 |
| 63 | 断言默认天气刷新间隔为 30 分钟。 |
| 64 | 断言 data 中含有 storagePath 字段。 |
| 65 | 空行，分隔测试函数。 |
| 66 | 测试：PUT /api/settings 持久化并返回设置。 |
| 67 | 发送 PUT 请求，设置 theme=dark、city=武汉。 |
| 68 | 断言状态码为 200。 |
| 69 | 断言 ok 为真。 |
| 70 | 断言返回设置中 theme 为 dark。 |
| 71 | 断言返回设置中 city 为 武汉。 |
| 72 | 注释：设置已持久化到磁盘。 |
| 73 | 重新从磁盘加载 Store，断言 theme 为 dark。 |
| 74 | 注释：状态接口应反映该修改。 |
| 75 | 再次发起 GET /api/state 请求。 |
| 76 | 断言状态中 theme 为 dark。 |
| 77 | 空行，分隔测试函数。 |
| 78 | 测试：非法 theme 被拒绝。 |
| 79 | 先请求状态，记录修改前的 settings 快照。 |
| 80 | 发送 theme=neon 的 PUT 请求。 |
| 81 | 断言状态码为 400。 |
| 82 | 断言 ok 为假。 |
| 83 | 断言错误码为 VALIDATION_ERROR。 |
| 84 | 断言出错字段为 theme。 |
| 85 | 再次请求状态，获取修改后的 settings。 |
| 86 | 断言设置与修改前完全一致。 |
| 87 | 空行，分隔测试函数。 |
| 88 | 测试：非法天气刷新间隔被拒绝。 |
| 89 | 发送 weatherRefreshMinutes=10 的 PUT 请求。 |
| 90 | 断言状态码为 400。 |
| 91 | 断言出错字段为 weatherRefreshMinutes。 |
| 92 | 空行，分隔测试函数。 |
| 93 | 测试：手动刷新间隔 0 允许，超过上限 120 拒绝。 |
| 94 | 发送 weatherRefreshMinutes=0 的 PUT 请求。 |
| 95 | 断言状态码为 200（0 表示手动刷新）。 |
| 96 | 断言返回的间隔为 0。 |
| 97 | 发送 weatherRefreshMinutes=120 的 PUT 请求。 |
| 98 | 断言状态码为 400（超过上限）。 |
| 99 | 断言出错字段为 weatherRefreshMinutes。 |
| 100 | 空行，分隔测试函数。 |
| 101 | 测试：不存在的壁纸库目录被拒绝。 |
| 102 | 发起 PUT /api/settings 请求（跨行调用开始）。 |
| 103 | 传入临时目录下不存在的 nope 子目录作为壁纸库路径。 |
| 104 | 结束请求调用。 |
| 105 | 断言状态码为 400。 |
| 106 | 断言出错字段为 wallpaperLibraryPath。 |
| 107 | 空行，分隔测试函数。 |
| 108 | 测试：存在的壁纸库目录被接受。 |
| 109 | 发起 PUT /api/settings 请求（跨行调用开始）。 |
| 110 | 将当前临时目录作为壁纸库路径。 |
| 111 | 结束请求调用。 |
| 112 | 断言状态码为 200。 |
| 113 | 断言返回的 wallpaperLibraryPath 等于临时目录。 |
| 114 | 空行，分隔测试函数。 |
| 115 | 测试：非法 JSON 请求体返回 400。 |
| 116 | 直接构造 urllib 的 Request 对象。 |
| 117 | 请求地址指向测试服务器的 /api/settings。 |
| 118 | 请求体为故意写坏的 JSON：{not-json。 |
| 119 | 设置 Content-Type 为 application/json。 |
| 120 | 请求方法为 PUT。 |
| 121 | 结束 Request 构造。 |
| 122 | 用 assertRaises 断言 urlopen 会抛出 HTTPError。 |
| 123 | 发起请求，预期抛出异常。 |
| 124 | 断言异常状态码为 400。 |
| 125 | 读取异常响应体并解析为 JSON。 |
| 126 | 断言错误码为 INVALID_JSON。 |
| 127 | 空行。 |
| 128 | 空行。 |
| 129 | 脚本直接运行时的入口判断。 |
| 130 | 调用 unittest.main() 执行全部测试。 |
