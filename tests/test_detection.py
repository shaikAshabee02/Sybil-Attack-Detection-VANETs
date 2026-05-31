"""Integration tests for the SybilDetector and end-to-end simulation."""

import pytest
from src.vanet_node import VANETNode, Position
from src.proof_of_work import ProofOfWork
from src.sybil_detector import SybilDetector
from src.simulation import VANETSimulation


def _make_node_with_pow(x, y, is_sybil=False, difficulty=2):
    pow = ProofOfWork(difficulty=difficulty)
    node = VANETNode(position=Position(x, y), is_sybil=is_sybil)
    nonce, digest = pow.solve(node.node_id)
    node.pow_nonce = nonce
    node.pow_hash = digest
    return node


class TestSybilDetector:
    def test_valid_node_not_flagged(self):
        detector = SybilDetector(pow_difficulty=2)
        node = _make_node_with_pow(200, 200, difficulty=2)
        node.neighbors = []
        results = detector.run([node])
        assert results[node.node_id]["pow_valid"] is True

    def test_node_without_pow_flagged(self):
        detector = SybilDetector(pow_difficulty=2)
        node = VANETNode(position=Position(100, 100))
        node.pow_nonce = None
        node.pow_hash = None
        node.neighbors = []
        results = detector.run([node])
        assert results[node.node_id]["pow_valid"] is False
        assert results[node.node_id]["sybil_detected"] is True

    def test_collocated_nodes_flagged_as_cluster(self):
        detector = SybilDetector(pow_difficulty=2, colocation_radius=15.0)
        nodes = [
            _make_node_with_pow(300, 300, is_sybil=True, difficulty=2),
            _make_node_with_pow(305, 302, is_sybil=True, difficulty=2),
        ]
        for n in nodes:
            n.neighbors = [other for other in nodes if other.node_id != n.node_id]
        results = detector.run(nodes)
        for node in nodes:
            assert results[node.node_id]["in_cluster"] is True

    def test_evaluate_metrics_all_correct(self):
        nodes = [
            VANETNode(is_sybil=True),
            VANETNode(is_sybil=False),
        ]
        nodes[0].flagged_as_sybil = True
        nodes[1].flagged_as_sybil = False
        metrics = SybilDetector.evaluate(nodes)
        assert metrics["true_positives"] == 1
        assert metrics["false_positives"] == 0
        assert metrics["false_negatives"] == 0
        assert metrics["precision"] == 1.0
        assert metrics["recall"] == 1.0
        assert metrics["f1_score"] == 1.0

    def test_evaluate_metrics_with_fp_and_fn(self):
        nodes = [
            VANETNode(is_sybil=True),
            VANETNode(is_sybil=False),
        ]
        nodes[0].flagged_as_sybil = False  # false negative
        nodes[1].flagged_as_sybil = True   # false positive
        metrics = SybilDetector.evaluate(nodes)
        assert metrics["true_positives"] == 0
        assert metrics["false_positives"] == 1
        assert metrics["false_negatives"] == 1
        assert metrics["f1_score"] == 0.0


class TestVANETSimulation:
    def test_simulation_creates_correct_node_counts(self):
        sim = VANETSimulation(
            num_legitimate=5,
            num_attackers=2,
            sybil_identities_per_attacker=2,
            pow_difficulty=2,
            seed=42,
        )
        legit_count = sum(1 for n in sim.nodes if not n.is_sybil)
        sybil_count = sum(1 for n in sim.nodes if n.is_sybil)
        assert legit_count == 5
        assert sybil_count == 4  # 2 attackers * 2 identities

    def test_simulation_run_returns_metrics(self):
        sim = VANETSimulation(
            num_legitimate=5,
            num_attackers=1,
            sybil_identities_per_attacker=2,
            pow_difficulty=2,
            seed=0,
        )
        report = sim.run(steps=2)
        metrics = report["metrics"]
        assert "precision" in metrics
        assert "recall" in metrics
        assert "f1_score" in metrics
        assert 0.0 <= metrics["precision"] <= 1.0
        assert 0.0 <= metrics["recall"] <= 1.0

    def test_all_nodes_have_pow_solved(self):
        sim = VANETSimulation(
            num_legitimate=5,
            num_attackers=1,
            sybil_identities_per_attacker=2,
            pow_difficulty=2,
            seed=7,
        )
        for node in sim.nodes:
            assert node.pow_nonce is not None
            assert node.pow_hash is not None
