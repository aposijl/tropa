from dataclasses import asdict, dataclass
from datetime import date

from models.route import Route
from models.user import UserProfile
from services.naismith import calculate_time

_FITNESS_T_MAX = {1: 4, 2: 6, 3: 8, 4: 10, 5: 99}
_WINTER_MONTHS = {12, 1, 2, 3}


@dataclass
class Risk:
    type: str
    level: str
    message: str


def calculate_safety_index(
    route: Route, user_profile: UserProfile, weather: dict, hike_date: date | None = None
) -> dict:
    score = 0
    risks: list[Risk] = []

    # --- Weather risks ---
    wind = weather.get("wind_speed", 0)
    precip = weather.get("precipitation", 0)
    temp = weather.get("temp", 20)

    if wind > 60:
        score += 40
        risks.append(Risk("weather", "HIGH", "Критична швидкість вітру. Похід не рекомендовано."))
    elif wind > 40:
        score += 20
        risks.append(Risk("weather", "MEDIUM", "Сильний вітер. Підвищений ризик переохолодження."))

    if precip > 20:
        score += 20
        risks.append(Risk("weather", "MEDIUM", "Сильні опади. Ризик ковзання та підтоплень."))
    elif precip > 5:
        score += 10
        risks.append(Risk("weather", "LOW", "Помірні опади."))

    if temp < -10:
        score += 30
        risks.append(Risk("weather", "HIGH", "Екстремальний холод. Ризик обмороження."))
    elif temp < 0:
        score += 15
        risks.append(Risk("weather", "MEDIUM", "Температура нижче нуля. Необхідне зимове спорядження."))

    # --- Fitness risks ---
    t = calculate_time(route.distance_km or 0, route.elevation_gain or 0)
    t_max = _FITNESS_T_MAX.get(user_profile.fitness_level or 1, 4)

    if t > t_max * 1.5:
        score += 25
        risks.append(Risk("fitness", "HIGH", "Час маршруту значно перевищує ваш рівень підготовки."))
    elif t > t_max * 1.2:
        score += 15
        risks.append(Risk("fitness", "MEDIUM", "Час маршруту перевищує рекомендовану тривалість для вашого рівня."))

    if (route.difficulty or 0) > (user_profile.fitness_level or 0) + 1:
        score += 25
        risks.append(Risk("fitness", "HIGH", "Складність маршруту занадто висока для вашого рівня підготовки."))

    # --- Equipment risks ---
    _LABELS: dict[str, str] = {
        "трекінгові_палиці": "Трекінгові палиці",
        "ліхтар":            "Ліхтар",
        "намет":             "Намет",
        "спальний_мішок":    "Спальний мішок",
        "навігатор":         "Навігатор",
        "кішки":             "Кішки",
        "льодоруб":          "Льодоруб",
        "каска":             "Каска",
    }

    def _norm(s: str) -> str:
        return s.lower().replace(" ", "_")

    is_winter = hike_date is not None and hike_date.month in _WINTER_MONTHS
    seasonal = (route.winter_equipment or []) if is_winter else []
    required = {_norm(e) for e in (route.required_equipment or []) + seasonal}
    owned = {_norm(e) for e in (user_profile.equipment or [])}

    if owned:
        for item in sorted(required - owned):
            score += 20
            label = _LABELS.get(item, item)
            risks.append(Risk("equipment", "HIGH", f"Відсутнє обов'язкове спорядження: {label}"))
    elif required:
        score += 15
        risks.append(Risk("equipment", "MEDIUM", "У вашому профілі не вказано спорядження."))

    score = min(score, 100)

    if score < 20:
        level = "SAFE"
    elif score < 50:
        level = "CAUTION"
    else:
        level = "DANGEROUS"

    return {"level": level, "score": score, "risks": [asdict(r) for r in risks]}
