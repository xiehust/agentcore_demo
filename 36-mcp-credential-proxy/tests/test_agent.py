"""Agent 入口的单元测试。运行时 SDK 用替身，只测我们自己的逻辑。"""
import asyncio
import logging
import sys
import types

import pytest

from conftest import load, make_jwt


class FakeAgent:
    events, error = [], None

    def __init__(self, **kw):
        self.messages = [*kw["messages"], {"role": "user"}]

    async def stream_async(self, _prompt):
        for e in self.events:
            yield e
        if self.error:
            raise self.error


class FakeMCP:
    def __init__(self, _transport):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def list_tools_sync(self):
        return []


@pytest.fixture
def agent(monkeypatch):
    def module(name, **attrs):
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, m)
    app = type("App", (), {"entrypoint": staticmethod(lambda f: f)})
    module("bedrock_agentcore")
    module("bedrock_agentcore.runtime", BedrockAgentCoreApp=app)
    module("mcp"), module("mcp.client"), module("mcp.client.streamable_http", streamable_http_client=None)
    module("strands", Agent=FakeAgent), module("strands.agent"), module("strands.models"), module("strands.tools")
    module("strands.agent.conversation_manager", SlidingWindowConversationManager=lambda **_: None)
    module("strands.models.bedrock", BedrockModel=lambda **_: None)
    module("strands.tools.mcp", MCPClient=FakeMCP)
    monkeypatch.setenv("GATEWAY_URL", "https://gw.test/mcp")
    monkeypatch.setenv("MODEL_ID", "m")
    monkeypatch.setattr(FakeAgent, "events", [{"data": "你好"}])
    monkeypatch.setattr(FakeAgent, "error", None)
    return load("agent/main.py", "agent_main")


def ask(agent, sub="alice", prompt="hi", auth=None):
    async def run():
        context = types.SimpleNamespace(request_headers={"Authorization": f"Bearer {make_jwt(sub)}" if auth is None else auth})
        return [e async for e in agent.invoke({"prompt": prompt}, context)]
    return asyncio.run(run())


def test_session_belongs_to_first_user(agent):
    assert ask(agent) == [{"type": "text", "text": "你好"}]
    history = list(agent.session["messages"])
    assert [e["type"] for e in ask(agent, "bob")] == ["error"]
    assert agent.session["owner"] == "alice" and agent.session["messages"] == history
    assert ask(agent)[0]["type"] == "text"


@pytest.mark.parametrize("kw", [{"auth": ""}, {"auth": "Basic x"}, {"prompt": " "}, {"prompt": None}])
def test_incomplete_request(agent, kw):
    assert [e["type"] for e in ask(agent, **kw)] == ["error"] and agent.session["owner"] is None


def test_failure_does_not_leak_details(agent, monkeypatch, caplog):
    monkeypatch.setattr(FakeAgent, "error", RuntimeError("header Authorization: Bearer secret-token"))
    with caplog.at_level(logging.INFO):
        events = ask(agent)
    assert events[-1]["type"] == "error"
    assert "secret-token" not in str(events) + caplog.text and "RuntimeError" in caplog.text


def test_tool_events_carry_code_but_not_content(agent, monkeypatch):
    result = {"toolUseId": "1", "status": "error", "content": [{"text": "[CREDENTIAL_NOT_BOUND] 说明文字"}]}
    monkeypatch.setattr(FakeAgent, "events", [{"message": {"content": [{"toolUse": {"toolUseId": "1", "name": "acme___list-orders"}}]}},
                                              {"message": {"content": [{"toolResult": result}]}}])
    assert ask(agent) == [{"type": "tool", "id": "1", "name": "acme___list-orders", "status": "running"},
                          {"type": "tool", "id": "1", "name": "acme___list-orders", "status": "error", "code": "CREDENTIAL_NOT_BOUND"}]
