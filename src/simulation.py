"""
VANET Simulation — orchestrates node creation, movement, PoW solving,
and Sybil detection over a configurable number of time steps.
"""

import random
import time
from typing import List, Dict, Optional

from .vanet_node import VANETNode, Position
from .proof_of_work import ProofOfWork
from .sybil_detector import SybilDetector


class VANETSimulation:
    """
    Simulates a Vehicular Ad-hoc Network with legitimate vehicles and
    Sybil attackers.

    A single attacker device spawns *sybil_identities_per_attacker* fake
    nodes clustered near the attacker's true position.
    """

    def __init__(
        self,
        num_legitimate: int = 20,
        num_attackers: int = 3,
        sybil_identities_per_attacker: int = 3,
        pow_difficulty: int = 3,
        area_size: float = 1000.0,
        seed: Optional[int] = None,
    ):
        if seed is not None:
            random.seed(seed)

        self.area_size = area_size
        self.pow = ProofOfWork(difficulty=pow_difficulty)
        self.detector = SybilDetector(pow_difficulty=pow_difficulty)
        self.nodes: List[VANETNode] = []

        self._create_legitimate_nodes(num_legitimate)
        self._create_sybil_nodes(num_attackers, sybil_identities_per_attacker)
        self._solve_pow_for_all()
        self._update_all_neighbors()

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------

    def _rand_position(self) -> Position:
        return Position(
            random.uniform(0, self.area_size),
            random.uniform(0, self.area_size),
        )

    def _create_legitimate_nodes(self, count: int) -> None:
        for _ in range(count):
            node = VANETNode(
                position=self._rand_position(),
                speed=random.uniform(10, 30),
                direction=random.uniform(0, 360),
                is_sybil=False,
            )
            self.nodes.append(node)

    def _create_sybil_nodes(self, num_attackers: int, identities_per_attacker: int) -> None:
        for _ in range(num_attackers):
            attacker_pos = self._rand_position()
            parent_id = "attacker_{}".format(random.randint(1000, 9999))
            # All fake identities share the same physical device — same velocity.
            shared_speed = random.uniform(10, 30)
            shared_direction = random.uniform(0, 360)

            for j in range(identities_per_attacker):
                # Fake identities claim slightly different positions but move together.
                offset = 5.0
                sybil_pos = Position(
                    attacker_pos.x + random.uniform(-offset, offset),
                    attacker_pos.y + random.uniform(-offset, offset),
                )
                node = VANETNode(
                    position=sybil_pos,
                    speed=shared_speed,
                    direction=shared_direction,
                    is_sybil=True,
                    sybil_parent_id=parent_id,
                )
                self.nodes.append(node)

    def _solve_pow_for_all(self) -> None:
        """Pre-compute PoW solutions for all nodes (done once at join time)."""
        for node in self.nodes:
            nonce, digest = self.pow.solve(node.node_id)
            node.pow_nonce = nonce
            node.pow_hash = digest

    def _update_all_neighbors(self) -> None:
        for node in self.nodes:
            node.update_neighbors(self.nodes)

    # ------------------------------------------------------------------
    # Simulation loop
    # ------------------------------------------------------------------

    def step(self, dt: float = 1.0) -> None:
        """Advance simulation by one time step."""
        for node in self.nodes:
            node.move(dt)
        self._update_all_neighbors()

    def run(self, steps: int = 10, dt: float = 1.0) -> Dict:
        """
        Run the simulation for *steps* time steps, then run detection.
        Returns a summary report.
        """
        print(f"\n{'='*60}")
        print(f"  VANET Sybil Attack Detection Simulation")
        print(f"{'='*60}")
        print(f"  Nodes: {len(self.nodes)} total")
        print(f"    Legitimate : {sum(1 for n in self.nodes if not n.is_sybil)}")
        print(f"    Sybil      : {sum(1 for n in self.nodes if n.is_sybil)}")
        print(f"  Steps: {steps}  |  dt: {dt}s")
        print(f"{'='*60}\n")

        for i in range(steps):
            self.step(dt)
            print(f"  Step {i+1:>3}/{steps} — nodes simulated.")

        print("\n  Running Sybil detection...\n")
        t0 = time.perf_counter()
        detection_results = self.detector.run(self.nodes)
        elapsed = time.perf_counter() - t0

        metrics = SybilDetector.evaluate(self.nodes)

        self._print_results(detection_results, metrics, elapsed)
        return {
            "detection_results": detection_results,
            "metrics": metrics,
            "elapsed_seconds": round(elapsed, 4),
        }

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def _print_results(self, results: Dict, metrics: Dict, elapsed: float) -> None:
        print(f"{'='*60}")
        print("  Detection Results")
        print(f"{'='*60}")
        for node in self.nodes:
            r = results[node.node_id]
            label = "SYBIL" if node.is_sybil else "LEGIT"
            detected = "DETECTED" if r["sybil_detected"] else "TRUSTED "
            pow_ok = "PoW:OK " if r["pow_valid"] else "PoW:FAIL"
            loc_ok = "Loc:OK " if r["location_valid"] else "Loc:FAIL"
            cluster = "Cluster:Y" if r["in_cluster"] else "Cluster:N"
            print(
                f"  [{label}] Node {node.node_id} => {detected} | "
                f"{pow_ok} | {loc_ok} | {cluster}"
            )

        print(f"\n{'='*60}")
        print("  Performance Metrics")
        print(f"{'='*60}")
        print(f"  True  Positives  : {metrics['true_positives']}")
        print(f"  False Positives  : {metrics['false_positives']}")
        print(f"  False Negatives  : {metrics['false_negatives']}")
        print(f"  Precision        : {metrics['precision']:.2%}")
        print(f"  Recall           : {metrics['recall']:.2%}")
        print(f"  F1 Score         : {metrics['f1_score']:.2%}")
        print(f"  Detection time   : {elapsed:.4f}s")
        print(f"{'='*60}\n")
