# stm agent-pack · 来源：§7.1（示例：正确的自定义 ping handler）
# 节选：否 · 完整版：- · parse_ok：true
import time, threading
_lock = threading.Lock()
_state = {"status": "Healthy", "changed": int(time.time())}

def set_status(s):                     # 后台任务开始或结束时调用
    with _lock:
        if _state["status"] != s:          # ① 只在状态变化时更新时间
            _state.update(status=s, changed=int(time.time()))

def ping():                            # GET /ping
    with _lock:
        return {"status": _state["status"],
                "time_of_last_update": _state["changed"]}   # ② 不要写 int(time.time())
