# smartcourse 课表导入协议记录（P7）

> 记录时间：2026-12-15。以下内容来自本机对公开页面、登录页和公开 JS 的实际抓取，以及超星学习通课表接口的已知行为。涉及账号/密码/验证码的请求字段只用于说明协议，本文不包含任何真实凭据。

## 1. 入口与门户页面

- 入口：`https://smartcourse.hust.edu.cn/i-smartcourse/base`
- 实际返回：`302` → `https://smartcourse.hust.edu.cn/mh-smartcourse/page/258049/show`（页面标题“首页”）。
- 门户是单页应用（SPA），页面 HTML 只有 `#htContainer` 等挂载点，由 JS 加载组件。
- 页面配置中可见：
  - `pageId=258049`、`jsonId=261528`、`websiteId=152914`、`wfwfid=1731`
  - `https_i='http://i.smartcourse.hust.edu.cn'`
  - `https_passport2='https://smartcourse.hust.edu.cn/passport'`
  - `isLogin=false`（未登录状态）
- 公开配置接口：
  - `GET /mh-smartcourse/webjson/261528/content-cache?w=152914&wfwfid=1731&sversion=...`
  - 返回 `setting`、`leftNavs`、若干组件信息；导航中只有“首页”“全部课程”等，未发现“课表”页面。
- 对 `pageId` 257980–258120 进行过扫描，能看到“首页/全部课程”等页面，但没有个人课表页面。
- `i.smartcourse.hust.edu.cn` 公网 DNS 无法解析，页面内出现的内网地址 `10.17.32.226` 在公网连接失败；公开门户也未找到可用的个人课表接口。
- 结论：**课表不在 smartcourse 公开门户页面中**，需要登录后的会话。实现因此把课表请求放在登录后的同会话中，并优先使用超星学习通的课表接口。

## 2. 统一身份认证（CAS）

- `https://smartcourse.hust.edu.cn/passport` → `302` → `https://pass.hust.edu.cn/cas/login?service=http://smartcourse.hust.edu.cn/fyportal-smartcourse/sso/hust`。
- 登录页表单：`form#loginForm`，`method="post"`，`action="/cas/login?service=http%3A%2F%2Fsmartcourse.hust.edu.cn%2Ffyportal-smartcourse%2Fsso%2Fhust"`。
- 页面里的 `input#un`、`input#pd` 位于 form 之外，真正随表单提交的是隐藏字段：
  - `lt`（一次性登录令牌，页面加载时变化）
  - `execution`（当前值为 `e1s1`）
  - `_eventId=submit`
  - `rsa`、`ul`、`pl`
  - `ua`、`visitorId`
  - `code`（页面中另有 `#code` 输入框，JS 会把值同步到隐藏的 `#code2`）
- 验证码：
  - 图片地址：`GET https://pass.hust.edu.cn/cas/code`（返回 GIF/JPEG）
  - 登录页 JS `login_stander_new.js` 使用 `JSEncrypt` 做 RSA 加密。
- 公钥接口：
  - `POST https://pass.hust.edu.cn/cas/rsa`（空 body）
  - 返回 JSON：`{"publicKey":"MFwwDQYJKoZIhvcNAQEBBQADSwAwSAJBA..."}`（SubjectPublicKeyInfo DER 的 Base64）。
- 登录字段：
  - `ul` = RSA 加密后的学号（Base64）
  - `pl` = RSA 加密后的密码（Base64）
  - `code` = 用户输入的验证码
  - `lt`、`execution`、`_eventId=submit`
  - `ua`、`visitorId` 可留空；指纹/UA 解析脚本不参与核心校验。
- 加密实现：项目用纯 Python 解析 DER 公钥，并按 PKCS#1 v1.5（`00 02` 随机非零填充 + `00` + 明文）加密后 Base64，不需要浏览器或 Selenium。
- 登录成功标志：表单提交后最终 URL 离开 `/cas/login`，CookieJar 中保留 CAS 会话；失败时页面仍在登录路径或包含错误提示。实现已把常见提示映射为 `CAPTCHA_INVALID`、`INVALID_CREDENTIALS`、`ACCOUNT_LOCKED`、`LOGIN_FAILED`。

## 3. 课表接口

### 3.1 首选：超星学习通课表接口

- 地址：`https://kb.chaoxing.com/pc/curriculum/getMyLessons`
- 方法：`POST`
- 请求体：表单 `week=N`；不带 `week` 时返回当前周。
- 未登录时：`302` → `passport2.chaoxing.com/login`。
- 返回结构（节选）：

```json
{
  "result": 1,
  "data": {
    "curriculum": {
      "schoolYear": "2026-2027",
      "semester": "1",
      "firstWeekDate": 1784995200000,
      "maxWeek": 18,
      "lessonTimeConfigArray": ["8:00-8:50", "8:50-9:40"]
    },
    "lessonArray": [
      {
        "lessonId": "L1001",
        "name": "高等数学A",
        "dayOfWeek": 1,
        "beginNumber": 1,
        "length": 2,
        "location": "教三 201",
        "teacherName": "王老师",
        "weeks": "1-16"
      }
    ]
  }
}
```

- `dayOfWeek`：1=周一 … 7=周日。
- `beginNumber`：开始节次（从 1 开始）；`length`：连续节数。
- `weeks`：周次字符串；不带参数只返回当前周，因此实现会先取 `curriculum.maxWeek`，再逐周请求并合并。
- `lessonTimeConfigArray`：每节时间（如 `8:00-8:50`）。实现优先使用真实作息；没有配置时使用固定表：
  - 1–2 节 08:00–09:40
  - 3–4 节 10:00–11:40
  - 5–6 节 14:00–15:40
  - 7–8 节 16:00–17:40
  - 9–10 节 19:00–20:40

### 3.2 备选与限制

- 实现还会尝试从登录后的 smartcourse 页面读取 `https_i='...'`，拼出 `/pc/curriculum/getMyLessons` 作为候选。
- 公开门户没有个人课表接口；内网 `i.smartcourse` 在公网不可达，因此不将其作为唯一路径。
- 若实际账号登录后 cookie 不适用于 `kb.chaoxing.com`，导入会返回“未能识别到课表”的可读错误，而不是伪造课程数据。

## 4. 去重、合并与覆盖规则

- 去重键：`name + weekday + start + end`，文本做 NFKC、去首尾空白、压缩空白、转小写后比较。
- 合并（merge）：保留现有课程；遇到重复键跳过；只追加新课程。
- 覆盖（overwrite）：用本次解析结果替换全部课程。
- 导入的课程一律保存为 `source="import"`，仍可手动编辑/删除；导入成功后写入 `meta.lastImportAt`。
- 登录会话仅保存在服务进程内存中（CookieJar + 解析预览），TTL 10 分钟；成功导入或取消后立即销毁。学号、密码、验证码不会写入 `data/app-data.json`、备份文件或日志。

## 5. 错误映射与界面流程

- 验证码错误/过期：`CAPTCHA_INVALID`，字段 `captcha`，界面刷新验证码并保留学号。
- 账号或密码错误：`INVALID_CREDENTIALS`，字段 `password`。
- 会话过期：`SESSION_EXPIRED`，提示重新获取验证码登录。
- 无法识别课表：`TIMETABLE_NOT_FOUND` / `NO_PREVIEW`，提示检查账号和网络后重试。
- 网络超时/失败：`NETWORK_TIMEOUT` / `NETWORK_ERROR`（HTTP 502）。
- 界面两步：
  1. 学号、密码、验证码（图片点击刷新）→ 登录并识别课表；
  2. 显示“识别到 N 门课程 / M 条上课时间”+ 课程预览表 + 合并/覆盖单选 → 确认导入或取消。
- 关闭弹窗会调用 `/api/smartcourse/cancel` 清理会话；重新打开时密码框为空。

## 6. 脱敏测试夹具

- `tests/fixtures/smartcourse_timetable.json`：脱敏的课表响应，含 `lessonTimeConfigArray`、重复条目和 3 门不同课程（4 条上课时间）。
- `tests/test_course_import.py`：覆盖节次→时间、固定表回退、去重键、merge/overwrite、会话 TTL、验证码/密码错误、凭据不落盘、取消清理等。

## 7. 已知限制

- 真实登录和真实课表字段需要在有校园网账号/验证码的环境手动验收一次；本机自动化测试使用脱敏 fixture 和假会话。
- 第一版只导入课程（名称、星期、时间、地点、教师），不导入周次、单双周、考试、成绩等信息。
- 只支持公历每周重复的课程展示；不按周次动态变化，因此若同一门课不同周次时间不同，按接口返回的多条记录分别保存，由去重键区分。
