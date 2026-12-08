
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# Configure connection to ResumePilot MCP server
server_params = StdioServerParameters(
    command=sys.executable,
    args=["-m", "backend.mcp_server.server"],
)


async def main():

    print("Connecting to ResumePilot MCP server...")

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            # 1. Initialize MCP connection
            await session.initialize()

            print("\nConnected successfully!")

            # 2. Discover available tools
            tools = await session.list_tools()

            print("\nAvailable MCP tools:")

            for tool in tools.tools:
                print(f"- {tool.name}: {tool.description}")

            # 3. Discover available resources
            resources = await session.list_resources()

            print("\nAvailable MCP resources:")

            for resource in resources.resources:
                print(f"- {resource.uri}")

            # 4. Read architecture resource
            architecture = await session.read_resource(
                "resumepilot://architecture"
            )

            print("\nResumePilot Architecture:")

            for item in architecture.contents:
                if hasattr(item, "text"):
                    print(item.text)

            # 5. Test resume evidence search
            print("\nTesting resume evidence search...")

            result = await session.call_tool(
                "search_resume_evidence",
                arguments={
                    "candidate_id": "test-candidate",
                    "query": "Python",
                    "limit": 3,
                },
            )

            print("\nMCP Evidence Search Result:")

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            if result.isError:
                print("\nEvidence search returned an error.")

            # 6. Test candidate profile retrieval
            print("\nTesting candidate profile retrieval...")

            profile_result = await session.call_tool(
                "get_candidate_profile_tool",
                arguments={
                    "candidate_id": "91c97ce1-e679-45c3-a7f8-6cdc968c917f"
                },
            )

            print("\nCandidate Profile Result:")

            for item in profile_result.content:
                if hasattr(item, "text"):
                    print(item.text)

            if profile_result.isError:
                print("\nProfile retrieval returned an error.")

                        # Discover MCP prompts
            print("\nAvailable MCP prompts:")

            prompts = await session.list_prompts()

            for prompt in prompts.prompts:
                print(f"- {prompt.name}: {prompt.description}")

            # Test MCP prompt retrieval
            print("\nTesting MCP prompt retrieval...")

            prompt_result = await session.get_prompt(
                "resume_evidence_analysis",
                arguments={
                    "requirement": "Python programming experience"
                },
            )

            for message in prompt_result.messages:
                print("\nPrompt content:")
                print(message.content.text)


if __name__ == "__main__":
    asyncio.run(main())
