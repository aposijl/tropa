"""
Algorithm tests — run with: pytest test_algorithms.py -v
"""
from types import SimpleNamespace
from datetime import date

import pytest

from services.naismith import calculate_time
from services.safety import calculate_safety_index
from services.scoring import calculate_route_score


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def route(distance_km=10, elevation_gain=600, difficulty=3, required_equipment=None, winter_equipment=None):
    return SimpleNamespace(
        distance_km=distance_km,
        elevation_gain=elevation_gain,
        difficulty=difficulty,
        required_equipment=required_equipment or [],
        winter_equipment=winter_equipment or [],
    )


def profile(fitness_level=3, max_distance_km=15, max_elevation_gain=800, equipment=None):
    return SimpleNamespace(
        fitness_level=fitness_level,
        max_distance_km=max_distance_km,
        max_elevation_gain=max_elevation_gain,
        equipment=equipment or [],
    )


# ===========================================================================
# 1. Naismith's rule
# ===========================================================================

class TestNaismith:
    def test_typical_mountain(self):
        assert calculate_time(12, 900) == 3.9

    def test_moderate_route(self):
        assert calculate_time(10, 600) == 3.0

    def test_zero_input(self):
        assert calculate_time(0, 0) == 0.0

    def test_short_route(self):
        assert calculate_time(5, 300) == 1.5

    def test_long_hard_route(self):
        assert calculate_time(32, 2100) == 9.9


# ===========================================================================
# 2. Route scoring
# ===========================================================================

class TestRouteScoring:
    def test_perfect_match_score_is_1(self):
        r = route(10, 600, 3, ["rain jacket", "trekking poles"])
        p = profile(3, 15, 800, ["rain jacket", "trekking poles", "water"])
        score, _ = calculate_route_score(r, p)
        assert score == 1.0

    def test_perfect_match_breakdown_has_4_components(self):
        r = route(10, 600, 3, ["rain jacket"])
        p = profile(3, 15, 800, ["rain jacket"])
        _, breakdown = calculate_route_score(r, p)
        assert len(breakdown) == 4

    def test_beginner_on_hard_route_is_low(self):
        r = route(32, 2100, 5, ["tent", "crampons", "sleeping bag"])
        p = profile(1, 12, 400, ["rain jacket"])
        score, _ = calculate_route_score(r, p)
        assert score <= 0.30

    def test_expert_on_easy_route_is_penalised_by_difficulty(self):
        r = route(9, 530, 2, ["trekking poles", "rain jacket"])
        p = profile(5, 40, 2200, ["tent", "crampons", "trekking poles", "rain jacket"])
        score, breakdown = calculate_route_score(r, p)
        diff = next(c for c in breakdown if c["label"] == "Складність")
        assert diff["score"] < 1.0  # difficulty mismatch penalises score
        assert score > 0.5           # but overall still decent

    def test_missing_equipment_reduces_score(self):
        r = route(10, 600, 3, ["tent", "crampons", "sleeping bag"])
        p = profile(3, 15, 800, [])  # no equipment
        score, breakdown = calculate_route_score(r, p)
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert equip["score"] == 0.0

    def test_partial_equipment_gives_partial_score(self):
        r = route(10, 600, 3, ["tent", "crampons", "sleeping bag"])
        p = profile(3, 15, 800, ["tent"])  # owns 1 of 3
        _, breakdown = calculate_route_score(r, p)
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert round(equip["score"], 2) == round(1 / 3, 2)

    def test_no_required_equipment_gives_full_equip_score(self):
        r = route(10, 600, 3, [])
        p = profile(3, 15, 800, [])
        _, breakdown = calculate_route_score(r, p)
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert equip["score"] == 1.0

    def test_zero_distance_returns_zero(self):
        score, breakdown = calculate_route_score(route(0, 600, 3), profile())
        assert score == 0.0
        assert breakdown == []

    def test_zero_elevation_returns_zero(self):
        score, breakdown = calculate_route_score(route(10, 0, 3), profile())
        assert score == 0.0
        assert breakdown == []

    def test_score_weights_sum_to_1(self):
        r = route(10, 600, 3, ["rain jacket"])
        p = profile(3, 15, 800, ["rain jacket"])
        _, breakdown = calculate_route_score(r, p)
        total_weight = sum(c["weight"] for c in breakdown)
        assert round(total_weight, 10) == 1.0

    def test_winter_equipment_counted_in_winter_month(self):
        r = route(10, 600, 3, [], winter_equipment=["crampons"])
        p_with = profile(3, 15, 800, ["crampons"])
        p_without = profile(3, 15, 800, [])
        _, bd_with = calculate_route_score(r, p_with, hike_date=date(2025, 1, 15))
        _, bd_without = calculate_route_score(r, p_without, hike_date=date(2025, 1, 15))
        equip_with = next(c for c in bd_with if c["label"] == "Спорядження")
        equip_without = next(c for c in bd_without if c["label"] == "Спорядження")
        assert equip_with["score"] == 1.0
        assert equip_without["score"] == 0.0

    def test_winter_equipment_ignored_in_summer(self):
        r = route(10, 600, 3, [], winter_equipment=["crampons"])
        p = profile(3, 15, 800, [])
        _, breakdown = calculate_route_score(r, p, hike_date=date(2025, 7, 15))
        equip = next(c for c in breakdown if c["label"] == "Спорядження")
        assert equip["score"] == 1.0  # no required equip in summer


# ===========================================================================
# 3. Safety index
# ===========================================================================

class TestSafetyIndex:
    def test_ideal_conditions_is_safe(self):
        r = route(10, 600, 3, ["rain jacket", "trekking poles"])
        p = profile(3, 15, 800, ["rain jacket", "trekking poles"])
        result = calculate_safety_index(r, p, {"wind_speed": 10, "precipitation": 0, "temp": 18})
        assert result["level"] == "SAFE"
        assert result["score"] == 0
        assert result["risks"] == []

    def test_storm_is_dangerous(self):
        r = route(10, 600, 3)
        p = profile(3, 15, 800)
        result = calculate_safety_index(r, p, {"wind_speed": 65, "precipitation": 25, "temp": -5})
        assert result["level"] == "DANGEROUS"
        assert result["score"] >= 50

    def test_high_wind_adds_risk(self):
        r = route(10, 600, 3)
        p = profile(3, 15, 800)
        result = calculate_safety_index(r, p, {"wind_speed": 65, "precipitation": 0, "temp": 15})
        types = [r["type"] for r in result["risks"]]
        assert "weather" in types

    def test_moderate_wind_adds_medium_risk(self):
        r = route(10, 600, 3)
        p = profile(3, 15, 800)
        result = calculate_safety_index(r, p, {"wind_speed": 45, "precipitation": 0, "temp": 15})
        weather_risks = [r for r in result["risks"] if r["type"] == "weather"]
        assert len(weather_risks) == 1
        assert weather_risks[0]["level"] == "MEDIUM"

    def test_subzero_temp_adds_risk(self):
        r = route(10, 600, 3)
        p = profile(3, 15, 800)
        result = calculate_safety_index(r, p, {"wind_speed": 5, "precipitation": 0, "temp": -3})
        weather_risks = [r for r in result["risks"] if r["type"] == "weather"]
        assert any(r["level"] == "MEDIUM" for r in weather_risks)

    def test_extreme_cold_adds_high_risk(self):
        r = route(10, 600, 3)
        p = profile(3, 15, 800)
        result = calculate_safety_index(r, p, {"wind_speed": 5, "precipitation": 0, "temp": -15})
        weather_risks = [r for r in result["risks"] if r["type"] == "weather"]
        assert any(r["level"] == "HIGH" for r in weather_risks)

    def test_beginner_on_hard_route_is_dangerous(self):
        r = route(32, 2100, 5, ["tent", "crampons", "sleeping bag"])
        p = profile(1, 12, 400, ["rain jacket"])
        result = calculate_safety_index(r, p, {"wind_speed": 20, "precipitation": 3, "temp": 8})
        assert result["level"] == "DANGEROUS"

    def test_difficulty_too_high_adds_fitness_risk(self):
        r = route(10, 600, 5)
        p = profile(2, 15, 800)  # difficulty 5 > fitness 2+1
        result = calculate_safety_index(r, p, {"wind_speed": 5, "precipitation": 0, "temp": 15})
        fitness_risks = [r for r in result["risks"] if r["type"] == "fitness"]
        assert len(fitness_risks) >= 1

    def test_missing_equipment_adds_high_risk_per_item(self):
        r = route(10, 600, 3, ["crampons", "tent"])
        p = profile(3, 15, 800, ["crampons"])  # missing tent
        result = calculate_safety_index(r, p, {"wind_speed": 5, "precipitation": 0, "temp": 15})
        equip_risks = [r for r in result["risks"] if r["type"] == "equipment"]
        assert len(equip_risks) == 1
        assert equip_risks[0]["level"] == "HIGH"

    def test_no_equipment_in_profile_adds_medium_risk(self):
        r = route(10, 600, 3, ["rain jacket"])
        p = profile(3, 15, 800, [])
        result = calculate_safety_index(r, p, {"wind_speed": 5, "precipitation": 0, "temp": 15})
        equip_risks = [r for r in result["risks"] if r["type"] == "equipment"]
        assert equip_risks[0]["level"] == "MEDIUM"

    def test_score_capped_at_100(self):
        r = route(32, 2100, 5, ["tent", "crampons", "sleeping bag", "ice axe", "warm layer"])
        p = profile(1, 5, 200, [])
        result = calculate_safety_index(r, p, {"wind_speed": 70, "precipitation": 30, "temp": -15})
        assert result["score"] <= 100

    def test_caution_level_boundary(self):
        # score in [20, 49] => CAUTION
        r = route(10, 600, 3)
        p = profile(3, 15, 800)
        result = calculate_safety_index(r, p, {"wind_speed": 45, "precipitation": 0, "temp": 15})
        assert result["level"] == "CAUTION"
        assert 20 <= result["score"] < 50
