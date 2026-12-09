---
title: "参考：价格（`price`）"
type: reference
kind: price
---

# 参考：价格（`price`）

<!-- unit: agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2,agentcore-e-layer-best-practices.s9.claim.profile-storage-billing,agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases,agentcore-e-layer-best-practices.s11.claim.billing-granularity,agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices,agentcore-e-layer-best-practices.s11.claim.v2-committed-baseline-price,agentcore-e-layer-best-practices.s11.claim.browser-code-interpreter-billing,agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing,agentcore-e-layer-best-practices.s11.claim.session-storage-pricing,agentcore-e-layer-best-practices.s11.claim.pricing-page-examples render: paraphrase -->
表中价格和计费规则变化较快，单价表只对 us-east-1 且标有核实日期，使用前先复核。Session storage 在公开预览期间不收费，GA 价格未公布。

## 总表

| 名称 | 值 | 适用 | 依据 | 来源 |
|---|---|---|---|---|
| [AgentCore 按用量计费](#agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2) | `billing_granularity`=`秒`、`v2_idle_memory_reclaim_s`=`120`、`compute_saving_vs_ec2`=`约 60%–80%` | Runtime V2 | `官方` `易变：使用前复核` | s0-1 |
| [Browser profile 存储](#agentcore-e-layer-best-practices.s9.claim.profile-storage-billing) | `S3 Standard` |  | `官方` `易变：使用前复核` | §9.3、§11.1 |
| [AgentCore microVM 按消耗计费](#agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases) | `execution`=`按实际用到的 vCPU 计费`、`io_wait`=`CPU 为 0、内存继续计费`、`idle_v1`=`内存按工作集计费`、`idle_v2`=`空闲 120 秒后回收空闲内存`、`stopped`=`0` |  | `官方` `易变：使用前复核` | §11 |
| [AgentCore microVM 计费粒度](#agentcore-e-layer-best-practices.s11.claim.billing-granularity) | `granularity`=`per-second`、`minimum_seconds`=`1`、`minimum_memory_mb`=`128`、`v2_idle_reclaim_seconds`=`120` |  | `官方` `易变：使用前复核` | §11 |
| [AgentCore 计算单价](#agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices) | `runtime_v2_vcpu_h`=`0.1276`、`runtime_v2_gb_h`=`0.0169`、`runtime_v1_vcpu_h`=`0.0895`、`runtime_v1_gb_h`=`0.00945`、`browser_vcpu_h`=`0.0895`、`browser_gb_h`=`0.00945`、`code_interpreter_vcpu_h`=`0.0895`、`code_interpreter_gb_h`=`0.00945` | us-east-1 | `官方` `易变：使用前复核` | §11.1、§11.3 |
| [Runtime microVM V2 committed baseline](#agentcore-e-layer-best-practices.s11.claim.v2-committed-baseline-price) | `vcpu_hour_usd`=`0.0997`、`gb_hour_usd`=`0.0132`、`discount_vs_on_demand`=`0.219` | us-east-1、Runtime V2 | `官方` `易变：使用前复核` | §11.1 |
| [Browser / Code Interpreter 计费规则](#agentcore-e-layer-best-practices.s11.claim.browser-code-interpreter-billing) |  |  | `官方` `易变：使用前复核` | §11.1 |
| [Runtime Instances](#agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing) | `management_fee_ratio`=`0.12`、`management_fee_ratio_g_family`=`0.078`、`billing_unit`=`实例小时`、`minimum`=`约 1 分钟` | us-east-1 | `官方` `易变：使用前复核` | §11.1 |
| [Session storage](#agentcore-e-layer-best-practices.s11.claim.session-storage-pricing) | `0` |  | `官方` `preview` `易变：使用前复核` | §11.1、§6.1 |
| [AWS 价格页算例](#agentcore-e-layer-best-practices.s11.claim.pricing-page-examples) | `v2_customer_service_session_usd`=`0.006703`、`v2_1m_sessions_month_usd`=`6703`、`browser_session_usd`=`0.012267`、`code_interpreter_execution_usd`=`0.003647` |  | `官方` `易变：使用前复核` | §11.2 |

## 条目

### <a id="agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2"></a>AgentCore 按用量计费
`官方` `易变：使用前复核` · 来源：s0-1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28 · 适用：Runtime V2
值：`billing_granularity`=`秒`、`v2_idle_memory_reclaim_s`=`120`、`compute_saving_vs_ec2`=`约 60%–80%` · 相关：另见 §11、缓解：[每用户一台常驻主机：用户量大时成本过高，资源长期闲置](../pitfalls/always-on-host-per-user-cost.md#agentcore-e-layer-best-practices.s1.pitfall.always-on-host-per-user-cost) · 章节：[0 一页结论](../topics/s0.md)
<!-- unit: agentcore-e-layer-best-practices.s0.claim.pay-per-use-vs-ec2 render: verbatim -->
AgentCore 按秒计费，Agent 等模型返回、等工具调用时 CPU 不计费，V2 空闲 120 秒后回收内存；按 V2 价格重算，两个典型场景的计算费用比每用户一台常驻 EC2 低约 60%–80%，具体取决于 EC2 怎么选型。

### <a id="agentcore-e-layer-best-practices.s9.claim.profile-storage-billing"></a>Browser profile 存储
`官方` `易变：使用前复核` · 来源：§9.3、§11.1（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
值：`S3 Standard` · 原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 章节：[9 Browser 企业化](../topics/s9.md)
<!-- unit: agentcore-e-layer-best-practices.s9.claim.profile-storage-billing render: verbatim -->
profile 里的 cookie 按网站设定的有效期过期；profile 存在 S3，按 S3 Standard 的价格计费。

### <a id="agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases"></a>AgentCore microVM 按消耗计费
`官方` `易变：使用前复核` · 来源：§11（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28
值：`execution`=`按实际用到的 vCPU 计费`、`io_wait`=`CPU 为 0、内存继续计费`、`idle_v1`=`内存按工作集计费`、`idle_v2`=`空闲 120 秒后回收空闲内存`、`stopped`=`0` · 被引用于：[计费粒度：按秒计费、最少 1 秒，从 microVM 就绪到会话终止，内存最少按 128 MB…](price.md#agentcore-e-layer-best-practices.s11.claim.billing-granularity)、[怎么写代码才能真正省钱：省钱做法一览](other.md#agentcore-e-layer-best-practices.s11.claim.cost-saving-practices) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases render: verbatim -->
单机 Agent 搬到 EC2 上，最常见的做法是每个用户一台常驻实例，按峰值配置、24 小时开机，可 Agent 大部分时间在等模型返回、等工具调用、等用户输入。AgentCore microVM 按会话里实际消耗的 CPU 和内存计费：执行阶段按实际用到的 vCPU 计费；I/O 等待（等模型流式返回、等外部 API、等数据库）时 CPU 计费降为 0、内存继续计费，这是和常驻 EC2 最大的区别；空闲时 V1 内存一直按工作集计费，V2 在空闲 120 秒后回收空闲内存；空闲超时或显式 Stop 之后费用为 0。

### <a id="agentcore-e-layer-best-practices.s11.claim.billing-granularity"></a>AgentCore microVM 计费粒度
`官方` `易变：使用前复核` · 来源：§11（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28
值：`granularity`=`per-second`、`minimum_seconds`=`1`、`minimum_memory_mb`=`128`、`v2_idle_reclaim_seconds`=`120` · 相关：另见：[计费：microVM 按会话实际消耗的 CPU 和内存付费，四个阶段各自怎么计](price.md#agentcore-e-layer-best-practices.s11.claim.consumption-billing-phases) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.billing-granularity render: verbatim -->
按秒计费，最少 1 秒；计费从 microVM 就绪开始，经过初始化、处理、空闲，直到会话终止；包含系统开销；内存最少按 128 MB 计。V2 在整个会话中持续回收已释放的内存，空闲 120 秒后自动回收空闲内存。

### <a id="agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices"></a>AgentCore 计算单价
`官方` `易变：使用前复核` · 来源：§11.1、§11.3（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1
值：`runtime_v2_vcpu_h`=`0.1276`、`runtime_v2_gb_h`=`0.0169`、`runtime_v1_vcpu_h`=`0.0895`、`runtime_v1_gb_h`=`0.00945`、`browser_vcpu_h`=`0.0895`、`browser_gb_h`=`0.00945`、`code_interpreter_vcpu_h`=`0.0895`、`code_interpreter_gb_h`=`0.00945` · 原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 被引用于：[Runtime 平台版本 V1 还是 V2（成本视角）](../decisions/runtime-v1-vs-v2-cost.md#agentcore-e-layer-best-practices.s11.decision.runtime-v1-vs-v2-cost) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.agentcore-unit-prices render: verbatim -->
§11.1 的表列出 us-east-1 的 AgentCore 计算单价（2026-10-28 核实）：Runtime microVM V2 按量 $0.1276 / vCPU-h、$0.0169 / GB-h（Price List API：Runtime:Consumption-based:vCPU-v2 / Memory-v2）；Runtime microVM V1、Browser、Code Interpreter 都是 $0.0895 / vCPU-h、$0.00945 / GB-h。

### <a id="agentcore-e-layer-best-practices.s11.claim.v2-committed-baseline-price"></a>Runtime microVM V2 committed baseline
`官方` `易变：使用前复核` · 来源：§11.1（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1、Runtime V2 · 失效条件：committed baseline 上线并出现在 Price List API 里
值：`vcpu_hour_usd`=`0.0997`、`gb_hour_usd`=`0.0132`、`discount_vs_on_demand`=`0.219` · 原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.v2-committed-baseline-price render: verbatim -->
Runtime microVM V2 的 committed baseline 单价是 $0.0997 / vCPU-h、$0.0132 / GB-h，比按量低 21.9%；价格页写"launching by October 2026"，核实时 Price List API 里还没有这一项。

### <a id="agentcore-e-layer-best-practices.s11.claim.browser-code-interpreter-billing"></a>Browser / Code Interpreter 计费规则
`官方` `易变：使用前复核` · 来源：§11.1（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28
原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.browser-code-interpreter-billing render: verbatim -->
Browser 的内存按截至每一秒的峰值计；没有其他后台进程时，I/O 等待和空闲不计费；profile 按 S3 Standard 计费。Code Interpreter 的计费规则同 Browser。

### <a id="agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing"></a>Runtime Instances
`官方` `易变：使用前复核` · 来源：§11.1（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 适用：us-east-1
值：`management_fee_ratio`=`0.12`、`management_fee_ratio_g_family`=`0.078`、`billing_unit`=`实例小时`、`minimum`=`约 1 分钟` · 原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 被引用于：[持续高负载的长任务：按量 microVM 还是 Runtime Instances + Sav…](../decisions/consumption-vs-instances.md#agentcore-e-layer-best-practices.s11.decision.consumption-vs-instances) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.runtime-instances-pricing render: verbatim -->
Runtime Instances 按 EC2 按需价 + 管理费计费：管理费是 EC2 公开按需价的 12%，G 系列（含 gr6）为 7.8%；按实例小时计，最少约 1 分钟；Savings Plans、预留实例、按需容量预留（ODCR）适用于 EC2 部分，不适用于管理费；EBS 卷在会话停止期间也计费。

### <a id="agentcore-e-layer-best-practices.s11.claim.session-storage-pricing"></a>Session storage
`官方` `preview` `易变：使用前复核` · 来源：§11.1、§6.1（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28 · 失效条件：Session storage GA 并公布价格
值：`0` · 原表：[sec-11.1.tbl1](../tables/sec-11.1.tbl1.md) · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.session-storage-pricing render: verbatim -->
Session storage 公开预览期间不收费，GA 后的价格未公布。

### <a id="agentcore-e-layer-best-practices.s11.claim.pricing-page-examples"></a>AWS 价格页算例
`官方` `易变：使用前复核` · 来源：§11.2（从 Demo 到 10 万用户：AgentC…） · 核对于 2026-10-28
值：`v2_customer_service_session_usd`=`0.006703`、`v2_1m_sessions_month_usd`=`6703`、`browser_session_usd`=`0.012267`、`code_interpreter_execution_usd`=`0.003647` · 章节：[11 计费：按实际消耗付费](../topics/s11.md)
<!-- unit: agentcore-e-layer-best-practices.s11.claim.pricing-page-examples render: verbatim -->
AWS 价格页的例子：V2 一个客服会话（10 分钟会话里 CPU 活跃 60 秒）$0.006703，100 万个会话 $6,703 / 月；一次 Browser 会话 $0.012267；一次 Code Interpreter 执行 $0.003647。

## 相关原表

- [sec-11.1.tbl1](../tables/sec-11.1.tbl1.md)：价格（us-east-1，2026-10-28 核实）
