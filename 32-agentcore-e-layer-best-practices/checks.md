---
title: "验收：怎么确认做对了"
type: hub
---

# 验收：怎么确认做对了

一项检查一页，写明方法、预期结果、应交回的证据和失败时的处理。交付时按 index.md 的完成定义逐项交回证据。

- [maxLifetime 必须 ≥ idleRuntimeSessionTimeout](checks/max-lifetime-ge-idle.md#agentcore-e-layer-best-practices.s2.check.max-lifetime-ge-idle)
- [JWT 授权器：校验字段都配上](checks/jwt-authorizer-fields.md#agentcore-e-layer-best-practices.s3.check.jwt-authorizer-fields)
- [microVM 里再校验一次：本会话绑定的 sub 与本请求的 sub 一致](checks/microvm-sub-binding.md#agentcore-e-layer-best-practices.s3.check.microvm-sub-binding)
- [执行角色最小权限审查](checks/execution-role-least-privilege.md#agentcore-e-layer-best-practices.s4.check.execution-role-least-privilege)
- [执行角色 trust policy 带 aws:SourceAccount 和 aws:SourceArn（防 confused deputy）](checks/trust-policy-confused-deputy.md#agentcore-e-layer-best-practices.s4.check.trust-policy-confused-deputy)
- [容器以非 root 用户运行，需要 root 的初始化拆到单独进程](checks/non-root-container.md#agentcore-e-layer-best-practices.s4.check.non-root-container)
- [entrypoint 校验 prompt 是非空字符串](checks/prompt-type-validation.md#agentcore-e-layer-best-practices.s4.check.prompt-type-validation)
- [Runtime 网络配置检查（VPC、终端节点、安全组、localhost）](checks/network-checklist.md#agentcore-e-layer-best-practices.s4.check.network-checklist)
- [审计链路验收：能回答"谁、在什么时间、通过哪个会话、让 Agent 做了什么"](checks/audit-five-sources.md#agentcore-e-layer-best-practices.s5.check.audit-five-sources)
- [自带文件系统的挂载前提：同账号、同 VPC、同可用区、UID/GID 一致](checks/byo-fs-mount-prereqs.md#agentcore-e-layer-best-practices.s6.check.byo-fs-mount-prereqs)
- [每用户 AP 参考实现：端到端测试 33/33 通过](checks/per-user-ap-e2e-tests.md#agentcore-e-layer-best-practices.s6.check.per-user-ap-e2e-tests)：验证对象 [自建方案：每用户一个 S3 Files access point](tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point)
- [root 攻击测试：拿到 root 也只能看到自己的数据](checks/root-attack-test.md#agentcore-e-layer-best-practices.s6.check.root-attack-test)：验证对象 [每用户 access point 的隔离靠四层](reference/iam_policy.md#agentcore-e-layer-best-practices.s6.claim.four-layer-isolation)
- [凭证轮换 soak 测试：挂载一直可写](checks/credential-rotation-soak.md#agentcore-e-layer-best-practices.s6.check.credential-rotation-soak)：验证对象 [自建方案：每用户一个 S3 Files access point](tasks/per-user-s3files-access-point.md#agentcore-e-layer-best-practices.s6.recipe.per-user-s3files-access-point)
- [Code Interpreter 执行角色：只给指定 S3 前缀，trust policy 带 SourceAccount / SourceArn](checks/ci-execution-role-least-privilege.md#agentcore-e-layer-best-practices.s8.check.ci-execution-role-least-privilege)
- [录制桶按敏感数据管理：KMS 加密、访问控制、生命周期规则](checks/recording-bucket-sensitive.md#agentcore-e-layer-best-practices.s9.check.recording-bucket-sensitive)：验证对象 [录制和回放：自定义 Browser 记录 DOM、操作、日志、CDP 事件、网络请求并存到 S3](reference/feature.md#agentcore-e-layer-best-practices.s9.claim.browser-session-recording)
- [重连超过 5 分钟才提示中断；在途工具调用幂等或可从检查点继续（推断）](checks/reconnect-timeout-idempotent-tools.md#agentcore-e-layer-best-practices.s10.check.reconnect-timeout-idempotent-tools)
- [上线前检查清单 · 身份](checks/prelaunch-identity.md#agentcore-e-layer-best-practices.s12.check.prelaunch-identity)：验证对象 [企业身份：登录接企业 IdP，接入层从已认证身份确定 Session ID 并记录对应关系](reference/other.md#agentcore-e-layer-best-practices.s10.claim.enterprise-identity-session-mapping)
- [上线前检查清单 · 权限](checks/prelaunch-permissions.md#agentcore-e-layer-best-practices.s12.check.prelaunch-permissions)
- [上线前检查清单 · 网络](checks/prelaunch-network.md#agentcore-e-layer-best-practices.s12.check.prelaunch-network)
- [上线前检查清单 · 状态](checks/prelaunch-state.md#agentcore-e-layer-best-practices.s12.check.prelaunch-state)：验证对象 [持久化分层：microVM 全部丢失，也能恢复每一个用户的状态](reference/other.md#agentcore-e-layer-best-practices.s10.claim.persistence-layout)、[时序一：用户登录后的第一条消息（冷启动）](reference/behavior.md#agentcore-e-layer-best-practices.s10.claim.cold-start-sequence)
- [上线前检查清单 · 生命周期](checks/prelaunch-lifecycle.md#agentcore-e-layer-best-practices.s12.check.prelaunch-lifecycle)
- [上线前检查清单 · 工具](checks/prelaunch-tools.md#agentcore-e-layer-best-practices.s12.check.prelaunch-tools)：验证对象 [系统默认 aws.browser.v1 还是自定义 Browser](decisions/default-vs-custom-browser.md#agentcore-e-layer-best-practices.s9.decision.default-vs-custom-browser)、[多个用户共用一个 Browser profile，等于冒用他人身份](pitfalls/shared-browser-profile.md#agentcore-e-layer-best-practices.s9.pitfall.shared-browser-profile)
- [上线前检查清单 · 审计](checks/prelaunch-audit.md#agentcore-e-layer-best-practices.s12.check.prelaunch-audit)：验证对象 [审计：CloudTrail、CloudWatch、VPC Flow Logs、Browser…](reference/other.md#agentcore-e-layer-best-practices.s10.claim.audit-sources)
- [上线前检查清单 · 配额与成本](checks/prelaunch-quota-cost.md#agentcore-e-layer-best-practices.s12.check.prelaunch-quota-cost)：验证对象 [Runtime 平台版本 V1 还是 V2（成本视角）](decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost)
