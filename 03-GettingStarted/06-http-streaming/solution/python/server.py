"""Stateless MCP Streamable HTTP with request-scoped progress."""

import asyncio

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.transport_security import TransportSecuritySettings

mcp = MCPServer("File processing")
security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["127.0.0.1:*", "localhost:*"],
    allowed_origins=["http://127.0.0.1:*", "http://localhost:*"],
)


@mcp.tool()
async def process_files(message: str, ctx: Context) -> dict[str, object]:
    """Simulate processing three files and stream increasing progress."""
    files = [f"file_{index}.txt" for index in range(1, 4)]
    for completed, name in enumerate(files, 1):
        await asyncio.sleep(0.05)
        await ctx.report_progress(completed, total=len(files), message=f"Processed {name}")
    return {"files": files, "message": message}


def guess_priority(text: str) -> str:
    """Guess ticket priority (high, medium, low) from keywords"""
    text = text.lower()
    high_words = ["down", "urgent", "cannot log in"]
    medium_words = ["can wait", "affects one user", "workaround exists"]
    for word in high_words:
        if word in text:
            return "high"

    for word in medium_words:
        if word in text:
            return "medium"
    
    return "low"

@mcp.tool()
async def triage_batch(ctx: Context) -> list[str]:
    """Guess priority for a batch of tickets, reporting progress"""
    tickets = ["the server is down", "printer jam, workaround exists", "new mouse please"]
    results = []
    for i, ticket in enumerate(tickets, start=1):
        priority = guess_priority(ticket)
        results.append(f"{ticket}: {priority}")
        await ctx.report_progress(i, total=len(tickets), message=f"ticket {i} of {len(tickets)}: {priority}")
    return results

app = mcp.streamable_http_app(
    stateless_http=True, transport_security=security, host="127.0.0.1",
)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
