#!/usr/bin/env python3
"""
Autonomously discover and import random hiking routes from OpenStreetMap
into the Tropa database.

Steps:
  1. Fetch all hiking relation names from Overpass (metadata only, fast)
  2. Exclude routes already in the DB
  3. Pick N random candidates
  4. For each: fetch full geometry, calculate distance, query EU DEM,
     estimate difficulty and duration, detect region, store in DB

Usage (run from the backend/ directory):
    python scripts/discover_routes.py            # add 3 routes
    python scripts/discover_routes.py -n 5       # add 5 routes
    python scripts/discover_routes.py --dry-run  # preview only
"""

import argparse
import asyncio
import math
import os
import random
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from geoalchemy2.elements import WKTElement

from models.base import SessionLocal
from models.route import Region, Route
from services.elevation import build_elevation_profile, fetch_elevations

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Ukraine OSM relation ID = 60199 → area ID = 3600060199
_UKRAINE_AREA_ID = 3600060199

HEADERS = {
    "User-Agent": "TropaHikingApp/1.0 (educational; badiulkoira2004@gmail.com)",
}

# Seconds between Overpass requests
REQUEST_DELAY = 4
# Points to subsample for elevation API (max 100 per opentopodata request)
ELEV_SAMPLE = 60
# Minimum route length to consider (km)
MIN_KM = 3.0
# Maximum — skip ultra-long multi-day routes
MAX_KM = 50.0
# Minimum max elevation — filter out lowland/coastal routes
MIN_MAX_ELEVATION = 400

# ---------------------------------------------------------------------------
# Region detection by centroid bounding boxes
# ---------------------------------------------------------------------------

_REGIONS = [
    # name,                    lat_min, lat_max, lon_min, lon_max
    ("Chornohora",             48.05,   48.22,   24.38,   24.68),
    ("Svydovets",              48.12,   48.38,   23.78,   24.32),
    ("Gorgany",                48.18,   48.90,   23.38,   24.40),
    ("Borzhava",               48.28,   48.68,   22.78,   23.40),
    ("Polonyny",               48.20,   48.70,   22.30,   23.10),
    ("Marmarosy",              47.60,   48.30,   23.90,   24.80),
    ("Chyvchyny",              47.40,   48.20,   24.40,   25.60),
    ("Pokuttia-Bukovyna",      47.80,   48.60,   24.70,   26.20),
    ("Skolivski Beskydy",      48.70,   49.30,   23.00,   24.40),
    ("Stryi-Syansky Beskydy",  48.70,   49.50,   22.00,   23.20),
]


def _detect_region(lat: float, lon: float) -> str:
    for name, lat_min, lat_max, lon_min, lon_max in _REGIONS:
        if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
            return name
    return "Carpathians"


# ---------------------------------------------------------------------------
# Winter equipment — slope angle criterion
# ---------------------------------------------------------------------------

# Crampons needed when sustained uphill slope exceeds this angle (degrees)
SLOPE_CRAMPONS = 15.0
# Ice axe needed above this angle
SLOPE_ICE_AXE = 25.0


def _max_slope_deg(profile: list[dict]) -> float:
    """
    Return the steepest uphill slope angle (degrees) found anywhere in the
    elevation profile. Uses arctan(elev_gain_m / horizontal_m).
    Only uphill segments are considered — crampons are needed on ascent.
    """
    max_deg = 0.0
    for i in range(1, len(profile)):
        d_km = profile[i]["km"] - profile[i - 1]["km"]
        d_elev = profile[i]["elevation"] - profile[i - 1]["elevation"]
        if d_km <= 0 or d_elev <= 0:
            continue
        angle = math.degrees(math.atan(d_elev / (d_km * 1000)))
        if angle > max_deg:
            max_deg = angle
    return max_deg


def _winter_equipment(profile: list[dict]) -> list[str]:
    """Crampons, ice axe and helmet always go together — slope > SLOPE_CRAMPONS."""
    if _max_slope_deg(profile) >= SLOPE_CRAMPONS:
        return ["Кішки", "Льодоруб", "Каска"]
    return []


def _required_equipment(
    difficulty: int,
    elevation_gain: int,
    distance_km: int,
    max_elevation: int,
    duration_days: int,
) -> list[str]:
    """Determine required equipment based on route characteristics."""
    equip = []
    if elevation_gain >= 500 or difficulty >= 3:
        equip.append("Трекінгові палиці")
    if distance_km >= 20 or duration_days >= 2:
        equip.append("Ліхтар")
    if duration_days >= 2:
        equip.append("Намет")
        equip.append("Спальний мішок")
    if difficulty >= 4 or max_elevation >= 2000:
        equip.append("Навігатор")
    return equip


# ---------------------------------------------------------------------------
# Difficulty and duration estimation
# ---------------------------------------------------------------------------

def _estimate_difficulty(distance_km: float, elevation_gain: int) -> int:
    if distance_km <= 8 and elevation_gain <= 400:
        return 1
    if distance_km <= 15 and elevation_gain <= 700:
        return 2
    if distance_km <= 25 and elevation_gain <= 1200:
        return 3
    if distance_km <= 35 and elevation_gain <= 1800:
        return 4
    return 5


def _estimate_duration_days(distance_km: float, elevation_gain: int) -> int:
    hours = distance_km / 5.0 + elevation_gain / 600.0
    if hours <= 9:
        return 1
    if hours <= 18:
        return 2
    return 3


# ---------------------------------------------------------------------------
# Geometry helpers (borrowed from import_osm_routes.py)
# ---------------------------------------------------------------------------

def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


def _total_km(coords_lon_lat: list[tuple[float, float]]) -> float:
    total = 0.0
    for i in range(1, len(coords_lon_lat)):
        lon1, lat1 = coords_lon_lat[i - 1]
        lon2, lat2 = coords_lon_lat[i]
        total += _haversine_km(lat1, lon1, lat2, lon2)
    return total


def _stitch(segments: list[list[tuple[float, float]]], tol: float = 0.0005) -> list[tuple[float, float]]:
    if not segments:
        return []
    path = list(segments[0])
    remaining = list(segments[1:])

    def near(a: tuple, b: tuple) -> bool:
        return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

    changed = True
    while remaining and changed:
        changed = False
        for i, seg in enumerate(remaining):
            if not seg:
                remaining.pop(i); changed = True; break
            if near(seg[0], path[-1]):
                path.extend(seg[1:])
            elif near(seg[-1], path[-1]):
                path.extend(seg[-2::-1])
            elif near(seg[-1], path[0]):
                path = list(seg[:-1]) + path
            elif near(seg[0], path[0]):
                path = seg[:0:-1] + path
            else:
                continue
            remaining.pop(i); changed = True; break

    for seg in remaining:
        path.extend(seg)
    return path


def _subsample(coords: list, n: int) -> list:
    if len(coords) <= n:
        return coords
    step = (len(coords) - 1) / (n - 1)
    return [coords[round(i * step)] for i in range(n)]


def _to_wkt(coords_lon_lat: list[tuple[float, float]]) -> str:
    pts = ", ".join(f"{lon:.6f} {lat:.6f}" for lon, lat in coords_lon_lat)
    return f"LINESTRING({pts})"


# ---------------------------------------------------------------------------
# Overpass helpers
# ---------------------------------------------------------------------------

def _overpass(ql: str, client_timeout: int = 120) -> dict | None:
    for attempt in range(3):
        try:
            resp = requests.get(OVERPASS_URL, params={"data": ql},
                                headers=HEADERS, timeout=client_timeout)
            if resp.status_code == 429:
                wait = 20 * (attempt + 1)
                print(f"  Rate limited — waiting {wait}s...")
                time.sleep(wait)
                continue
            if resp.status_code in (504, 502):
                print(f"  Server timeout (attempt {attempt+1}/3), retrying...")
                time.sleep(10 * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.Timeout:
            print(f"  Client timeout (attempt {attempt+1}/3)")
            time.sleep(5)
        except Exception as exc:
            print(f"  Request error: {exc}")
            return None
    return None


_UKRAINE_BBOX = "47.9,22.6,49.0,26.0"  # fallback if area query times out


def fetch_candidates() -> list[dict]:
    """Return list of {osm_id, name, tags} for all hiking relations in Ukraine."""
    # Try strict area query first (Ukraine administrative boundary)
    ql_area = (
        f'[out:json][timeout:180];\n'
        f'area({_UKRAINE_AREA_ID})->.ukraine;\n'
        f'relation["route"="hiking"]["name"](area.ukraine);\n'
        f'out tags;\n'
    )
    # Fallback: bbox with centroid filter applied in Python
    ql_bbox = (
        f'[out:json][timeout:60];\n'
        f'relation["route"="hiking"]["name"]({_UKRAINE_BBOX});\n'
        f'out tags;\n'
    )
    print("Fetching candidate routes from Overpass (Ukraine only)...")
    data = _overpass(ql_area, client_timeout=200)
    if data:
        print("  Used: Ukraine area boundary")
    else:
        print("  Area query failed, falling back to bbox...")
        data = _overpass(ql_bbox, client_timeout=90)
        if data:
            print("  Used: bbox fallback (Ukraine Carpathians)")
    if not data:
        return []
    results = []
    for el in data.get("elements", []):
        name = el.get("tags", {}).get("name", "").strip()
        if not name:
            continue
        if name.isdigit():
            continue
        if len(name) < 5:
            continue
        results.append({"osm_id": el["id"], "name": name, "tags": el.get("tags", {})})
    return results


def fetch_geometry(osm_id: int) -> list[tuple[float, float]] | None:
    """Fetch full geometry for one relation. Returns (lon, lat) list or None."""
    ql = (
        f'[out:json][timeout:90];\n'
        f'relation({osm_id});\n'
        f'(._;>;);\n'
        f'out body;\n'
    )
    data = _overpass(ql)
    if not data:
        return None

    elements = data.get("elements", [])
    nodes = {
        el["id"]: (el["lat"], el["lon"])
        for el in elements
        if el["type"] == "node" and "lat" in el
    }
    ways: dict[int, list] = {}
    for el in elements:
        if el["type"] == "way":
            pts = [nodes[n] for n in el.get("nodes", []) if n in nodes]
            if pts:
                ways[el["id"]] = pts

    relations = [el for el in elements if el["type"] == "relation"]
    if relations:
        best = max(relations, key=lambda r: sum(1 for m in r.get("members", []) if m["type"] == "way"))
        member_ids = [m["ref"] for m in best.get("members", []) if m["type"] == "way"]
        segments = [ways[wid] for wid in member_ids if wid in ways]
    else:
        segments = list(ways.values())

    if not segments:
        return None

    stitched = _stitch(segments)
    return [(lon, lat) for lat, lon in stitched]  # lon, lat order for WKT


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------

def existing_names() -> set[str]:
    db = SessionLocal()
    try:
        return {r.name for r in db.query(Route.name).all()}
    finally:
        db.close()


def get_or_create_region(db, name: str) -> Region:
    region = db.query(Region).filter_by(name=name).first()
    if not region:
        region = Region(name=name, country="Ukraine")
        db.add(region)
        db.flush()
    return region


def save_route(
    name: str,
    coords_lon_lat: list[tuple[float, float]],
    profile: list[dict],
    elevation_gain: int,
    max_elevation: int,
    dry_run: bool,
) -> bool:
    distance_km = max(1, round(_total_km(coords_lon_lat)))
    difficulty = _estimate_difficulty(distance_km, elevation_gain)
    duration_days = _estimate_duration_days(distance_km, elevation_gain)

    # Centroid for region detection
    lats = [lat for _, lat in coords_lon_lat]
    lons = [lon for lon, _ in coords_lon_lat]
    centroid_lat = sum(lats) / len(lats)
    centroid_lon = sum(lons) / len(lons)
    region_name = _detect_region(centroid_lat, centroid_lon)

    winter_equip = _winter_equipment(profile)
    req_equip = _required_equipment(difficulty, elevation_gain, distance_km, max_elevation, duration_days)
    max_deg = _max_slope_deg(profile)

    print(f"  distance   : {distance_km} km")
    print(f"  elev gain  : {elevation_gain} m  |  max: {max_elevation} m")
    print(f"  difficulty : {difficulty}/5  |  duration: {duration_days} day(s)")
    print(f"  region     : {region_name}")
    print(f"  max slope  : {max_deg:.1f} deg -> winter equip: {winter_equip or 'none'}")
    print(f"  required   : {req_equip or 'none'}")

    if dry_run:
        return True

    wkt = _to_wkt(coords_lon_lat)
    db = SessionLocal()
    try:
        region = get_or_create_region(db, region_name)
        route = Route(
            name=name,
            distance_km=distance_km,
            elevation_gain=elevation_gain,
            max_elevation=max_elevation,
            difficulty=difficulty,
            duration_days=duration_days,
            required_equipment=req_equip or None,
            winter_equipment=winter_equip or None,
            path_geom=WKTElement(wkt, srid=4326),
            elevation_profile=profile,
            region_id=region.id,
        )
        db.add(route)
        db.commit()
        return True
    except Exception as exc:
        db.rollback()
        print(f"  DB error: {exc}")
        return False
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def process(candidate: dict, dry_run: bool) -> bool:
    name = candidate["name"]
    osm_id = candidate["osm_id"]
    print(f"\n>> {name}  (OSM id={osm_id})")

    coords = fetch_geometry(osm_id)
    if not coords:
        print("  SKIP — no geometry")
        return False

    total_km = _total_km(coords)
    print(f"  {len(coords)} pts  |  raw distance: {total_km:.1f} km")

    if total_km < MIN_KM:
        print(f"  SKIP — too short ({total_km:.1f} km < {MIN_KM} km)")
        return False
    if total_km > MAX_KM:
        print(f"  SKIP — too long ({total_km:.1f} km > {MAX_KM} km)")
        return False

    # Build elevation profile from EU DEM
    sampled = _subsample([(lat, lon) for lon, lat in coords], ELEV_SAMPLE)
    print(f"  Fetching elevation for {len(sampled)} sampled points...")
    elevations = await fetch_elevations(sampled)
    if elevations is None:
        print("  SKIP — elevation API failed")
        return False

    if max(elevations) < MIN_MAX_ELEVATION:
        print(f"  SKIP — too low ({max(elevations)} m < {MIN_MAX_ELEVATION} m, not a mountain route)")
        return False

    profile_coords = [(lat, lon) for lon, lat in coords]
    profile_coords_sampled = sampled
    profile = build_elevation_profile(profile_coords_sampled, elevations)

    max_elevation = max(p["elevation"] for p in profile)
    elevation_gain = int(sum(
        max(0, profile[i]["elevation"] - profile[i - 1]["elevation"])
        for i in range(1, len(profile))
    ))

    # Scale km axis to real distance
    raw_profile_km = profile[-1]["km"]
    if raw_profile_km > 0:
        scale = total_km / raw_profile_km
        profile = [{"km": round(p["km"] * scale, 2), "elevation": p["elevation"]} for p in profile]

    ok = save_route(name, coords, profile, elevation_gain, max_elevation, dry_run)
    if ok and not dry_run:
        print("  Saved OK")
    return ok


async def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-discover hiking routes from OSM.")
    parser.add_argument("-n", type=int, default=3, help="Number of routes to add (default: 3)")
    parser.add_argument("--dry-run", action="store_true", help="Preview only, no DB writes")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    args = parser.parse_args()

    if args.dry_run:
        print("DRY RUN — database will not be modified\n")

    # 1. Get all candidates from Overpass
    candidates = fetch_candidates()
    if not candidates:
        print("No candidates returned from Overpass.")
        return
    print(f"Found {len(candidates)} hiking relations in Carpathians.")

    # 2. Exclude already-imported routes
    known = existing_names()
    fresh = [c for c in candidates if c["name"] not in known]
    print(f"New (not in DB): {len(fresh)}")

    if not fresh:
        print("Nothing new to import.")
        return

    # 3. Pick random subset
    rng = random.Random(args.seed)
    picks = rng.sample(fresh, min(args.n, len(fresh)))
    print(f"Selected {len(picks)} route(s) to import.\n")

    # 4. Process each
    ok = 0
    for candidate in picks:
        success = await process(candidate, args.dry_run)
        if success:
            ok += 1
        time.sleep(REQUEST_DELAY)

    print(f"\nDone. {ok}/{len(picks)} routes imported.")


if __name__ == "__main__":
    asyncio.run(main())
