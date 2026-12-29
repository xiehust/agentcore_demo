"""
Run from the repository root:
    uv run examples/snippets/clients/streamable_basic.py
"""

import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# Cognito access token (JWT) for the runtime's inbound auth
token = os.environ["ACCESS_TOKEN"]
# https://bedrock-agentcore.<region>.amazonaws.com/runtimes/<url-encoded ARN>/invocations?qualifier=DEFAULT
url = os.environ["MCP_URL"]
async def main():
    # Connect to a streamable HTTP server
    async with streamablehttp_client(
        # "http://127.0.0.1:8000/mcp"
         url, headers={"Authorization": f"Bearer {token}"}        
                                     ) as (
        read_stream,
        write_stream,
        _,
    ):
        # Create a session using the client streams
        async with ClientSession(read_stream, write_stream) as session:
            # Initialize the connection
            await session.initialize()
            # List available tools
            tools = await session.list_tools()
            print(f"Available tools: {[tool.name for tool in tools.tools]}")


if __name__ == "__main__":
    asyncio.run(main())