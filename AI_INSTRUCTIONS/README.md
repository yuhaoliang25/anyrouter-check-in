# AI Instructions — AnyRouter Check-in

本目录是本项目 AI 工作指引入口。最高优先级目标和边界见根目录 [PROJECT_CHARTER.md](../PROJECT_CHARTER.md)。

## 接手必读

1. 阅读 [PROJECT_CHARTER.md](../PROJECT_CHARTER.md) 和 [README.md](../README.md)。
2. 阅读上游 [AI Collaboration Framework Charter](https://github.com/yuhaoliang25/ai-collaboration-framework/blob/main/PROJECT_CHARTER.md) 与 [AI Instructions](https://github.com/yuhaoliang25/ai-collaboration-framework/blob/main/AI_INSTRUCTIONS/README.md)；按当前任务加载上游规范。不得等待用户重复提醒。
3. 阅读 [HANDOFF.md](../HANDOFF.md)，检查当前状态、已知问题和下一步。
4. 检查代码、测试、近期提交和 workflow；不要把交接文档当作永远最新的代码事实。

## 项目专属要求

- AnyRouter 主目标域名是 `https://anyrouter.top`。不要把其他同名但不同域名的服务当成目标平台。
- 严格区分 NewAPI 上游规范与 AnyRouter 的实际部署/定制。上游文档只能说明上游行为，不能单独证明 AnyRouter 已部署相同版本。
- 认证失败时分别诊断：WAF、登录表单、登录响应、Refresh Cookie、Access Token、用户身份接口、签到接口。不要把所有问题归因于 `/api/user/self`。
- 不要把明文账号密码、Cookie、Refresh Token、Access Token、PAT、Webhook 或调试截图中的敏感值提交到 Git。
- 变更认证协议时增加自动化测试，并区分 mock/单元测试与 AnyRouter 真实环境验证。
- 尽可能保持 AgentRouter 和自定义 Provider 兼容；不要未经测试地把 AnyRouter 特例推广为所有 NewAPI 站点的默认行为。

## 调研与实现流程

1. 明确用户遇到的具体失败阶段和可观察证据。
2. 阅读目标代码与测试，确认实际请求、请求头、Cookie、响应解析和失败分支。
3. 优先查阅 NewAPI 对应版本的官方源码、文档与 release notes；再确认 AnyRouter 是否采用该行为。
4. 建立协议差异表，区分已证实、推断和待实测。
5. 设计最小兼容方案，优先隔离认证适配层。
6. 添加测试，运行相关测试与静态检查。
7. 有真实平台验证时记录时间、目标域名、接口、状态码和脱敏后的响应结构；不得记录凭据。
8. 更新 HANDOFF 与相关技术文档。

## 工具与框架反馈

按任务合理使用当前可用的 GitHub、网页搜索、专用插件、MCP 连接器和其他集成；先确认工具实际可用及权限范围。完成本项目工作后，按上游框架的 Framework Feedback 工作流判断是否有跨项目价值的经验需要反馈。
