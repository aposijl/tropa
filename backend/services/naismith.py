def calculate_time(distance_km: float, elevation_gain: int) -> float:
    """Naismith's rule: T = distance/5 + elevation/600 (hours)."""
    return round(distance_km / 5.0 + elevation_gain / 600, 1)
