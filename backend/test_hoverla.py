"""
Scoring tests for Hoverla route — three user profiles.
Run with: pytest test_hoverla.py -v
"""
from types import SimpleNamespace

import pytest

from services.scoring import calculate_route_score

HOVERLA = SimpleNamespace(
    name="Hoverla",
    distance_km=20,
    elevation_gain=1200,
    difficulty=4,
    required_equipment=["trekking poles", "rain jacket", "warm layer", "water"],
    winter_equipment=["crampons", "ice axe"],
)

BEGINNER = SimpleNamespace(
    fitness_level=1, max_distance_km=8, max_elevation_gain=400, equipment=[]
)
AVERAGE = SimpleNamespace(
    fitness_level=3, max_distance_km=15, max_elevation_gain=800,
    equipment=["trekking poles", "rain jacket"],
)
EXPERT = SimpleNamespace(
    fitness_level=5, max_distance_km=35, max_elevation_gain=2000,
    equipment=["trekking poles", "rain jacket", "warm layer", "water", "crampons"],
)


class TestHoverlaScoring:
    def test_beginner_score_is_low(self):
        score, _ = calculate_route_score(HOVERLA, BEGINNER)
        assert score < 0.40, f"Beginner score {score} should be < 0.40"

    def test_beginner_score_exact(self):
        score, _ = calculate_route_score(HOVERLA, BEGINNER)
        assert score == 0.28

    def test_beginner_has_zero_equip_score(self):
        _, breakdown = calculate_route_score(HOVERLA, BEGINNER)
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert equip["score"] == 0.0

    def test_average_score_is_mid(self):
        score, _ = calculate_route_score(HOVERLA, AVERAGE)
        assert 0.50 <= score <= 0.85, f"Average score {score} should be in [0.50, 0.85]"

    def test_average_score_exact(self):
        score, _ = calculate_route_score(HOVERLA, AVERAGE)
        assert score == 0.69

    def test_average_has_partial_equip_score(self):
        _, breakdown = calculate_route_score(HOVERLA, AVERAGE)
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert 0 < equip["score"] < 1.0

    def test_expert_score_is_high(self):
        score, _ = calculate_route_score(HOVERLA, EXPERT)
        assert score >= 0.85, f"Expert score {score} should be >= 0.85"

    def test_expert_score_exact(self):
        score, _ = calculate_route_score(HOVERLA, EXPERT)
        assert score == 0.93

    def test_expert_has_full_equip_score(self):
        _, breakdown = calculate_route_score(HOVERLA, EXPERT)
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert equip["score"] == 1.0

    def test_expert_penalised_on_difficulty(self):
        # Route difficulty=4 < expert fitness=5 → route is "too easy", score < 1
        _, breakdown = calculate_route_score(HOVERLA, EXPERT)
        diff = next(c for c in breakdown if c["label"] == "Складність")
        assert diff["score"] < 1.0

    def test_scores_increase_with_experience(self):
        score_b, _ = calculate_route_score(HOVERLA, BEGINNER)
        score_a, _ = calculate_route_score(HOVERLA, AVERAGE)
        score_e, _ = calculate_route_score(HOVERLA, EXPERT)
        assert score_b < score_a < score_e
