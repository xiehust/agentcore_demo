# stm agent-pack · 来源：§2.5（示例：V2 下哪些代码放在启动阶段、哪些放在 handler 里（依据 AWS 文档 runtime-v2-optimize 改写））
# 节选：否 · 完整版：- · parse_ok：true
import os, time
from bedrock_agentcore.runtime import BedrockAgentCoreApp

client = build_client()            # ① 启动阶段：建客户端并预热，会被写进快照
warm_up(client)
app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload, context):
    creds = get_credentials()       # ② 凭证在请求里获取，过期就刷新
    req_id = os.urandom(16).hex() # ③ 每个请求单独生成随机值
    now = time.time()               # ④ 取当前时间，不用快照时的时间
    ...

app.run()                         # ⑤ 从这里开始监听 8080，之后才会打快照
