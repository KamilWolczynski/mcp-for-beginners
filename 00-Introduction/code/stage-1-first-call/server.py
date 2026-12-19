import sys
from typing import Annotated

from pydantic import Field
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcpa_demo import Shipment, find_shipment

server = MCPServer(name="shipment-tracker", version="1.0.0")

@server.tool(
    description=(
        "Look up the current status of a shipment by its reference. "
        "Returns the status, the shipment's current location, and the "
        "estimated delivery date when the carrier has committed to one."
    )
)

async def get_shipment_status(
    ref: Annotated[
        str,
        Field(
            pattern=r"^[Pp][lL]-\d{4}$",
            description=(
                "The shipment reference to look up, for example PL-4417. "
                "Case-insensitive. This is the only thing the tool needs."
            ),
        ),
    ],
    ctx: Context,
) -> Shipment:
    # Log the lookup to stderr so protocol messages on stdout remain clean.
    print(f"[shipment-tracker] lookup {ref}", file=sys.stderr)

    shipment = find_shipment(ref)
    if shipment is None:
        raise ToolError(
            f"No shipment found with reference {ref}. "
            "This demo knows about PL-4417, PL-4418 and PL-9002."
        )
    return shipment

if __name__ == "__main__":
    print("shipment-tracker ready on stdio", file=sys.stderr)
    server.run("stdio")