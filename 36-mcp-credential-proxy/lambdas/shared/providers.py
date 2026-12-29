"""Provider 注册表：工具名前缀 `<target>___` 决定用谁的凭证、写哪些 header、放行哪些工具。

新增 provider 时在这里加一项，并在 deploy.py 里给对应 target 设置 allowedRequestHeaders。
"""
from dataclasses import dataclass

SEPARATOR = "___"


@dataclass(frozen=True)
class Provider:
    name: str
    title: str
    kind: str                     # static_key | feishu_oauth
    credential_header: str
    tools: tuple[str, ...]
    fixed_headers: tuple[tuple[str, str], ...] = ()

    @property
    def headers(self) -> tuple[str, ...]:
        """该 provider 会写的全部 header；target 白名单必须与它完全一致。"""
        return (self.credential_header, *(k for k, _ in self.fixed_headers))


FEISHU_TOOLS = ("search-doc", "fetch-doc")
PROVIDERS = {
    p.name: p for p in (
        Provider("feishu", "飞书云文档", "feishu_oauth", "X-Lark-MCP-UAT", FEISHU_TOOLS,
                 (("X-Lark-MCP-Allowed-Tools", ",".join(FEISHU_TOOLS)),)),
        Provider("acme", "Acme 订单服务", "static_key", "X-Api-Key", ("list-orders", "get-order")),
    )
}


def route(tool_name):
    """返回 (provider, tool)；前缀未知或工具不在白名单时返回 None。大小写敏感，不做任何容错。"""
    if not isinstance(tool_name, str):
        return None
    target, sep, tool = tool_name.partition(SEPARATOR)
    provider = PROVIDERS.get(target)
    if not sep or provider is None or tool not in provider.tools:
        return None
    return provider, tool
