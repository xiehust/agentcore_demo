---
title: "写在 microVM 本地文件里的日志会随 microVM 一起消失"
type: pitfall
id: agentcore-e-layer-best-practices.s5.pitfall.microvm-local-logs-lost
chapter: s5
basis: recommendation
tags: [pitfall, severity-medium]
source: ["§5"]
---

# <a id="agentcore-e-layer-best-practices.s5.pitfall.microvm-local-logs-lost"></a>写在 microVM 本地文件里的日志会随 microVM 一起消失
`严重度：中` `建议` · 来源：§5（从 Demo 到 10 万用户：AgentC…） · 上游：[R4](../sources.md#agentcore-e-layer-best-practices:R4)
章节：[5 企业特征三：审计](../topics/s5.md)
<!-- unit: agentcore-e-layer-best-practices.s5.pitfall.microvm-local-logs-lost render: paraphrase -->
**现象**：写到 microVM 本地文件的日志会随 microVM 一起消失
**原因**：日志只写在 microVM 本地文件里，没有送出 microVM
**处理**：把 sidecar 进程的日志都转发到 stdout，由平台送进 CloudWatch；执行环境要保证日志不在 microVM 里丢失
