"""
Sybil Detector — combines Proof-of-Work and Location Verification.

Detection pipeline per node:
  1. PoW check   — reject nodes whose puzzle solution is invalid.
  2. Location check — reject nodes whose claimed position is inconsistent
                      with RSS measurements from their neighbors.
  3. Co-location check — flag groups of nodes sharing the same physical space
                         as a probable Sybil cluster.

A node is labeled a Sybil if it fails PoW *or* location verification *or*
belongs to a co-located cluster with more than one member.
"""

from typing import List, Dict, Tuple

from .vanet_node import VANETNode
from .proof_of_work import ProofOfWork
from .location_verification import LocationVerifier


class SybilDetector:
    def __init__(
        self,
        pow_difficulty: int = 4,
        distance_tolerance: float = 40.0,
        min_verifiers: int = 2,
        colocation_radius: float = 20.0,
    ):
        self.pow = ProofOfWork(difficulty=pow_difficulty)
        self.loc_verifier = LocationVerifier(
            distance_tolerance=distance_tolerance,
            min_verifiers=min_verifiers,
        )
        self.colocation_radius = colocation_radius

    def run(self, nodes: List[VANETNode]) -> Dict[str, dict]:
        """
        Run the full detection pipeline over *nodes*.

        Returns a mapping of node_id → result dict with keys:
            sybil_detected : bool
            pow_valid      : bool
            location_valid : bool
            in_cluster     : bool
            details        : dict
        """
        results: Dict[str, dict] = {}

        # --- Step 1: PoW validation ---
        pow_results = self._check_pow(nodes)

        # --- Step 2: Location verification ---
        loc_results = self._check_locations(nodes)

        # --- Step 3: Co-location clustering ---
        colocation_groups = self.loc_verifier.detect_colocation(
            nodes, radius=self.colocation_radius
        )
        clustered_ids = {nid for group in colocation_groups for nid in group}

        for node in nodes:
            nid = node.node_id
            pow_valid = pow_results.get(nid, True)
            loc_result = loc_results.get(nid, {"verified": True, "reason": "not checked"})
            loc_valid = loc_result["verified"]
            in_cluster = nid in clustered_ids

            sybil_detected = not pow_valid or not loc_valid or in_cluster
            node.flagged_as_sybil = sybil_detected

            results[nid] = {
                "sybil_detected": sybil_detected,
                "pow_valid": pow_valid,
                "location_valid": loc_valid,
                "in_cluster": in_cluster,
                "details": {
                    "location_reason": loc_result.get("reason", ""),
                    "location_checks": loc_result.get("checks", []),
                },
            }

        return results

    def _check_pow(self, nodes: List[VANETNode]) -> Dict[str, bool]:
        valid = {}
        for node in nodes:
            if node.pow_nonce is None or node.pow_hash is None:
                valid[node.node_id] = False
            else:
                valid[node.node_id] = self.pow.verify(
                    node.node_id, node.pow_nonce, node.pow_hash
                )
        return valid

    def _check_locations(self, nodes: List[VANETNode]) -> Dict[str, dict]:
        results = {}
        for node in nodes:
            verifiers = [
                n for n in nodes
                if n.node_id != node.node_id and n.node_id in
                {nb.node_id for nb in node.neighbors}
            ]
            results[node.node_id] = self.loc_verifier.verify_node(node, verifiers)
        return results

    @staticmethod
    def evaluate(nodes: List[VANETNode]) -> Dict[str, float]:
        """
        Compute precision, recall, and F1 score against ground-truth labels.
        """
        tp = sum(1 for n in nodes if n.is_sybil and n.flagged_as_sybil)
        fp = sum(1 for n in nodes if not n.is_sybil and n.flagged_as_sybil)
        fn = sum(1 for n in nodes if n.is_sybil and not n.flagged_as_sybil)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )
        return {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
        }
