# stm agent-pack · 来源：§4.5（示例：校验 prompt 类型（文档原文））
# 节选：否 · 完整版：- · parse_ok：true
@app.entrypoint
def invoke(payload, context):
    user_message = payload.get("prompt", "")
    if not isinstance(user_message, str) or not user_message.strip():   # ①
        return {"error": "Invalid input: 'prompt' must be a non-empty string"}
    result = agent(user_message)
    return {"response": result.message}
