# HANDOFF — AnyRouter Check-in

> 当前接续入口。新 AI 接手时先阅读 `PROJECT_CHARTER.md`、`README.md`、`AI_INSTRUCTIONS/README.md`，并主动读取上游 AI Collaboration Framework。

## 当前目标

修复 AnyRouter 基于 NewAPI 改版后，现有自动签到脚本认证失败的问题；保留多账号、WAF、AgentRouter、自定义 Provider、通知与 GitHub Actions 能力。

## 当前仓库基线

- 默认分支：`main`
- 主入口：`checkin.py`
- 浏览器认证：`utils/browser.py`
- Provider / 账号配置：`utils/config.py`
- 当前 AnyRouter 配置：`/api/user/self`、`/api/user/sign_in`、WAF cookie 列表 `acw_tc`、`cdn_sec_tc`、`acw_sc__v2`
- 现有认证路径：邮箱密码通过真实浏览器登录；旧配置也支持 Cookie + `api_user`。

## 已完成的接手工作

- 阅读上游 AI Collaboration Framework Charter、AI Instructions、核心工作原则、长期项目工作流、搜索增强调研 Skill 与框架反馈工作流。
- 检查本项目文件树、README、核心登录/请求代码、Provider 配置、相关测试和 GitHub Actions workflow。
- 建立本项目 Charter 与 AI 指引入口，持久化上游框架发现链接。
- 完成 NewAPI 上游认证改版初步调查，见 [docs/research/2026-12-newapi-authentication.md](docs/research/2026-12-newapi-authentication.md)。

## 已确认的关键发现

NewAPI `v1.0.0-rc.52` 已采用短期 Bearer Access Token + HttpOnly Refresh Cookie。旧 `session` Cookie 不再用于面板认证，`New-Api-User` 不再是新版面板认证要求。`GET /api/user/self` 在该版本仍然存在；问题在认证方式而非简单的端点删除。

当前脚本在浏览器登录后只返回 cookies 和 api_user，关闭浏览器上下文后使用独立 httpx 请求，未传递 Bearer Access Token。这是明确的协议不兼容点。

## 尚未解决 / 需要实测

1. AnyRouter `anyrouter.top` 实际运行的 NewAPI 版本和认证改版覆盖范围。
2. 浏览器登录成功响应与 Refresh 接口的脱敏结构。
3. 当前失败是否发生在 `verify_browser_login()`，还是浏览器关闭后的 `get_user_info()` / 签到请求。
4. AnyRouter 签到路径是否仍为 `/api/user/sign_in`；上游 rc.52 路由表使用 `/api/user/checkin`，但 AnyRouter 可能定制。
5. Cookie-only 旧配置在新认证模式下的迁移策略。

## 建议的下一步

1. 取得一次 DEBUG_MODE 运行的脱敏日志，确认 self 请求状态码、登录/refresh 请求状态码与脚本失败位置；不得包含 Cookie / Token 值。
2. 或在已登录浏览器 DevTools Network 中查看 `/api/user/login`、`/api/user/auth/refresh`、`/api/user/self`，仅记录响应字段结构与 Cookie 属性。
3. 根据证据实现新旧认证适配：新版捕获 Bearer 并传递给 HTTP 层；旧版保持兼容。
4. 增加测试，运行完整测试套件，再进行 AnyRouter 真实环境验证。
5. 验证后更新本文件和研究文档，并判断是否有经验值得反馈上游框架。

## 变更纪律

不要提交账号密码、Cookie、Refresh Token、Access Token、PAT、Webhook 或包含这些值的调试截图。没有真实站点验证前，不要宣称修复完成。
