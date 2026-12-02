# HANDOFF — AnyRouter Check-in

> 当前接续入口。新 AI 接手时先阅读 `PROJECT_CHARTER.md`、`README.md`、`AI_INSTRUCTIONS/README.md`，并主动读取上游 AI Collaboration Framework。

## 当前目标

修复 AnyRouter 基于 NewAPI 改版后，现有自动签到脚本认证失败的问题；保留多账号、WAF、AgentRouter、自定义 Provider、通知与 GitHub Actions 能力。

## 当前仓库基线

- 默认分支：`main`
- 主入口：`checkin.py`
- 浏览器认证：`utils/browser.py`
- Provider / 账号配置：`utils/config.py`
- 当前 AnyRouter 配置：`/api/user/self`、`/api/user/checkin`、WAF cookie 列表 `acw_tc`、`cdn_sec_tc`、`acw_sc__v2`
- 现有认证路径：邮箱密码通过真实浏览器登录；旧配置也支持 Cookie + `api_user`。

## 已完成的接手工作

- 阅读上游 AI Collaboration Framework Charter、AI Instructions、核心工作原则、长期项目工作流、搜索增强调研 Skill 与框架反馈工作流。
- 检查本项目文件树、README、核心登录/请求代码、Provider 配置、相关测试和 GitHub Actions workflow。
- 建立本项目 Charter 与 AI 指引入口，持久化上游框架发现链接。
- 完成 NewAPI 上游认证改版初步调查，见 [docs/research/2026-12-newapi-authentication.md](docs/research/2026-12-newapi-authentication.md)。

## 已确认的关键发现

NewAPI `v1.0.0-rc.52` 已采用短期 Bearer Access Token + HttpOnly Refresh Cookie。旧 `session` Cookie 不再用于面板认证，`New-Api-User` 不再是新版面板认证要求。`GET /api/user/self` 在该版本仍然存在；问题在认证方式而非简单的端点删除。

当前脚本在浏览器登录后只返回 cookies 和 api_user，关闭浏览器上下文后使用独立 httpx 请求，未传递 Bearer Access Token。这是后续独立 HTTP 请求可能存在的协议不兼容点，但不是 run 46552070126 在浏览器验证阶段失败的已证实原因。

## 尚未解决 / 需要实测

1. AnyRouter `anyrouter.top` 实际运行的 NewAPI 版本和认证改版覆盖范围。
2. 浏览器登录成功响应与 Refresh 接口的脱敏结构。
3. 已由 Actions run 46552070126 确认：当前失败发生在浏览器登录后的 `verify_browser_login()`；尚需确定具体 HTTP / 页面原因。
4. AnyRouter 签到路径是否仍为 `/api/user/sign_in`；上游 rc.52 路由表使用 `/api/user/checkin`，但 AnyRouter 可能定制。
5. Cookie-only 旧配置在新认证模式下的迁移策略。

## 建议的下一步

1. 取得一次开启 `DEBUG_MODE` 的运行日志，确认 self 请求、登录/refresh 请求状态码和最终页面状态；不得包含 Cookie / Token 值。截图默认关闭，除非另行显式允许。
2. 或在已登录浏览器 DevTools Network 中查看 `/api/user/login`、`/api/user/auth/refresh`、`/api/user/self`，仅记录响应字段结构与 Cookie 属性。
3. 根据证据实现新旧认证适配：新版捕获 Bearer 并传递给 HTTP 层；旧版保持兼容。
4. 增加测试，运行完整测试套件，再进行 AnyRouter 真实环境验证。
5. 验证后更新本文件和研究文档，并判断是否有经验值得反馈上游框架。

## 变更纪律

不要提交账号密码、Cookie、Refresh Token、Access Token、PAT、Webhook 或包含这些值的调试截图。没有真实站点验证前，不要宣称修复完成。


## 2026-12-01 Actions run evidence — run 46552070126

用户提供的 [GitHub Actions run](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46552070126)，已读取最新 attempt 2 的 job 日志。

- Run：`46552070126`，workflow `AnyRouter 自动签到`，run number 409，结论 failure。
- Job：`checkin`，job id `142330247203`。
- 执行环境安装、依赖安装、CloakBrowser 安装、代理启动均通过。
- 账号进入邮箱密码登录流程：`Attempting email/password login`。
- 随后等待浏览器登录验证；日志记录：`Verifying login via https://anyrouter.top/console and /api/user/self`。
- 最终明确失败：`Login failed - /api/user/self not verified`。
- 旧 session cookies 被有意拒绝作为 fallback：`Email/password login failed, will not use stale session cookies`。
- 本次 `DEBUG_MODE=false`，没有上传调试截图；日志没有给出 /api/user/self 的实际 HTTP 状态码、响应体、请求头或页面最终 URL。

### 对故障定位的修正

本次失败发生在 **浏览器登录后的 verify_browser_login 阶段**，尚未进入后续独立 HTTP 客户端的用户资料/签到请求阶段。因此，“HTTP 层没有携带 Bearer Access Token”仍是从代码和新版协议推导出的潜在第二个问题，但**不能解释本次运行直接观察到的失败位置**，也不能据此宣称已定位根因。

当前最直接的调查对象是浏览器中 `/api/user/self` 请求为何未被验证：可能是该请求返回非 200 / 非预期 JSON、请求没有发出、前端改为其他认证/刷新路径、监听时序/响应捕获失效，或页面仍停留在登录/WAF状态。现有日志无法区分这些情况。

### 下一步证据要求

诊断增强已在后续提交中实现，具体字段与安全边界见本文末尾的“脱敏诊断增强与测试”记录。下一次真实环境运行使用 `DEBUG_MODE=true`，并保持 `screenshots=false`；不要为了取得诊断信息而上传整页截图。

## 2026-12-01 — 脱敏诊断增强与测试

已在 `main` 提交以下改动：

- `utils/browser.py`
  - 删除原先直接打印 `/api/user/self` 完整 JSON 和原始响应正文的调试代码。
  - 仅在 `DEBUG_MODE=true` 时记录 `/api/user/login`、`/api/user/auth/refresh`、`/api/user/self` 的请求/响应诊断。
  - 响应日志只包含状态码、路径、Content-Type、JSON 顶层字段名、`data` 字段名、`success` 的布尔值/类型，以及 `message` 的类型和长度；不记录任何响应字段值。
  - 记录最终页面 URL（剥离 query/fragment）、页面标题和邮箱登录表单是否仍可见。
  - 不再调试输出用户 ID、用户名、原始异常消息或响应正文。
  - `DEBUG_MODE=false` 时仍正常解析 `/api/user/self`，不会改变正常认证流程。
- `.github/workflows/checkin.yml`
  - `debug` 输入现在只控制脱敏诊断日志。
  - 新增独立的 `screenshots` 输入，默认 false。
  - 浏览器整页截图必须同时开启 debug 和 screenshots；截图可能包含账户信息，排查时不应默认上传。
- `tests/test_browser_response_diagnostics.py`
  - 覆盖响应字段脱敏、关闭 debug 时仍正常解析、非 JSON 响应不读取/打印原文、截图显式 opt-in。
- `.github/workflows/tests.yml`
  - 新增 push / pull request 自动测试工作流。

### 自动化测试结果

- Workflow run: [Tests #1](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46603286179)
- Commit: `bb8cca8b7b41df4670b5358234b9e2c38bbdae65`
- 结果：**24 passed, 1 skipped**；job conclusion success。

### 下一步真实环境验证

在 GitHub Actions → AnyRouter 自动签到 → Run workflow 中：

1. `debug = true`
2. `screenshots = false`（保持默认）
3. 运行后查看日志中的 `[AUTH-DIAG]` 行。

重点观察：
- 是否有 `request endpoint=login`；
- 是否有 `request endpoint=refresh`；
- 是否有 `request endpoint=user-self`；
- 对应响应的状态码、Content-Type、字段结构；
- 最终页面是否仍显示邮箱登录表单。

本轮仅完成诊断与安全改进，**没有修改登录认证协议，也没有宣称 AnyRouter 登录已修复**。只有拿到新的真实运行证据后，才决定是否需要适配 Access Token / Refresh Cookie。

## 2026-12-01 — NewAPI Refresh 证据与认证适配

### 新的真实运行证据：run 46604172635

用户提供的 [Actions run 46604172635](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46604172635)：

- `/api/user/auth/refresh` 收到 POST，HTTP 200。
- JSON 顶层 `success=true`。
- `data` 包含 `access_expires_at`、`access_token`、`session`、`token_type`、`user`。
- 最终页面为 `/dashboard/overview`，标题 `Any Router`，邮箱登录表单不可见。
- 没有观察到 `/api/user/self` 请求。
- 原验证器只认可 `/api/user/self`，所以把已进入 Dashboard 的会话误判为登录失败。
- 本次日志中的 `CHECKIN_ALLOW_DEBUG_SCREENSHOTS=true`，且上传了两张整页截图 Artifact。说明本次 workflow dispatch 的 screenshots 输入实际上开启了。截图可能包含账户信息，后续诊断默认保持关闭，不要公开分享该 Artifact。

### 代码适配

已在 main 实现：

- `utils/browser.py`
  - 新增 `BrowserVerificationResult`，包含 profile、可选 Access Token 和 token type。
  - 新增 `_extract_refresh_auth()`：只接受 HTTP 200 响应中 `success=true`、存在 `data.user.id` 的 Refresh Bundle。
  - `verify_browser_login()` 现在优先从 `/api/user/auth/refresh` 的成功响应提取用户资料和 Access Token；旧版 `/api/user/self` 路径仍保留。
  - 不输出 Token、Cookie 或用户字段值。
- `checkin.py`
  - `BrowserLoginResult` 向后扩展 Access Token / token type。
  - 登录后把 Access Token 通过 `Authorization: Bearer ...` 传递给独立 HTTP 客户端的用户资料和签到请求。
  - 旧 Cookie-only 账号和旧版 user-self 验证路径仍保留。
  - 登录失败提示更新，不再把问题错误限定为 `/api/user/self`。

### 测试

- [Tests run 46604988004](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46604988004)
- Commit `9cd74b08e32a5e7fa89fb7d1826762fd2ef510c8`
- 结果：**27 passed, 1 skipped**。

随后又修正诊断来源标记和失败提示（提交见当前 main 历史）。最新改动也应由 CI 自动测试。

### 仍需真实环境验证

下一次 AnyRouter Actions 运行应：

1. `debug = true`
2. `screenshots = false`，务必保持关闭。
3. 观察是否出现 `login verified via refresh bundle` 和 `Bearer access token captured`。
4. 检查后续 `/api/user/self` 用户信息请求是否成功。
5. 检查 `/api/user/sign_in` 是否仍是 AnyRouter 实际签到端点，及其响应。

本轮实现的是基于真实 Refresh 响应的认证适配；**尚未证明后续用户资料与签到请求已成功，也未宣称签到修复完成**。上游 NewAPI 的 `/api/user/checkin` 与 AnyRouter 当前配置 `/api/user/sign_in` 仍需真实验证，不要仅凭上游版本推断而替换。

### 认证适配补充（严格校验与最新 CI）

- Refresh Bundle 只有同时满足 HTTP 200、`success=true`、`data.user.id` 存在、`data.access_token` 为非空字符串、`data.token_type` 为 Bearer，才作为新版登录验证结果；否则继续等待旧版 `/api/user/self` 路径，不会把不完整响应当成可用登录。
- 最新测试：[Tests run 46605276337](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46605276337)，**28 passed, 1 skipped**。覆盖缺少 access token 时拒绝 Refresh Bundle。
- 当前最新代码提交：`48e04cc32db64dca9edff78d2ff99dbffcdd6e32`。交接文档本次追加提交不改变代码。

## 2026-12-01 Actions run evidence — run 46605449529

用户提供的 [Actions run 46605449529](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46605449529)，已读取完整 checkin job 日志。

- Run #412，commit `3edf13dcb3bba9d04ac81f586f52c333d4a73018`，结论 failure。
- 浏览器收到 `POST /api/user/auth/refresh`，HTTP 200，`success=true`，`data` 包含 `access_token`、`token_type`、`user`、`session` 等字段。
- 日志确认 `login verified via refresh bundle`，并取得 Bearer Access Token。
- 后续余额查询成功（当前余额显示 $4070.71），因此独立 HTTP 客户端的 Bearer 认证已被目标站点接受。
- 手动签到请求返回 HTTP 404。当前代码构造的 URL 来自 AnyRouter 内置 `sign_in_path='/api/user/sign_in'`。
- 本次 `CHECKIN_ALLOW_DEBUG_SCREENSHOTS=true`，实际上传一个截图 Artifact。截图可能包含账户信息；后续请保持 screenshots=false。Workflow YAML 默认值仍是 false，本次是 dispatch 输入实际启用了截图，不是默认配置失效。

### 路由调查与修复决策

检查 NewAPI 官方 `v1.0.0-rc.52` 的 `router/api-router.go`：

- `selfRoute.POST("/checkin", middleware.TurnstileCheck(), controller.DoCheckin)`，完整路径为 `POST /api/user/checkin`。
- 该路由位于 `/api/user` 下的 `UserAuth` 保护组中。
- 该版本路由表没有 `/api/user/sign_in`。
- 本次 AnyRouter 返回的 Refresh Bundle 字段结构与该上游 AuthBundle 一致，说明它与该代 NewAPI 的协议高度吻合；但尚不能仅凭此断言目标站点未做路由定制。

因此，将内置 AnyRouter 的签到路径更新为 `/api/user/checkin`；自定义 Provider 的通用默认路径与 AgentRouter 配置不变。新增配置测试锁定该端点。下一次真实 Actions 运行是验证目标站点路由是否与上游一致的必要步骤。

### 当前状态

- 登录与 Bearer 认证：真实运行已验证成功。
- 用户资料查询：真实运行已验证成功。
- 签到接口：旧路径 404；代码已按上游路由证据切换至 `/api/user/checkin`，等待下一次真实运行确认。
- 不要将“代码路径已更新”描述为“签到已修复”。新版签到路由还经过 `TurnstileCheck` 中间件；若下一轮返回 4xx，应进一步检查其响应状态/安全挑战要求。


## 2026-12-01 — 用户确认新版签到端点实测成功

用户确认：第三轮修改后的真实运行已**成功完成签到**。这验证了内置 AnyRouter Provider 使用 `POST /api/user/checkin` 的适配方案。

至此，本次故障链的关键环节均已通过真实运行验证：
- 浏览器 Refresh Bundle 登录验证成功；
- 独立 HTTP 客户端的 Bearer Token 认证成功；
- 用户资料/余额查询成功；
- 切换到 `/api/user/checkin` 后，签到成功。

代码修复可视为完成。用户尚未在本条确认中附上成功运行的 Actions URL，因此此处记录为用户确认的实测结果，暂不填写未经核对的 run ID 或 HTTP 状态码。后续若取得该链接，可补充精确运行记录。

安全提醒：继续将 workflow 的 `screenshots` 保持为 false；普通脱敏 debug 日志足以支持后续排查。


## 2026-12-02 — AI 核验 Actions 成功运行（Run #413）

通过 GitHub REST API 查询仓库 runs，并按 workflow path 识别 `.github/workflows/checkin.yml`，确认：

- Run: [46608640787 — AnyRouter 自动签到 #413](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46608640787)
- 时间：2026-12-01 08:37:27 UTC 创建，08:39:23 UTC 结束
- 触发：`workflow_dispatch`
- Commit：`88fe58468ee418554f8da6d9141a29768fc7fd57`
- Job：`checkin`，job ID `142507824667`，结论 success
- 执行签到步骤成功；调试截图步骤 skipped（没有上传截图）。

### 关键日志证据

- `POST /api/user/auth/refresh` 返回 HTTP 200，`success=true`。
- 日志记录 `login verified via refresh bundle`，浏览器登录成功。
- 独立 HTTP 客户端执行签到，签到响应 HTTP 200。
- 日志明确记录 `Check-in successful!`。
- 统计结果 `Success: 1/1`，`All accounts check-in successful!`。
- 余额差额显示签到获得 `+$25.00`。

### 与失败 Run #412 的代码差异

对比 Run #412 的 commit `3edf13dcb3bba9d04ac81f586f52c333d4a73018` 与 Run #413 的 commit `88fe58468ee418554f8da6d9141a29768fc7fd57`：

- 两个 commit 之间只有一个提交。
- 该提交涉及 `HANDOFF.md`、`README.md`、认证研究文档、Provider 配置测试和 `utils/config.py`。
- `utils/config.py` 的 AnyRouter 内置签到路径由 `/api/user/sign_in` 改为 `/api/user/checkin`；通用自定义 Provider 默认值未因此改变。
- Run #412 对旧路径返回 HTTP 404；Run #413 对新路径返回 HTTP 200 并完成签到。

### 结论

**AnyRouter 新版认证与签到适配已经由真实 GitHub Actions 运行完整验证成功，不再是“等待下一次验证”。** 本次失败的直接原因是内置 AnyRouter Provider 使用了已失效的旧签到路由；切换至 `POST /api/user/checkin` 后成功。

安全方面：Run #413 未上传调试截图。后续仍建议保持 `screenshots=false`，普通脱敏 debug 日志足以用于一般诊断。
