from datetime import date

from models.route import Route
from models.user import UserProfile

_WINTER_MONTHS = {12, 1, 2, 3}


def calculate_route_score(
    route: Route,
    user_profile: UserProfile,
    hike_date: date | None = None,
) -> tuple[float, list[dict]]:
    """
    Returns (final_score, breakdown).
    breakdown is a list of dicts with keys: label, score, weight, explanation.
    """
    if not route.distance_km or not route.elevation_gain:
        return 0.0, []

    user_dist = user_profile.max_distance_km or 0
    s_dist = min(1.0, user_dist / route.distance_km)
    if s_dist >= 1.0:
        dist_text = f"{route.distance_km} км — в межах вашого максимуму {user_dist} км"
    else:
        dist_text = f"{route.distance_km} км перевищує ваш максимум {user_dist} км"

    user_elev = user_profile.max_elevation_gain or 0
    s_elev = min(1.0, user_elev / route.elevation_gain)
    if s_elev >= 1.0:
        elev_text = f"{route.elevation_gain} м набору — в межах вашого максимуму {user_elev} м"
    else:
        elev_text = f"{route.elevation_gain} м набору перевищує ваш максимум {user_elev} м"

    diff = route.difficulty or 0
    fit = user_profile.fitness_level or 0
    s_diff = max(0.0, 1 - abs(diff - fit) / 4)
    if diff == fit:
        diff_text = f"Складність {diff}/5 точно відповідає вашому рівню фізпідготовки"
    elif diff > fit:
        diff_text = f"Складність {diff}/5 вища за ваш рівень {fit}/5"
    else:
        diff_text = f"Складність {diff}/5 нижча за ваш рівень {fit}/5 — маршрут легкий для вас"

    def _norm(s: str) -> str:
        return s.lower().replace(" ", "_")

    is_winter = hike_date is not None and hike_date.month in _WINTER_MONTHS
    seasonal = (route.winter_equipment or []) if is_winter else []
    required = {_norm(e) for e in (route.required_equipment or []) + seasonal}
    missing: list[str] = []
    if required:
        owned = {_norm(e) for e in (user_profile.equipment or [])}
        s_equip = len(required & owned) / len(required)
        missing = [e for e in (route.required_equipment or []) + seasonal
                   if _norm(e) not in owned]
    else:
        s_equip = 1.0

    if missing:
        equip_text = f"Відсутнє: {', '.join(missing)}"
    else:
        equip_text = "Все необхідне спорядження є"

    breakdown = [
        {"label": "Дистанція",     "score": round(s_dist, 2), "weight": 0.25, "explanation": dist_text},
        {"label": "Набір висоти",  "score": round(s_elev, 2), "weight": 0.30, "explanation": elev_text},
        {"label": "Складність",    "score": round(s_diff, 2), "weight": 0.30, "explanation": diff_text},
        {"label": "Спорядження",   "score": round(s_equip, 2),"weight": 0.15, "explanation": equip_text},
    ]

    score = 0.25 * s_dist + 0.30 * s_elev + 0.30 * s_diff + 0.15 * s_equip
    return round(score, 2), breakdown
