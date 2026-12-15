from typing import Optional
from pydantic import BaseModel, Field

#: The canonical shipment used in these examples. Every example uses this one.
CANONICAL_REF = "PL-4417"

class Shipment(BaseModel):
    """One shipment's current status."""
    ref: str = Field(description="The shipment reference, e.g. PL-4417.")
    status: str = Field(description="Current status in the carrier's own vocabulary.")
    location: str = Field(description="Where the shipment physically is right now.")
    estimated_delivery: Optional[str] = Field(
        default=None,
        alias="estimatedDelivery",
        description="ISO-8601 date, or null when the carrier has not committed to one.",
    )
    last_scan: str = Field(
        alias="lastScan",
        description="Last time the carrier reported movement. ISO-8601 timestamp.",
    )
    model_config = {"populate_by_name": True}

    def describe(self) ->str:
         """A human-readable one-liner, for a tool result's text content."""
         eta = self.estimated_delivery or "not yet committed"
         pretty_status = self.status.replace("_", " ")
         return (
            f"{self.ref} is {pretty_status} at {self.location}."
            f"Estimated delivery: {eta}."
         )

SHIPMENTS: dict[str, Shipment] = {
    "PL-4417": Shipment(
        ref="PL-4417",
        status="in_transit",
        location="Rotterdam distribution centre",
        estimatedDelivery="2026-09-14",
        lastScan="2026-09-10T06:12:00Z",
    ),
    "PL-4418": Shipment(
        ref="PL-4418",
        status="delivered",
        location="Signed for at reception",
        estimatedDelivery="2026-09-08",
        lastScan="2026-09-08T14:31:00Z",
    ),
    "PL-9002": Shipment(
        ref="PL-9002",
        status="held_at_customs",
        location="Felixstowe",
        estimatedDelivery=None,
        lastScan="2026-09-09T22:04:00Z",
    ),
}

def find_shipment(ref: str) -> Optional[Shipment]:
    return SHIPMENTS.get(ref.strip().upper())
