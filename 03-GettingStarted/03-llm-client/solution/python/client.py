"""A provider-selected tool call, executed through a modern MCP client."""

import asyncio
from collections.abc import Awaitable, Callable
import json
import os
from pathlib import Path
import sys

from dotenv import load_dotenv
from mcp import Client, StdioServerParameters
from mcp.types import DiscoverResult
from openai import AsyncOpenAI


async def confirm_tool(name: str, arguments: dict) -> bool:
    """Ask for approval on an interactive terminal; otherwise deny the call."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return False
    details = json.dumps({"tool": name, "arguments": arguments}, ensure_ascii=True)
    reply = await asyncio.to_thread(input, f"Approve tool call {details}? [y/N] ")
    return reply.strip().lower() == "y"


async def answer(
    client: Client, provider: AsyncOpenAI, model: str, prompt: str,
    approve: Callable[[str, dict], Awaitable[bool]] = confirm_tool,
) -> str:
    """Keep running tools until the model gives a final answer"""

    # 1. Ask the MCP server which tools exist
    tools = (await client.list_tools()).tools

    # 2. Rewrap them in the shape OpenAI expects (inputSchema -> parameters)
    definitions = [
        {"type": "function", "function": {
            "name": tool.name,
            "description": tool.description or tool.name,
            "parameters": tool.input_schema,
        }}
        for tool in tools
    ]

    # 3. Allow-list: only these names may ever be executed
    allowed = {tool.name for tool in tools}

    # 4. The conversation history starts with the user's question
    messages = [{"role": "user", "content": prompt}]

    # 5. First question to the model, with the tool menu attached
    response = await provider.chat.completions.create(model=model, messages=messages, tools=definitions)
    message = response.choices[0].message

    # (the messages.append(...) line that was here moves into the loop, see 7)
    # messages.append(message.model_dump(exclude_none=True))

    # 6. Safety brake against a model that never stops asking for tools
    rounds_count = 0

    while message.tool_calls:
        # keep going as long as the model wants tools
        rounds_count += 1
        print(f"round {rounds_count}")
        if rounds_count > 4:
            raise RuntimeError("Too many tool rounds, stopping")

        # 7. Save the model's tool request in the history, every round,
        # so the tool results below reply to something the model can see

        messages.append(message.model_dump(exclude_none=True))

        # 8. Run every tool the model asked for this round

        for call in message.tool_calls:
            if call.type != "function" or call.function.name not in allowed:
                raise ValueError("Provider requested an unadvertised tool")
            
            arguments = json.loads(call.function.arguments)
            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a JSON object")
       
            if not await approve(call.function.name, arguments):
                raise PermissionError("Tool call was not approved")

            result = await client.call_tool(call.function.name, arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": call.id, # links this result to its request
                "content": result.model_dump_json(by_alias=True, exclude_none=True),
            })

        # 9. Ask the model again (once per round, AFTER all tools ran),
        #   with the updated history and the tool menu, so it can ask for more
        
        response = await provider.chat.completions.create(model=model, messages=messages, tools=definitions)
        message = response.choices[0].message
    if not message.content:
        raise RuntimeError("The provider returned no final answer")
    return message.content


async def run() -> None:
    load_dotenv(Path(__file__).with_name(".env"))
    parameters = StdioServerParameters(
        command=sys.executable, args=[str(Path(__file__).with_name("server.py"))],
    )
    async with AsyncOpenAI(
        base_url=os.environ["OPENAI_BASE_URL"],
        api_key=os.environ["OPENAI_API_KEY"],
    ) as provider, Client(parameters, mode="2026-07-28") as client:
        discovery = DiscoverResult.model_validate(await client.session.send_discover("2026-07-28"))
        client.session.adopt(discovery)
        question = input("your question")
        print(await answer(client, provider, os.environ["OPENAI_MODEL"], question))


if __name__ == "__main__":
    asyncio.run(run())
