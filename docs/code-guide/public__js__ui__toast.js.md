# public/js/ui/toast.js 逐行说明
对应源文件：`public/js/ui/toast.js`（共 14 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | 文件头注释：轻量提示条。 |
| 2 | 导出 toast(message, type, duration)，在页面显示提示条。 |
| 3 | 获取提示容器 #toast-root。 |
| 4 | 容器不存在时直接返回。 |
| 5 | 创建提示元素 div。 |
| 6 | 设置类名：error 加 toast-error，success 加 toast-success，其他仅 toast。 |
| 7 | 用 textContent 写入消息文本。 |
| 8 | 把提示元素加入容器。 |
| 9 | 启动定时器，duration 后开始淡出。 |
| 10 | 把透明度设为 0。 |
| 11 | 设置透明度过渡动画 0.2 秒。 |
| 12 | 淡出后再延迟 220 毫秒移除元素。 |
| 13 | 关闭外层定时器调用。 |
| 14 | 关闭 toast 函数。 |
