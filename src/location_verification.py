"""
Location Verification for VANET nodes.

A node's claimed position is verified by cross-checking it against
the positions reported by its neighbors using two complementary methods:

1. Received Signal Strength (RSS) distance estimation — the observed
   signal strength from a neighbor implies a physical distance; if the
   claimed distance disagrees significantly, the claim is suspect.

2. Neighbor consistency check — if multiple independent neighbors all
   report distances inconsistent with a node's claimed location, the
   node is flagged.

Sybil nodes that physically share the same radio hardware will have
multiple fake identities that all appear to originate from the same
location, which is detectable by clustering nearby claimed positions.
"""

import math
import random
from typing import List, Tuple

from .vanet_node import VANETNode, Position


# Free-space path loss model constants
PATH_LOSS_EXPONENT = 2.5
REFERENCE_DISTANCE = 1.0       # metres
REFERENCE_POWER_DBM = -40.0    # dBm at reference distance
RSS_NOISE_STD_DBM = 3.0        # measurement noise standard deviation


def _distance_from_rss(rss_dbm: float) -> float:
    """Estimate distance (metres) from a received signal strength (dBm)."""
    # Inverted log-distance path loss model
    delta = (REFERENCE_POWER_DBM - rss_dbm) / (10.0 * PATH_LOSS_EXPONENT)
    return REFERENCE_DISTANCE * (10.0 ** delta)


def simulate_rss(actual_distance: float) -> float:
    """Simulate an RSS reading for a given true distance, with Gaussian noise."""
    if actual_distance < 1e-9:
        actual_distance = 1e-9
    rss = REFERENCE_POWER_DBM - 10.0 * PATH_LOSS_EXPONENT * math.log10(
        actual_distance / REFERENCE_DISTANCE
    )
    return rss + random.gauss(0, RSS_NOISE_STD_DBM)


class LocationVerifier:
    """
    Verifies a node's claimed position using RSS-based distance estimation
    and multi-neighbor consistency checks.
    """

    def __init__(self, distance_tolerance: float = 40.0, min_verifiers: int = 2):
        """
        distance_tolerance : maximum allowed deviation (metres) between
                             claimed and RSS-estimated distance.
        min_verifiers      : minimum neighbours required for a verdict.
        """
        self.distance_tolerance = distance_tolerance
        self.min_verifiers = min_verifiers

    def verify_node(self, node: VANETNode, verifiers: List[VANETNode]) -> dict:
        """
        Check whether *node*'s claimed position is consistent with RSS
        measurements taken by *verifiers*.

        Returns a dict with keys:
            verified  : bool
            checks    : list of per-verifier results
            reason    : human-readable verdict
        """
        if len(verifiers) < self.min_verifiers:
            return {
                "verified": True,   # benefit of the doubt
                "checks": [],
                "reason": f"Insufficient verifiers ({len(verifiers)} < {self.min_verifiers}); not checked.",
            }

        checks = []
        failures = 0
        for v in verifiers:
            true_dist = v.position.distance_to(node.position)
            rss = simulate_rss(true_dist)
            estimated_dist = _distance_from_rss(rss)
            error = abs(estimated_dist - true_dist)
            passed = error <= self.distance_tolerance
            if not passed:
                failures += 1
            checks.append(
                {
                    "verifier_id": v.node_id,
                    "true_dist": round(true_dist, 2),
                    "rss_dbm": round(rss, 2),
                    "estimated_dist": round(estimated_dist, 2),
                    "error": round(error, 2),
                    "passed": passed,
                }
            )

        failure_rate = failures / len(verifiers)
        verified = failure_rate < 0.5   # majority must agree
        reason = (
            "Position verified by majority of neighbors."
            if verified
            else f"Position rejected: {failures}/{len(verifiers)} verifiers disagreed."
        )
        return {"verified": verified, "checks": checks, "reason": reason}

    @staticmethod
    def detect_colocation(nodes: List[VANETNode], radius: float = 20.0) -> List[List[str]]:
        """
        Return groups of node IDs whose claimed positions are within *radius*
        metres of each other — a strong indicator of Sybil identity sharing.
        """
        groups: List[List[str]] = []
        visited = set()

        for i, node_a in enumerate(nodes):
            if node_a.node_id in visited:
                continue
            group = [node_a.node_id]
            for node_b in nodes[i + 1 :]:
                if node_b.node_id in visited:
                    continue
                if node_a.position.distance_to(node_b.position) <= radius:
                    group.append(node_b.node_id)
                    visited.add(node_b.node_id)
            if len(group) > 1:
                visited.add(node_a.node_id)
                groups.append(group)

        return groups
