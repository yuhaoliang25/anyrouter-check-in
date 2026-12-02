# NewAPI 认证改版与 AnyRouter Check-in 兼容性调查

- 调查日期：2026-12-01
- 目标站点：`https://anyrouter.top`
- 项目仓库：`https://github.com/yuhaoliang25/anyrouter-check-in`
- 上游参考：`QuantumNous/new-api`，发布标签 `v1.0.0-rc.52`（2026-11-27）

## 1. 结论摘要

NewAPI 上游已经发布了重大面板认证改版：从旧式 `session` Cookie / `New-Api-User` 模式转为短期 Bearer Access Token + HttpOnly Refresh Cookie + 服务端登录 Session。

**这足以解释旧版脚本在继续只发送旧 Cookie 和 `new-api-user` 请求头时为什么可能无法访问面板 API。**

但必须区分两个层次：

- **已证实：** NewAPI `v1.0.0-rc.52` 的认证文档和源码采用新认证体系；旧 `session` Cookie 不再作为面板认证凭据，`New-Api-User` 不再参与面板认证。
- **尚未证实：** AnyRouter `anyrouter.top` 当前运行的具体 NewAPI 版本、是否完整采用该上游认证改版，以及是否对认证和签到接口做了额外定制。本次可读取的网页工具无法直接取得目标站点 API 的实际响应，因此不能把上游变化直接写成 AnyRouter 已部署的事实。

因此，修复应先验证 AnyRouter 的实际请求链，再实施兼容，不应仅凭上游变更盲目替换接口。

## 2. NewAPI 上游已确认的变化

在 NewAPI 官方仓库的 `v1.0.0-rc.52` 标签中，`docs/authentication.md` 明确规定：

- Access Token 是短期 JWT，默认有效期 15 分钟，通过 `Authorization: Bearer <token>` 发送。
- Refresh Token 是最长 30 天的随机不透明值，由 HttpOnly Cookie 持有。
- 通过 `POST /api/user/auth/refresh` 轮换 Refresh Token 并获取新的 Access Token。
- 旧 `session` Cookie 不再使用；升级后既有登录态失效，需要重新登录。
- 新面板认证不再要求 `New-Api-User`。
- 登录成功响应包含 `data.access_token`、`data.user` 和 `data.session`。

官方源码也确认：

- `POST /api/user/login` 返回 AuthBundle，其中包含 Access Token，并设置 Refresh Cookie。
- `GET /api/user/self` 仍然存在，仍由用户认证中间件保护，返回 `success: true` 和 `data` 用户资料。
- 因此，**`/api/user/self` 并没有在该上游版本中被删除；改变的是它所依赖的认证方式。**

来源：

1. [NewAPI v1.0.0-rc.52 — authentication.md](https://github.com/QuantumNous/new-api/blob/v1.0.0-rc.52/docs/authentication.md)
2. [NewAPI v1.0.0-rc.52 — router/api-router.go](https://github.com/QuantumNous/new-api/blob/v1.0.0-rc.52/router/api-router.go)
3. [NewAPI v1.0.0-rc.52 — controller/user.go](https://github.com/QuantumNous/new-api/blob/v1.0.0-rc.52/controller/user.go)
4. [NewAPI release v1.0.0-rc.52](https://github.com/QuantumNous/new-api/releases/tag/v1.0.0-rc.52)

## 3. 当前脚本与新版协议的具体差异

当前项目代码检查结果：

### 3.1 浏览器登录验证

`utils/browser.py`：

- `verify_browser_login()` 只监听 `/api/user/self`。
- `_parse_user_self_response()` 要求该响应 HTTP 200，并且 JSON 可解析。
- `_extract_user_profile()` 从 `data.id` 或顶层 `id` 提取用户身份。
- 没有专门捕获登录响应中的 `data.access_token`。

这意味着当前登录成功判定依赖浏览器随后发出的 self 请求；如果 AnyRouter 的前端认证流程、刷新行为或请求时序变化，脚本可能无法捕获预期响应。

### 3.2 浏览器上下文关闭后丢失短期 Access Token

`login_with_credentials()` 最终只返回：

- 浏览器 Cookie；
- 从用户资料中提取的 `api_user`。

`BrowserLoginResult` 当前也只有 `cookies` 和 `api_user` 两个字段。

随后 `run_check_in_requests()` 使用独立的 `httpx.Client` 发出用户资料与签到请求，只设置 Cookie 和可选的 `new-api-user` 请求头，没有携带 `Authorization: Bearer ...`。

**这是与新版 NewAPI 协议最明确的代码级不兼容点。** 即使浏览器内成功登录，后续独立 HTTP 请求也没有继承浏览器 SPA 内存中的 Access Token。

### 3.3 旧 Cookie 配置模式

README 仍将 `session` Cookie + `api_user` 作为兼容旧版的配置方式。若目标站点已切换到新版认证，这种配置不能仅靠补一个 `New-Api-User` 请求头恢复。

后续应决定是否支持从 Refresh Cookie 刷新 Access Token，或明确要求新版站点使用浏览器账号密码登录。不能把旧 `session` Cookie 误认为新版 Refresh Cookie。

### 3.4 签到端点也需要单独核对

当前 AnyRouter 内置配置使用：

- 用户资料：`GET /api/user/self`
- 签到：`POST /api/user/sign_in`

而 NewAPI `v1.0.0-rc.52` 上游路由表出现了 `POST /api/user/checkin`。AnyRouter 可能保留旧接口或自行定制，因此不能直接把签到路径改为上游路径；应在认证修复后用实际网络请求确认。

## 4. 初步修复方向

优先采用浏览器完成登录、HTTP 层复用认证凭据的方案：

1. 监听并解析登录成功响应，捕获 `data.access_token` 与 `data.user.id`。
2. 若前端通过 Refresh 流程恢复登录，也允许从 `/api/user/auth/refresh` 响应捕获最新 AuthBundle。
3. 将 Access Token 作为独立字段从浏览器登录结果传递到 HTTP 请求层。
4. 新版请求使用 `Authorization: Bearer <access_token>`；不要依赖旧 `session` Cookie 或 `New-Api-User` 完成认证。
5. 处理 15 分钟有效期：当前签到任务通常很短，可先在任务开始时刷新一次；若请求遇到明确的 Token 过期响应，再使用 Refresh Cookie 刷新并有限重试。
6. 旧版 NewAPI / OneAPI Provider 继续保留旧认证分支，避免破坏其他站点。
7. 将认证适配与签到业务逻辑分离，便于以后适配不同平台。

不要把 PAT 作为默认替代方案：新版 PAT 是带 scope 的独立凭据，是否允许调用 AnyRouter 的签到接口必须由目标站点路由权限确认。

## 5. 必须完成的 AnyRouter 实测

当前没有拿到 AnyRouter 实际响应，以下事项仍待验证：

- 登录页是否仍通过 `POST /api/user/login` 完成密码登录。
- 登录响应是否包含 `data.access_token` 与 `data.user.id`。
- 是否下发 Refresh Cookie，Cookie 名称、Path、SameSite 与 Secure 属性是什么（只记录属性，不记录值）。
- `POST /api/user/auth/refresh` 是否存在、是否要求 Origin / Referer，以及响应结构。
- `GET /api/user/self` 在仅有旧 `session` Cookie 时的状态码，与使用 Bearer 时的状态码。
- AnyRouter 的签到接口究竟仍是 `/api/user/sign_in`，还是已经变化。
- WAF cookies 是否仍需在浏览器中先获取，以及刷新接口是否也经过相同 WAF 保护。

推荐从浏览器 DevTools Network 或开启脚本 DEBUG_MODE 获取脱敏后的请求方法、路径、状态码、响应 JSON 结构和 Set-Cookie 属性。严禁复制实际 Cookie 或 Token 到聊天或仓库。

## 6. 目前的判断与停止边界

目前足以确定：脚本的 HTTP 请求层仍按旧认证模型工作，与 NewAPI rc.52 上游认证模型不兼容。

目前不足以确定：AnyRouter 的实际部署是否已完整切换到该模型，以及用户所见失败发生在浏览器登录验证阶段还是浏览器关闭后的 API 请求阶段。

在取得目标站点的脱敏请求证据前，不应宣称已完成 AnyRouter 兼容，也不应擅自修改签到端点或删除旧 Provider 兼容逻辑。


## 7. 2026-12-01 新的真实运行证据：认证已通，旧签到路由 404

Actions run [46605449529](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46605449529) 在提交 `3edf13dcb3bba9d04ac81f586f52c333d4a73018` 上执行：

- `POST /api/user/auth/refresh` 返回 HTTP 200，`success=true`，并包含 `data.access_token`、`data.token_type`、`data.user` 等字段。
- 日志明确记录 `login verified via refresh bundle`。
- 后续用户余额查询成功，说明独立 HTTP 客户端携带的 Bearer Token 已被 AnyRouter 接受。
- 随后的手动签到请求返回 HTTP 404。当前 AnyRouter 内置配置调用的是 `POST /api/user/sign_in`。

这次证据将故障边界进一步收窄：认证和用户资料 API 已经工作，当前失败发生在签到路由层，而不是 Token 传递层。

## 8. NewAPI rc.52 路由核对与代码调整

直接检查 NewAPI 官方标签 `v1.0.0-rc.52` 的 `router/api-router.go`：

- 用户认证路由组在 `/api/user` 下。
- 认证保护的 `selfRoute` 中明确注册 `GET /checkin` 和 `POST /checkin`。
- POST 路由绑定 `controller.DoCheckin`，并经过 `middleware.TurnstileCheck()`。
- 在该版本路由表中未发现旧的 `POST /api/user/sign_in`。

本次 AnyRouter Refresh Bundle 的结构与 rc.52 AuthBundle 相吻合。综合真实站点对旧路径返回 404 和上游路由定义，已将项目内置 AnyRouter 的签到路径改为 `/api/user/checkin`。自定义 Provider 的通用默认值仍保留 `/api/user/sign_in`，AgentRouter 的自动签到配置也未改动。

**证据等级：** 上游 NewAPI 的路由注册是直接源码证据；AnyRouter 的旧路径 404 是真实运行证据；目标站点的新路径是否可用仍需下一次真实运行验证。不能据此提前宣称签到成功。若新路径返回 Turnstile 相关 4xx，再根据脱敏响应元数据继续调查。

源码： [QuantumNous/new-api v1.0.0-rc.52 router/api-router.go](https://github.com/QuantumNous/new-api/blob/v1.0.0-rc.52/router/api-router.go)


## 9. 最终实测结果：新版签到端点成功

2026-12-01，用户确认第三轮代码修改后的 AnyRouter 真实运行已成功完成签到。

这验证了以下适配链：
1. 浏览器通过 `/api/user/auth/refresh` 获取有效 Refresh Bundle；
2. 从 Bundle 提取 Bearer Access Token；
3. 独立 HTTP 客户端使用 Bearer Token 成功访问用户资料接口；
4. AnyRouter 内置 Provider 改用 `POST /api/user/checkin` 后，签到成功。

因此，AnyRouter 内置 Provider 的新版认证与签到路径适配已获得真实环境成功验证。自定义 Provider 的通用默认签到路径和 AgentRouter 配置未因此改变。

**记录边界：** 用户最初确认成功时未附 Actions URL；后续已通过 GitHub REST API 找到并读取成功 Run #413 的完整 Job 日志，精确运行证据见第 10 节。


## 10. 2026-12-01 实际成功运行：Run #413

后续通过 GitHub REST API 查询仓库 Actions runs，并从返回记录中按 workflow path 确认最新的 AnyRouter 签到 workflow 运行：

- [AnyRouter 自动签到 #413](https://github.com/yuhaoliang25/anyrouter-check-in/actions/runs/46608640787)
- Run ID：`46608640787`
- Commit：`88fe58468ee418554f8da6d9141a29768fc7fd57`
- Job ID：`142507824667`
- 结论：success

完整 Job 日志提供了直接证据：

- Refresh 接口 HTTP 200，`success=true`，登录验证通过。
- 签到请求返回 HTTP 200。
- 日志输出 `Check-in successful!`。
- 统计为 `Success: 1/1`，全部账号签到成功。
- 本次签到奖励为 +$25.00。
- 调试截图步骤 skipped，没有上传截图。

Run #413 使用的 commit 与失败 Run #412（`3edf13d`）之间只有一个提交。该提交将 AnyRouter 内置配置的签到路径从 `/api/user/sign_in` 改为 `/api/user/checkin`，并同步更新配置测试与文档。失败运行旧路径返回 404，成功运行新路径返回 200。

**最终结论：** 故障已定位并修复：AnyRouter 内置 Provider 的签到端点过时。NewAPI rc.52 路由证据给出了候选新路径，Run #413 的真实 HTTP 200 和签到奖励则完成了目标站点实测验证。认证适配与签到端点适配均已验证成功。
