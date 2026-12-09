---
title: "任务：按任务实现"
type: hub
---

# 任务：按任务实现

一个任务一页：目标、前提、步骤、产出和验证，步骤引用的原代码贴在正文下面。

- [V2 代码结构：启动阶段建客户端并预热，每请求不同的值放进 handler](tasks/v2-startup-vs-handler-code.md#agentcore-e-layer-best-practices.s2.recipe.v2-startup-vs-handler-code)：按 V2 快照规则组织 Agent 代码，哪些放在启动阶段、哪些放在 handler 里
- [配置 JWT 授权器，只允许指定的 Gateway 调用](tasks/jwt-authorizer-gateway-only.md#agentcore-e-layer-best-practices.s3.recipe.jwt-authorizer-gateway-only)：在 authorizerConfiguration.customJWTAuthorizer 里配好 discovery、client 和允许的 Gateway，让直接调用 Runtime 的请求被拒绝
- [自建方案：每用户一个 S3 Files access point](tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point)：让 Agent 的文件数据同时做到：在客户自己的 S3、按用户隔离、跨会话（跨 microVM）长期保留
- [V2 冷启动：将冷启动所需文件保留在快照中（page pin）](tasks/v2-page-pin.md#agentcore-e-layer-best-practices.s6.recipe.v2-page-pin)：让首个请求要执行的程序和要读的文件内容随内存进入 V2 快照，恢复后挂载、执行工具时直接命中内存
- [用 Router Lambda 异步自调用，把"收消息"和"处理消息"拆开](tasks/async-self-invoke.md#agentcore-e-layer-best-practices.s7.recipe.async-self-invoke)：在 IM webhook 的等待时间内返回 200，Agent 的冷启动和处理放到异步调用里完成
- [Code Interpreter 调用链路：开会话 → 执行 → 访问数据 → 返回结果 → 停会话 → 审计](tasks/code-interpreter-session-flow.md#agentcore-e-layer-best-practices.s8.recipe.code-interpreter-session-flow)：让 Runtime 里的 Agent 在 Code Interpreter 会话里执行模型生成的代码，并把结果交回模型继续推理
