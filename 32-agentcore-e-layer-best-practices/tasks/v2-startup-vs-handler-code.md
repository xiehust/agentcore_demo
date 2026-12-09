---
title: "V2 代码结构：启动阶段建客户端并预热，每请求不同的值放进 handler"
type: task
id: agentcore-e-layer-best-practices.s2.recipe.v2-startup-vs-handler-code
chapter: s2
basis: official
tags: [task]
source: ["§2.5"]
---

# <a id="agentcore-e-layer-best-practices.s2.recipe.v2-startup-vs-handler-code"></a>V2 代码结构：启动阶段建客户端并预热，每请求不同的值放进 handler
`官方` · 来源：§2.5（从 Demo 到 10 万用户：AgentC…） · 适用：Runtime V2
相关：属于：[平台版本 V2（platformVersion）](../concepts/platform-version-v2-snapshot.md#agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot)、缓解：[V2 下在启动阶段生成的随机数、时间、凭证会被写进快照](../pitfalls/v2-startup-values-frozen.md#agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen) · 代码：[sec-2.5.code1.py](../code/sec-2.5.code1.py) · 章节：[2 底座：用户会话与 microVM 一对一](../topics/s2.md)
<!-- unit: agentcore-e-layer-best-practices.s2.recipe.v2-startup-vs-handler-code,agentcore-e-layer-best-practices.s2.concept.platform-version-v2-snapshot,agentcore-e-layer-best-practices.s2.pitfall.v2-startup-values-frozen render: paraphrase -->
**目标**：按 V2 快照规则组织 Agent 代码，分清哪些放在启动阶段、哪些放在 handler 里。

**步骤**：
1. 启动阶段建客户端并预热（这些会被写进快照），再创建 BedrockAgentCoreApp。
2. 在 @app.entrypoint 的 handler 里获取凭证（过期就刷新）、每个请求单独生成随机值、取当前时间。
3. 最后调用 app.run()。

**怎么验证**：素材没有写如何验证快照行为符合预期（素材未给出验证方法）。

## 代码与验证

### 步骤 1 · [sec-2.5.code1.py](../code/sec-2.5.code1.py) 第 4–6 行

```python
client = build_client()            # ① 启动阶段：建客户端并预热，会被写进快照
warm_up(client)
app = BedrockAgentCoreApp()
```

### 步骤 2 · [sec-2.5.code1.py](../code/sec-2.5.code1.py) 第 8–13 行

```python
@app.entrypoint
def invoke(payload, context):
    creds = get_credentials()       # ② 凭证在请求里获取，过期就刷新
    req_id = os.urandom(16).hex() # ③ 每个请求单独生成随机值
    now = time.time()               # ④ 取当前时间，不用快照时的时间
    ...
```

### 步骤 3 · [sec-2.5.code1.py](../code/sec-2.5.code1.py) 第 15–15 行

```python
app.run()                         # ⑤ 从这里开始监听 8080，之后才会打快照
```
