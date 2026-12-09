---
title: "原表 sec-6.2.tbl1：自建方案：每用户一个 S3 Files access point"
type: table
source: ["§6.2"]
---

# 原表 sec-6.2.tbl1：自建方案：每用户一个 S3 Files access point

来源：§6.2 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[每用户 access point 的隔离靠四层](../reference/iam_policy.md#agentcore-e-layer-best-practices.s6.claim.four-layer-isolation)

| 层 | 机制 | 挡住什么 |
|---|---|---|
| 第 1 层：会话策略 | broker 签发的凭证只允许 `s3files:AccessPointArn == 本用户的 AP` | 拿着 alice 的凭证去挂 bob 的 AP |
| 第 2 层：文件系统策略 | 对没有经过 AP 的 `ClientMount` / `ClientWrite` / `ClientRootAccess` 显式 Deny | 绕过 AP 挂根目录、看到所有用户的数据。显式 Deny 优先于任何 Allow，即使有人误给某个角色加了权限也挂不上 |
| 第 3 层：执行角色零数据权限 | 执行角色没有任何 S3 或 S3 Files 权限，只能调用 broker、Bedrock、写日志 | VM 里的代码从 MMDS 拿到执行角色后，直接去读桶 |
| 第 4 层：agent 以非 root 运行 | uid 1000 + NoNewPrivs；microVM 绑定到第一个用户 | agent 读凭证文件、自己执行 mount、冒用别人的会话 |
