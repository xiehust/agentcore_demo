---
title: "参考代码"
type: code-index
---

# 参考代码

从素材原样复制的代码。节选的代码不能直接运行；完整版的位置见「完整版」一栏。JSON 等不支持注释的文件，来源信息只记在本索引里。

| 文件 | 语言 | 来源 | 节选 | 完整版 | parse_ok | 说明 |
|---|---|---|---|---|---|---|
| [sec-2.5.code1.py](sec-2.5.code1.py) | python | §2.5 | 否 | - | true | 示例：V2 下哪些代码放在启动阶段、哪些放在 handler 里（依据 AWS 文档 runtime-v2-optim… |
| [sec-3.2.code1.json](sec-3.2.code1.json) | json | §3.2 | 否 | - | false | 示例：JWT 授权器配置，只允许指定的 Gateway 调用（依据 AWS 文档 runtime-oauth） |
| [sec-3.4.code1.json](sec-3.4.code1.json) | json | §3.4 | 否 | - | true | 示例：在不需要 user-id 委托的 Runtime 上显式拒绝（文档原文） |
| [sec-4.1.code1.json](sec-4.1.code1.json) | json | §4.1 | 否 | - | false | 示例：执行角色 trust policy，防 confused deputy（文档原文） |
| [sec-4.5.code1.py](sec-4.5.code1.py) | python | §4.5 | 否 | - | true | 示例：校验 prompt 类型（文档原文） |
| [sec-6.2.code1.py](sec-6.2.code1.py) | python | §6.2 | 否 | - | false | 核心配置：会话策略和文件系统策略（摘自 [R4] broker/handler.py 与 infra/infra.ya… |
| [sec-6.4.code1.py](sec-6.4.code1.py) | python | §6.4 | 否 | - | true | 核心代码：pinner 的页面锁定循环（通用示意实现） |
| [sec-7.1.code1.py](sec-7.1.code1.py) | python | §7.1 | 否 | - | true | 示例：正确的自定义 ping handler |
