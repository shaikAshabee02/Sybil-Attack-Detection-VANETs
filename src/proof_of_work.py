"""
Proof-of-Work (PoW) mechanism for VANET identity authentication.

Each node must solve a computational puzzle tied to its identity before
being trusted by peers. Because a Sybil attacker runs on a single physical
device, maintaining N fake identities requires N simultaneous PoW solutions,
making large-scale Sybil attacks computationally expensive.
"""

import hashlib
import time
from typing import Tuple, Optional


class ProofOfWork:
    """
    Lightweight SHA-256 based PoW.

    A valid proof satisfies:
        SHA256(node_id + str(nonce))[:difficulty] == "0" * difficulty
    """

    def __init__(self, difficulty: int = 4):
        if not (1 <= difficulty <= 8):
            raise ValueError("Difficulty must be between 1 and 8.")
        self.difficulty = difficulty
        self._target_prefix = "0" * difficulty

    def solve(self, node_id: str, max_iterations: int = 1_000_000) -> Tuple[int, str]:
        """
        Find a nonce such that hash(node_id + nonce) has the required prefix.

        Returns (nonce, hash_hex). Raises RuntimeError if no solution found
        within max_iterations.
        """
        nonce = 0
        while nonce < max_iterations:
            candidate = f"{node_id}{nonce}".encode()
            digest = hashlib.sha256(candidate).hexdigest()
            if digest.startswith(self._target_prefix):
                return nonce, digest
            nonce += 1
        raise RuntimeError(
            f"No PoW solution found for node '{node_id}' within {max_iterations} iterations."
        )

    def verify(self, node_id: str, nonce: int, expected_hash: str) -> bool:
        """Return True if the provided nonce produces the expected hash with the required prefix."""
        candidate = f"{node_id}{nonce}".encode()
        digest = hashlib.sha256(candidate).hexdigest()
        return digest == expected_hash and digest.startswith(self._target_prefix)

    def benchmark(self, node_id: str) -> dict:
        """Solve the puzzle and return timing info — useful for reporting."""
        start = time.perf_counter()
        nonce, digest = self.solve(node_id)
        elapsed = time.perf_counter() - start
        return {
            "node_id": node_id,
            "nonce": nonce,
            "hash": digest,
            "elapsed_seconds": round(elapsed, 4),
            "difficulty": self.difficulty,
        }
