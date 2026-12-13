"""Async Claude client for the local research tools."""

import sys
from pathlib import Path

from anthropic import AsyncAnthropic, APIError, APIStatusError, APITimeoutError
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def ask_server(server_file, user_question):
    """
    Ask Claude a question and let Claude use MCP tools from the server.
    """

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(server_file).resolve())],
        cwd=Path(server_file).resolve().parent
    )

    try:
        async with AsyncAnthropic(timeout=45.0, max_retries=0) as client:
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    return await run_conversation(client, session, user_question)
    except ExceptionGroup as exc:
        # AnyIO wraps exceptions raised inside MCP task groups.
        cause = exc
        while isinstance(cause, BaseExceptionGroup):
            cause = cause.exceptions[0]
        raise RuntimeError(f"MCP session failed: {cause}") from None


async def run_conversation(client, session, user_question):
    await session.initialize()
    tools = await session.list_tools()
    available_tools = [
        {"name": tool.name, "description": tool.description, "input_schema": tool.inputSchema}
        for tool in tools.tools
    ]
    messages = [{"role": "user", "content": user_question}]
    final_text_parts = []

    while True:
        try:
            response = await client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=1200,
                tools=available_tools,
                messages=messages,
            )
        # Keep raw SDK errors out of saved Jupyter tracebacks.
        except APITimeoutError:
            raise RuntimeError("Claude request timed out after 45 seconds.") from None
        except APIStatusError as exc:
            raise RuntimeError(f"Claude returned HTTP {exc.status_code}. Check credentials, model access and quota.") from None
        except APIError:
            raise RuntimeError("Claude request failed. Check network access and client configuration.") from None

        if response.stop_reason == "max_tokens":
            raise RuntimeError("Claude reached the token limit before completing the memo.")
        if response.stop_reason == "refusal":
            raise RuntimeError("Claude declined the memo request.")

        calls = [block for block in response.content if block.type == "tool_use"]
        final_text_parts.extend(block.text for block in response.content if block.type == "text")
        if not calls:
            if not any(block.type == "text" and block.text.strip() for block in response.content):
                raise RuntimeError("Claude returned no final memo text.")
            return "\n".join(final_text_parts)

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for call in calls:
            result = await session.call_tool(call.name, call.input)
            text = "\n".join(block.text for block in result.content if block.type == "text")
            if result.isError or not text:
                raise RuntimeError(f"Tool {call.name} failed: {text or 'no text returned'}")
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": text})
        messages.append({"role": "user", "content": results})
