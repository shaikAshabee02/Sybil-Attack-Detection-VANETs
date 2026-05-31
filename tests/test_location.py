"""Unit tests for the Location Verification module."""

import pytest
from src.vanet_node import VANETNode, Position
from src.location_verification import LocationVerifier, simulate_rss, _distance_from_rss


class TestRSSModel:
    def test_distance_from_rss_roundtrip(self):
        """Estimated distance should be in the right ballpark for a clean signal."""
        true_dist = 50.0
        # Simulate with zero noise by calling the formula directly
        from src.location_verification import (
            REFERENCE_POWER_DBM,
            PATH_LOSS_EXPONENT,
            REFERENCE_DISTANCE,
        )
        import math
        rss = REFERENCE_POWER_DBM - 10.0 * PATH_LOSS_EXPONENT * math.log10(
            true_dist / REFERENCE_DISTANCE
        )
        estimated = _distance_from_rss(rss)
        assert abs(estimated - true_dist) < 0.01

    def test_simulate_rss_returns_float(self):
        rss = simulate_rss(100.0)
        assert isinstance(rss, float)

    def test_simulate_rss_zero_distance(self):
        rss = simulate_rss(0.0)
        assert isinstance(rss, float)


class TestLocationVerifier:
    def _make_node(self, x, y, is_sybil=False):
        return VANETNode(position=Position(x, y), is_sybil=is_sybil)

    def test_insufficient_verifiers_returns_trusted(self):
        verifier = LocationVerifier(min_verifiers=3)
        node = self._make_node(100, 100)
        result = verifier.verify_node(node, verifiers=[])
        assert result["verified"] is True
        assert "Insufficient" in result["reason"]

    def test_node_with_neighbors_produces_checks(self):
        verifier = LocationVerifier(min_verifiers=2)
        node = self._make_node(500, 500)
        neighbors = [self._make_node(510, 510), self._make_node(490, 490)]
        node.neighbors = neighbors
        result = verifier.verify_node(node, verifiers=neighbors)
        assert isinstance(result["checks"], list)
        assert len(result["checks"]) == 2

    def test_detect_colocation_groups_nearby_nodes(self):
        nodes = [
            self._make_node(100, 100),
            self._make_node(105, 103),   # close to first
            self._make_node(600, 600),   # far away
        ]
        groups = LocationVerifier.detect_colocation(nodes, radius=20.0)
        assert len(groups) == 1
        assert len(groups[0]) == 2

    def test_detect_colocation_no_groups_when_spread(self):
        nodes = [
            self._make_node(0, 0),
            self._make_node(500, 500),
            self._make_node(1000, 1000),
        ]
        groups = LocationVerifier.detect_colocation(nodes, radius=20.0)
        assert groups == []
