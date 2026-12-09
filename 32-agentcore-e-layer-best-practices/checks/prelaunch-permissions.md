---
title: "上线前检查清单 · 权限"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-permissions
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-permissions"></a>上线前检查清单 · 权限
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见 §4.1、另见 §4、另见 §4.2、另见 §4.3、另见 §4.4、另见 §4.5 · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-permissions render: paraphrase -->
**方法**：逐项核对上线前检查清单的"权限"类检查项。

**预期结果**：执行角色是自己维护的最小权限角色，不是 CLI 默认生成的，Resource 写的是具体 ARN；执行角色上没有任何能读到某个用户数据的权限；trust policy 有 aws:SourceAccount 和 aws:SourceArn；requireMMDSV2 = true 已经显式写在 IaC 里；InvokeAgentRuntimeCommand / …Shell 只授予了可信主体，JWT 入站的 Runtime 已评估用户能否直连命令接口；第三方凭证在 Identity 或 Secrets Manager 里，不在镜像和环境变量里，容器以非 root 运行；entrypoint 校验 prompt 是字符串，并剔除 toolUse 块。

**要交回的证据**：素材未写。**失败时**：素材未写。
