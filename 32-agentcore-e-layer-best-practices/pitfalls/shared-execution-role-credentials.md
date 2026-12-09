---
title: "共享执行角色与明文第三方 Token：一次泄露波及全部用户"
type: pitfall
id: agentcore-e-layer-best-practices.s1.pitfall.shared-execution-role-credentials
chapter: s1
basis: recommendation
tags: [pitfall]
source: ["§1"]
---

# <a id="agentcore-e-layer-best-practices.s1.pitfall.shared-execution-role-credentials"></a>共享执行角色与明文第三方 Token：一次泄露波及全部用户
`建议` · 来源：§1（从 Demo 到 10 万用户：AgentC…）
相关：缓解措施：[执行角色按"VM 里任何代码都拿得到"来设计](../reference/feature.md#agentcore-e-layer-best-practices.s0.claim.execution-role-reachable-by-vm-code)、另见 §4、另见 §4.4 · 原表：[sec-1.tbl1](../tables/sec-1.tbl1.md) · 章节：[1 客户的问题：从 Demo 到上线需要补齐的 8 项能力](../topics/s1.md)
<!-- unit: agentcore-e-layer-best-practices.s1.pitfall.shared-execution-role-credentials,agentcore-e-layer-best-practices.s0.claim.execution-role-reachable-by-vm-code render: paraphrase -->
**现象**：执行角色由整个 Runtime 共享，VM 内任何代码均可获取，为其授予 S3 权限等同于每个用户都能读取所有人的数据；第三方 Token 写在配置、镜像或日志中，一次泄露波及全部用户
**原因**：单机 Agent 把 ~/.aws 与明文 Token 存于本机
**处理**：执行角色最小权限，用户数据使用按用户签发的凭证；第三方凭证托管，区分代表用户访问与 Agent 自主访问
