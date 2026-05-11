from types import SimpleNamespace
from datetime import date
from services.scoring import calculate_route_score
from services.safety import calculate_safety_index

r = SimpleNamespace(
    distance_km=10, elevation_gain=600, difficulty=3,
    required_equipment=["rain jacket"], winter_equipment=[]
)

# Case 1: profile with all None fields
p_none = SimpleNamespace(
    fitness_level=None, max_distance_km=None,
    max_elevation_gain=None, equipment=None
)
score1, bd1 = calculate_route_score(r, p_none)
print("Case 1 - None profile fields:")
print(f"  score={score1}")
for c in bd1:
    print(f"  {c['label']:<18} score={c['score']}  {c['explanation']}")

# Case 2: distance_km = 0
r_zero_dist = SimpleNamespace(
    distance_km=0, elevation_gain=600, difficulty=3,
    required_equipment=[], winter_equipment=[]
)
score2, bd2 = calculate_route_score(r_zero_dist, p_none)
print(f"\nCase 2 - zero distance:   score={score2}, breakdown={bd2}")

# Case 3: elevation_gain = 0
r_zero_elev = SimpleNamespace(
    distance_km=10, elevation_gain=0, difficulty=3,
    required_equipment=[], winter_equipment=[]
)
score3, bd3 = calculate_route_score(r_zero_elev, p_none)
print(f"Case 3 - zero elevation:  score={score3}, breakdown={bd3}")

# Case 4: no required equipment
r_no_equip = SimpleNamespace(
    distance_km=10, elevation_gain=600, difficulty=3,
    required_equipment=[], winter_equipment=[]
)
p_normal = SimpleNamespace(
    fitness_level=3, max_distance_km=15,
    max_elevation_gain=800, equipment=[]
)
score4, bd4 = calculate_route_score(r_no_equip, p_normal)
equip4 = next(c for c in bd4 if c["label"] == "Спорядження")
print(f"\nCase 4 - no required equipment:")
print(f"  s_equip={equip4['score']}  explanation='{equip4['explanation']}'")

# Case 5: winter date without winter equipment
r_winter = SimpleNamespace(
    distance_km=10, elevation_gain=600, difficulty=3,
    required_equipment=["rain jacket"],
    winter_equipment=["crampons", "ice axe"]
)
p_no_winter = SimpleNamespace(
    fitness_level=3, max_distance_km=15,
    max_elevation_gain=800, equipment=["rain jacket"]
)
score5, bd5 = calculate_route_score(r_winter, p_no_winter, hike_date=date(2026, 1, 15))
equip5 = next(c for c in bd5 if c["label"] == "Спорядження")
print(f"\nCase 5 - winter date (Jan 15), missing winter gear:")
print(f"  s_equip={equip5['score']}  explanation='{equip5['explanation']}'")

score5s, bd5s = calculate_route_score(r_winter, p_no_winter, hike_date=date(2026, 7, 15))
equip5s = next(c for c in bd5s if c["label"] == "Спорядження")
print(f"  same route, summer (Jul 15): s_equip={equip5s['score']}  explanation='{equip5s['explanation']}'")

# Case 6: extreme weather safety
p_safety = SimpleNamespace(
    fitness_level=3, max_distance_km=15,
    max_elevation_gain=800, equipment=["rain jacket"]
)
result6 = calculate_safety_index(r, p_safety,
    {"wind_speed": 70, "precipitation": 30, "temp": -15})
print(f"\nCase 6 - extreme weather:")
print(f"  level={result6['level']}, score={result6['score']}")
for risk in result6["risks"]:
    print(f"  [{risk['level']:6}] ({risk['type']:9}) {risk['message']}")
