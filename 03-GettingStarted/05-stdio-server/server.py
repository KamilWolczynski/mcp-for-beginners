import logging

from mcp.server import MCPServer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create the server
server = MCPServer("example-stdio-server")

@server.tool()
def get_greeting(name: str) -> str:
    """Generate a personalized greeting"""
    return f"Hello, {name}! Welcome to MCP stdio server."

@server.tool()
def calculate_sum(a: int, b: int) -> int:
    """Calculate the sum of two numbers"""
    return a + b

@server.tool()
def calculate_product(a: int, b: int) -> int:
    """Calculate the product of two numbers"""
    return a * b

@server.tool()
def get_server_info() -> dict:
    """Get information about this MCP server"""
    return {
        "server_name": "example-stdio-server",
        "version": "1.0.0",
        "transport": "stdio",
        "capabilities": ["tools"]
    }
@server.tool()
def guess_priority(text: str) -> str:
    """Guess ticket priority (high, medium, low) from keywords"""
    text = text.lower()
    high_words = ["down", "urgent", "cannot log in"]
    medium_words = ["can wait", "affects one user", "workaround exists"]
    logger.info(f"checking: {text}")

    for word in high_words:
        if word in text:
            return "high"

    for word in medium_words:
        if word in text:
            return "medium"
    
    return "low"


if __name__ == "__main__":
    # Run the server over the stdio transport
    server.run(transport="stdio")