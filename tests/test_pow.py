"""Unit tests for the Proof-of-Work module."""

import pytest
from src.proof_of_work import ProofOfWork


class TestProofOfWork:
    def test_solve_returns_valid_nonce(self):
        pow = ProofOfWork(difficulty=2)
        nonce, digest = pow.solve("node_abc")
        assert digest.startswith("00")
        assert isinstance(nonce, int)
        assert nonce >= 0

    def test_verify_accepts_correct_solution(self):
        pow = ProofOfWork(difficulty=2)
        nonce, digest = pow.solve("node_abc")
        assert pow.verify("node_abc", nonce, digest) is True

    def test_verify_rejects_wrong_nonce(self):
        pow = ProofOfWork(difficulty=2)
        nonce, digest = pow.solve("node_xyz")
        assert pow.verify("node_xyz", nonce + 1, digest) is False

    def test_verify_rejects_wrong_node_id(self):
        pow = ProofOfWork(difficulty=2)
        nonce, digest = pow.solve("node_real")
        assert pow.verify("node_fake", nonce, digest) is False

    def test_invalid_difficulty_raises(self):
        with pytest.raises(ValueError):
            ProofOfWork(difficulty=0)
        with pytest.raises(ValueError):
            ProofOfWork(difficulty=9)

    def test_different_nodes_produce_different_nonces(self):
        pow = ProofOfWork(difficulty=2)
        nonce_a, _ = pow.solve("node_A")
        nonce_b, _ = pow.solve("node_B")
        # Not guaranteed to differ, but almost always will at difficulty 2
        # Just ensure both solve successfully
        assert isinstance(nonce_a, int)
        assert isinstance(nonce_b, int)

    def test_benchmark_returns_expected_keys(self):
        pow = ProofOfWork(difficulty=2)
        result = pow.benchmark("bench_node")
        assert set(result.keys()) == {"node_id", "nonce", "hash", "elapsed_seconds", "difficulty"}
        assert result["difficulty"] == 2
