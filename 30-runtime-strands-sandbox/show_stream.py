"""Read `agentcore invoke` SSE output from stdin and print the assembled assistant text.

The template agent streams Bedrock ConverseStream events (`data: {"event": {...}}`). This joins the
text deltas and prints one line per tool call, so the reply is readable.

Usage: agentcore invoke ... | python3 show_stream.py
"""
import json
import sys

text = []
for line in sys.stdin:
    line = line.strip()
    if not line.startswith("data: "):
        if line.startswith("status="):
            print(f"\n[{line.split()[0]}]")
        continue
    try:
        event = json.loads(line[len("data: "):]).get("event", {})
    except (json.JSONDecodeError, AttributeError):
        continue
    start = event.get("contentBlockStart", {}).get("start", {})
    if "toolUse" in start:
        text.append(f"\n[tool call] {start['toolUse'].get('name')}\n")
    delta = event.get("contentBlockDelta", {}).get("delta", {})
    if "text" in delta:
        text.append(delta["text"])
    elif "toolUse" in delta:
        text.append(delta["toolUse"].get("input", ""))
print("".join(text))
