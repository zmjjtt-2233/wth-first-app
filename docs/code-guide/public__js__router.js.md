# public/js/router.js 逐行说明
对应源文件：`public/js/router.js`（共 30 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 文件头注释：Hash 路由支持六个页面，未知路由回退首页。 |
| 2 | 导出 ROUTES 常量数组，列出六个合法路由名。 |
| 3 | 空行，分隔常量与函数。 |
| 4 | 导出 normalizeRoute(hashOrRoute)，把 hash 或路由名归一化为合法路由。 |
| 5 | 转为字符串，空值使用空字符串。 |
| 6 | 以 #/ 开头时截去前两个字符。 |
| 7 | 仅以 # 开头时截去一个字符。 |
| 8 | 截去查询字符串部分，并去掉首尾斜杠。 |
| 9 | 值在 ROUTES 中则返回该值，否则回退 home。 |
| 10 | 关闭 normalizeRoute 函数。 |
| 11 | 空行，分隔函数定义。 |
| 12 | 导出 getRoute()，读取当前 hash 路由。 |
| 13 | 对 window.location.hash 调用 normalizeRoute 并返回。 |
| 14 | 关闭 getRoute 函数。 |
| 15 | 空行，分隔函数定义。 |
| 16 | 导出 navigate(route)，跳转到指定路由。 |
| 17 | 归一化目标路由。 |
| 18 | 构造目标 hash 字符串 #/路由名。 |
| 19 | 如果当前 hash 已是目标值。 |
| 20 | 手动派发 hashchange 事件，触发页面重新渲染。 |
| 21 | 否则。 |
| 22 | 直接设置 window.location.hash 触发浏览器路由事件。 |
| 23 | 关闭 if/else。 |
| 24 | 关闭 navigate 函数。 |
| 25 | 空行，分隔函数定义。 |
| 26 | 导出 onRouteChange(handler)，注册路由变化监听。 |
| 27 | 定义监听函数，收到 hashchange 时以当前路由调用 handler。 |
| 28 | 用 window.addEventListener 注册 hashchange 监听。 |
| 29 | 返回取消监听函数，供调用方移除监听。 |
| 30 | 关闭 onRouteChange 函数。 |
