# public/js/api.js 逐行说明
对应源文件：`public/js/api.js`（共 62 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 文件头注释：本地后端 API 封装，统一错误结构与 JSON 解析。 |
| 2 | 定义并导出 ApiError 类，继承自 Error，表示 API 错误。 |
| 3 | 构造函数接收 message 与选项对象，解构 field、status、code 并给默认值。 |
| 4 | 调用 super(message) 设置错误消息。 |
| 5 | 设置错误名称为 ApiError。 |
| 6 | 保存字段名 field，用于表单字段级错误。 |
| 7 | 保存 HTTP 状态码 status，默认 0。 |
| 8 | 保存错误码 code，默认 ERROR。 |
| 9 | 关闭构造函数。 |
| 10 | 关闭 ApiError 类。 |
| 11 | 空行，分隔错误类与请求函数。 |
| 12 | 定义异步函数 request(method, path, body, options)，统一的请求入口。 |
| 13 | 初始化请求选项 opts，设置 method 和空 headers。 |
| 14 | body 不为 undefined 时才附加 JSON 请求体。 |
| 15 | 设置 Content-Type 为 application/json。 |
| 16 | 用 JSON.stringify 序列化请求体。 |
| 17 | 关闭 body 判断块。 |
| 18 | 如果传入 options.signal，则透传给 fetch 用于取消请求。 |
| 19 | 声明 resp 变量保存响应。 |
| 20 | 进入 try 块调用 fetch。 |
| 21 | 等待 fetch(path, opts) 返回响应。 |
| 22 | catch 捕获网络层错误。 |
| 23 | 抛出 ApiError，提示无法连接本地服务，错误码 NETWORK。 |
| 24 | 关闭 catch。 |
| 25 | 声明 payload 变量，初始为 null。 |
| 26 | 进入 try 块解析 JSON 响应。 |
| 27 | 等待 resp.json() 解析响应体。 |
| 28 | catch 捕获非 JSON 响应体。 |
| 29 | 解析失败时把 payload 置为 null。 |
| 30 | 关闭 catch。 |
| 31 | 响应非 2xx、payload 为空或 payload.ok 为 false 时视为失败。 |
| 32 | 取 payload.error 作为错误详情对象，缺省空对象。 |
| 33 | 抛出 ApiError，消息优先取 error.message，否则使用带状态码的默认文案。 |
| 34 | 传入错误字段 field，缺失时 null。 |
| 35 | 传入 HTTP 状态码 status。 |
| 36 | 传入错误码，优先 error.code，否则 HTTP_状态码。 |
| 37 | 关闭选项对象与 ApiError 构造调用。 |
| 38 | 关闭失败判断块。 |
| 39 | 返回 payload.data 作为业务数据。 |
| 40 | 关闭 request 函数。 |
| 41 | 空行，分隔函数与导出对象。 |
| 42 | 导出 api 对象，封装常用请求方法。 |
| 43 | 暴露底层 request 函数。 |
| 44 | 定义 get(path)，发起 GET 请求。 |
| 45 | 调用 request 发送 GET。 |
| 46 | 关闭 get 方法。 |
| 47 | 定义 post(path, body)，发起 POST 请求。 |
| 48 | body 为空时用空对象，调用 request 发送 POST。 |
| 49 | 关闭 post 方法。 |
| 50 | 定义 put(path, body)，发起 PUT 请求。 |
| 51 | body 为空时用空对象，调用 request 发送 PUT。 |
| 52 | 关闭 put 方法。 |
| 53 | 定义 del(path)，发起 DELETE 请求。 |
| 54 | 调用 request 发送 DELETE。 |
| 55 | 关闭 del 方法。 |
| 56 | 定义 getState()，获取应用整体状态。 |
| 57 | 请求 GET /api/state。 |
| 58 | 关闭 getState 方法。 |
| 59 | 定义 updateSettings(payload)，更新设置。 |
| 60 | 请求 PUT /api/settings 并传入设置数据。 |
| 61 | 关闭 updateSettings 方法。 |
| 62 | 关闭 api 对象。 |
