# PROJECT CHARTER — AnyRouter Check-in

> 本文件是本项目的权威目标与约束。新接手的 AI 必须先阅读本文件、README 和 AI 指引，再检查代码与当前状态。

## 1. 项目使命

维护一个可靠、可配置的多账号自动签到工具，主要服务于 AnyRouter（`https://anyrouter.top`），同时保留对 AgentRouter 及其他兼容平台的扩展能力。

本项目的核心价值是：在不要求用户每天手动操作的前提下，可靠完成账号认证、签到、余额读取与结果通知，并能在上游平台升级后及时适配。

## 2. 成功标准

- 能使用受支持的认证方式稳定识别账号身份。
- 能正确处理目标平台的 WAF / 浏览器验证要求。
- 能按平台实际接口完成签到，并准确识别已签到、成功和失败。
- 多账号相互隔离；单账号失败不应无故中断其他账号。
- 保留现有通知、代理、GitHub Actions 定时执行和本地开发能力。
- 认证失败、接口变化和网络故障能够被区分诊断，而不是统一报成“登录失败”。
- 重要实现、平台兼容性结论、验证方式和当前状态沉淀在仓库中，便于其他 AI 接续。

## 3. 范围与非目标

### 范围

- AnyRouter 的浏览器登录、认证凭据提取与 API 调用。
- AgentRouter 与可配置 NewAPI / OneAPI 兼容 Provider。
- WAF cookies、HTTP 请求、签到、余额查询、通知和自动化工作流。
- 对上游认证/API 改版的调查、兼容实现与回归测试。

### 非目标

- 不绕过账号权限、验证码或平台安全控制；需要用户交互的验证应明确处理。
- 不保存、打印或提交明文密码、Cookie、Refresh Token、Access Token、PAT、Webhook 等秘密。
- 不为追求“通用兼容”而牺牲 AnyRouter 这一主要目标的可靠性。
- 不在缺乏真实证据时声称某个接口、认证流程或平台版本已得到验证。

## 4. 关键工程原则

- 认证机制与业务接口分离：登录、刷新、身份确认、签到和余额读取应有清晰边界。
- 兼容性基于真实协议证据：区分 NewAPI 上游行为与 AnyRouter 自身定制，不把上游文档直接等同于 AnyRouter 实际部署。
- 认证凭据按最小必要原则使用；短期令牌过期时应刷新或重新认证，不应静默降级为无认证请求。
- 对不同 HTTP 状态码和响应体给出可操作的诊断；日志不得泄露凭据。
- 通过单元测试覆盖协议解析、凭据选择和失败分支；真实平台验证必须单独标记。
- 变更应尽量保持现有账号配置和其他 Provider 的向后兼容。

## 5. 上游协作框架（必读）

本项目采用 [AI Collaboration Framework](https://github.com/yuhaoliang25/ai-collaboration-framework) 作为跨项目人机协作方法论。

新接手本仓库的 AI / Agent 必须主动读取上游当前版本，不得等待用户在每次新对话中重复提醒：

1. 阅读上游 [PROJECT_CHARTER.md](https://github.com/yuhaoliang25/ai-collaboration-framework/blob/main/PROJECT_CHARTER.md)。
2. 阅读上游 [AI_INSTRUCTIONS/README.md](https://github.com/yuhaoliang25/ai-collaboration-framework/blob/main/AI_INSTRUCTIONS/README.md)。
3. 按任务加载相关规范，尤其是核心工作原则、长期项目工作流程、搜索增强调研 Skill 和框架反馈工作流。
4. 上游框架规定协作方法；本文件和本仓库文档规定 AnyRouter Check-in 的项目事实、目标与技术约束。

用户只需在本项目初始化时提出一次采用上游框架的要求。此后每位 AI 都必须从本仓库发现上游并主动读取。

## 6. 维护与交接

- 先检查现有实现和历史约束，再修改代码。
- 重要调研结论、协议差异、设计决策和验证结果应写入仓库。
- 完成项目维护后，判断是否有跨项目经验值得反馈到上游框架。
- 结束工作时说明改动、验证、未验证事项、风险和下一步。
