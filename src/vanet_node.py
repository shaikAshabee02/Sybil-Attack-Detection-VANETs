"""VANET node model representing a vehicle in the network."""

import uuid
import math
import random
from typing import List, Optional


class Position:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def distance_to(self, other: "Position") -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)

    def __repr__(self) -> str:
        return "({:.1f}, {:.1f})".format(self.x, self.y)


class VANETNode:
    """
    Represents a vehicle node in a Vehicular Ad-hoc Network.

    A node broadcasts beacon messages containing its claimed identity,
    position, speed, and direction. Sybil nodes share the same physical
    radio hardware but forge multiple distinct identities.
    """

    TRANSMISSION_RANGE = 150.0  # metres

    def __init__(
        self,
        node_id: Optional[str] = None,
        position: Optional[Position] = None,
        is_sybil: bool = False,
        sybil_parent_id: Optional[str] = None,
        speed: float = 0.0,
        direction: float = 0.0,
    ):
        self.node_id: str = node_id or str(uuid.uuid4())[:8]
        self.position: Position = position or Position(
            random.uniform(0, 1000), random.uniform(0, 1000)
        )
        self.is_sybil: bool = is_sybil
        self.sybil_parent_id: Optional[str] = sybil_parent_id
        self.speed: float = speed
        self.direction: float = direction  # degrees

        self.neighbors: List["VANETNode"] = []
        self.trust_score: float = 1.0
        self.pow_nonce: Optional[int] = None
        self.pow_hash: Optional[str] = None
        self.flagged_as_sybil: bool = False

    def move(self, dt: float = 1.0) -> None:
        """Update position using current speed and direction."""
        rad = math.radians(self.direction)
        self.position.x += self.speed * math.cos(rad) * dt
        self.position.y += self.speed * math.sin(rad) * dt
        self.position.x = max(0.0, min(1000.0, self.position.x))
        self.position.y = max(0.0, min(1000.0, self.position.y))

    def update_neighbors(self, all_nodes: List["VANETNode"]) -> None:
        """Update neighbor list based on transmission range."""
        self.neighbors = [
            n
            for n in all_nodes
            if n.node_id != self.node_id
            and self.position.distance_to(n.position) <= self.TRANSMISSION_RANGE
        ]

    def beacon(self) -> dict:
        """Construct a beacon message broadcast to neighbors."""
        return {
            "node_id": self.node_id,
            "position": (self.position.x, self.position.y),
            "speed": self.speed,
            "direction": self.direction,
            "pow_nonce": self.pow_nonce,
            "pow_hash": self.pow_hash,
        }

    def __repr__(self) -> str:
        tag = " [SYBIL]" if self.is_sybil else ""
        return f"Node({self.node_id}{tag}, pos={self.position})"
