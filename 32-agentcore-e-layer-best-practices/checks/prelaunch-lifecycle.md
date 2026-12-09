---
title: "上线前检查清单 · 生命周期"
type: check
id: agentcore-e-layer-best-practices.s12.check.prelaunch-lifecycle
chapter: s12
basis: recommendation
tags: [check]
source: ["§12"]
---

# <a id="agentcore-e-layer-best-practices.s12.check.prelaunch-lifecycle"></a>上线前检查清单 · 生命周期
`建议` · 来源：§12（从 Demo 到 10 万用户：AgentC…）
相关：另见：[空闲会话不被释放，产生额外成本（time_of_last_update 每次都设成当前时间）](../pitfalls/idle-session-not-released.md#agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released)、另见 §7.2、另见 §7.4、另见 §2.5、另见 §6.4、另见 §2.3 · 原表：[sec-12.tbl1](../tables/sec-12.tbl1.md) · 章节：[12 上线前检查清单](../topics/s12.md)
<!-- unit: agentcore-e-layer-best-practices.s12.check.prelaunch-lifecycle,agentcore-e-layer-best-practices.s7.pitfall.idle-session-not-released render: paraphrase -->
**方法**：逐项核对上线前检查清单的"生命周期"类检查项。

**预期结果**：/ping 的 time_of_last_update 只在状态变化时更新；阻塞操作不在 entrypoint 线程里，后台任务用 async task 登记；用户登出时 Stop 会话，发版后处理好仍在使用旧代码的活跃会话；V2 下随机值、时间、凭证都在 handler 里生成，120 秒内报告健康；V2 下首个请求要执行的程序（挂载工具、CLI）已经做了 page pin，并追踪过一次冷启动核对清单；7×24 场景下状态持续外置，长任务写检查点，可在新实例上以同一 Session ID 续跑。

**要交回的证据**：素材未写。

**失败时**：time_of_last_update 一项，按关联的"空闲会话不被释放"条目修正：只在 status 真正变化时更新 time_of_last_update，或者不返回这个字段，让平台自己跟踪；用 SDK 的，升级到最新版本；临时处理：对卡住的会话调用 StopRuntimeSession。其余检查项失败时的处理，素材未写。
