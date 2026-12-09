---
title: "原表 sec-6.3.tbl1：生产化补充"
type: table
source: ["§6.3"]
---

# 原表 sec-6.3.tbl1：生产化补充

来源：§6.3 · 从 Demo 到 10 万用户：AgentC…

引用本表的条目：[SQLite 不要放在 NFS（S3 Files / EFS）上](../pitfalls/sqlite-on-nfs.md#agentcore-e-layer-best-practices.s6.pitfall.sqlite-on-nfs)、[新旧两台 microVM 同时写同一个副本](../pitfalls/dual-microvm-writers.md#agentcore-e-layer-best-practices.s6.pitfall.dual-microvm-writers)、[同一个用户开了多个并发会话，同名文件互相覆盖](../pitfalls/concurrent-sessions-same-ap.md#agentcore-e-layer-best-practices.s6.pitfall.concurrent-sessions-same-ap)、[V2 快照恢复后首次挂载慢（冷读文件）](../pitfalls/v2-first-mount-slow.md#agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow)、[对话历史依赖 microVM 里的数据库，实例没了对话列表也没了](../pitfalls/chat-history-in-microvm.md#agentcore-e-layer-best-practices.s6.pitfall.chat-history-in-microvm)、[写完马上用预签名 URL 下载，返回 403 或 404](../pitfalls/presigned-url-after-write.md#agentcore-e-layer-best-practices.s6.pitfall.presigned-url-after-write)

| 问题 | 为什么会发生 | 建议做法 |
|---|---|---|
| **SQLite 不要放在 NFS 上** | SQLite 的 WAL 模式依赖共享内存，AWS 文档写明不能用在网络文件系统上，放在 S3 Files 或 EFS 上会损坏数据库 | 数据库放在 microVM 本地盘，用 Litestream 持续把 WAL 复制到 S3，放在挂载点看不到的前缀下。冷启动时先恢复数据库，**恢复完成之前不提供服务**，否则 Agent 会在空库上写数据，Litestream 再把空库上传，覆盖掉真实的副本 |
| **新旧两台 microVM 同时写同一个副本** | 会话恢复时，旧实例可能还没完全退出，新实例已经起来了 | 在 S3 上放一个单写者锁，防止旧实例用旧数据覆盖新数据 |
| **同一个用户开了多个并发会话** | 两台 microVM 挂同一个 AP，同名文件会互相覆盖 | 后端保证一个用户同一时间只有一个活跃会话（[3.3](§3.3)），或者在用户目录下按会话分子目录 |
| **V2 快照恢复后首次挂载慢** | 平台打快照前会清空页缓存，恢复后挂载工具的文件要从快照盘冷读 | 开端口之前把这些文件 mmap 住，让它们随内存进快照（page pin），见 [6.4](§6.4) |
| **对话历史** | microVM 里的数据库没了，对话列表也跟着没了 | 对话历史以 DynamoDB（或 Memory）为准，不依赖 microVM 里的缓存。实例全部丢失后，也能重建对话 |
| **写完马上用预签名 URL 下载，返回 403 或 404** | S3 Files 停止写入约 60 秒后才同步到 S3 桶 | 下载加重试和退避；兜底方案是直接从文件系统读 |
