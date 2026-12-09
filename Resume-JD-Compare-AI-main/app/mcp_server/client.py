import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

server_params = StdioServerParameters(
    command=sys.executable,
    args=["-m", "app.mcp_server.server"],
)


async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Available MCP tools:", [t.name for t in tools.tools])
            resources = await session.list_resources()
            print("Available MCP resources:", [r.uri for r in resources.resources])
            prompts = await session.list_prompts()
            print("Available MCP prompts:", [p.name for p in prompts.prompts])


if __name__ == "__main__":
    asyncio.run(main())
