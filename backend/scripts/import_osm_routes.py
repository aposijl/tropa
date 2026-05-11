#!/usr/bin/env python3
"""
Fetch real GPS hiking route geometries from OpenStreetMap via Overpass API
and update path_geom in the routes table.

Usage (run from the backend/ directory so .env is found):
    python scripts/import_osm_routes.py           # update DB
    python scripts/import_osm_routes.py --dry-run # print WKT, skip DB writes

Requires: pip install requests
"""

import argparse
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

import requests
from sqlalchemy import text

# Allow importing backend modules when run from backend/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.base import engine  # noqa: E402  (after sys.path fix)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

ROUTES_TO_FETCH = [
    {"db_name": "Hoverla from Zaroslyak",
     "osm_queries": ["Говерла"]},
    {"db_name": "Petros from Lazeshchyna",
     "osm_queries": ["Петрос"]},
    {"db_name": "Pip Ivan via Dzembronya",
     "osm_queries": ["Піп Іван"]},
    {"db_name": "Blyznytsia from Dragobrat",
     "osm_queries": ["Rakhiv-Blyznytsyia", "Ясіня - Драгобрат", "Близниця"]},
    # Chornohora ridge traverse: clip the long-distance route to ridge bbox
    # Ridge bbox: Hoverla (48.159N,24.500E) → Pip Ivan (48.078N,24.611E) + margin
    {"db_name": "Chornohora Ridge Traverse (Hoverla – Pip Ivan)",
     "osm_queries": ["Закарпатський туристичний шлях", "Східно-Карпатський туристичний шлях"],
     "clip_bbox": "48.05,24.45,48.20,24.65"},
]

# Carpathians bounding box: (south, west, north, east)
BBOX = "47.5,22.0,49.5,26.5"

# Seconds to wait between Overpass requests (be a good citizen)
REQUEST_DELAY = 3


# ---------------------------------------------------------------------------
# Step 1 — Overpass API
# ---------------------------------------------------------------------------

HEADERS = {
    "User-Agent": "TropaHikingApp/1.0 (educational project; contact badiulkoira2004@gmail.com)",
    "Accept": "application/json",
}


def fetch_overpass(query: str, clip_bbox: str | None = None) -> dict | None:
    """Query Overpass API and return parsed JSON, or None on failure.

    clip_bbox: coordinates are filtered in Python after fetching the full route.
               Format: "south,west,north,east"
    """
    overpass_ql = (
        f'[out:json][timeout:90];\n'
        f'relation["route"="hiking"]["name"~"{query}",i]({BBOX});\n'
        f'(._;>;);\n'
        f'out body;\n'
    )
    for attempt in range(3):
        try:
            # GET with URL-encoded query is most compatible with Overpass
            resp = requests.get(
                OVERPASS_URL,
                params={"data": overpass_ql},
                headers=HEADERS,
                timeout=120,
            )
            if resp.status_code == 429:
                wait = 15 * (attempt + 1)
                print(f"  Rate limited — waiting {wait}s before retry...")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.Timeout:
            print(f"  Timeout on attempt {attempt + 1}/3")
            time.sleep(5)
        except Exception as exc:
            print(f"  Request error: {exc}")
            return None
    return None


# ---------------------------------------------------------------------------
# Step 2 — Parse geometry
# ---------------------------------------------------------------------------

def _parse_clip_bbox(clip: str) -> tuple[float, float, float, float]:
    """Parse "south,west,north,east" string into floats."""
    s, w, n, e = (float(x) for x in clip.split(","))
    return s, w, n, e


def _clip_to_bbox(
    coords_lon_lat: list[tuple[float, float]],
    clip: str,
) -> list[tuple[float, float]]:
    """
    Keep only the longest contiguous run of (lon, lat) points whose lat/lon
    fall within the clip bbox. This extracts the relevant section of a long-
    distance route (e.g. just the Chornohora ridge from a national trail).
    """
    south, west, north, east = _parse_clip_bbox(clip)

    def inside(lon: float, lat: float) -> bool:
        return south <= lat <= north and west <= lon <= east

    # Find all contiguous runs of in-bbox points
    runs: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    for pt in coords_lon_lat:
        if inside(*pt):
            current.append(pt)
        else:
            if current:
                runs.append(current)
                current = []
    if current:
        runs.append(current)

    if not runs:
        return []

    # Return the longest contiguous run
    best = max(runs, key=len)
    print(f"  clip: kept {len(best)} of {len(coords_lon_lat)} pts "
          f"(longest run of {len(runs)} bbox segment(s))")
    return best


def parse_geometry(data: dict, clip_bbox: str | None = None) -> list[tuple[float, float]] | None:
    """
    Extract an ordered (lon, lat) list from an Overpass response.

    Returns coordinates in PostGIS/WKT order (longitude first) so they can
    be passed directly to ST_GeomFromText('LINESTRING(...)', 4326).
    The models/route.py @property swaps them back to [lat, lon] for Leaflet.
    """
    elements = data.get("elements", [])
    if not elements:
        return None

    # Index nodes: osm_id → (lat, lon)
    nodes: dict[int, tuple[float, float]] = {
        el["id"]: (el["lat"], el["lon"])
        for el in elements
        if el["type"] == "node" and "lat" in el
    }

    # Index ways: osm_id → [(lat, lon), ...]
    ways: dict[int, list[tuple[float, float]]] = {}
    for el in elements:
        if el["type"] == "way":
            pts = [nodes[n] for n in el.get("nodes", []) if n in nodes]
            if pts:
                ways[el["id"]] = pts

    relations = [el for el in elements if el["type"] == "relation"]

    if not relations:
        # No relation — stitch all available ways in order
        if not ways:
            return None
        all_segments = list(ways.values())
        print(f"  no relation in response, stitching {len(all_segments)} ways directly")
        stitched = _stitch_ways(all_segments)
        result = _to_lon_lat(stitched) if stitched else None
        if result and clip_bbox:
            result = _clip_to_bbox(result, clip_bbox)
        return result or None

    # Log all found relations so the user can see what OSM returned
    for rel in relations:
        name = rel.get("tags", {}).get("name", "unnamed")
        n_ways = sum(1 for m in rel.get("members", []) if m["type"] == "way")
        print(f"  found relation: {name!r}  ({n_ways} member ways)")

    # Pick the relation with the most member ways (usually the most complete)
    best = max(
        relations,
        key=lambda r: sum(1 for m in r.get("members", []) if m["type"] == "way"),
    )
    member_ids = [m["ref"] for m in best.get("members", []) if m["type"] == "way"]
    way_segments = [ways[wid] for wid in member_ids if wid in ways]

    if not way_segments:
        # Relation found but its ways weren't in the response (e.g. clip-bbox mode)
        # Fall back to all available ways
        way_segments = list(ways.values())
        print(f"  relation has no clipped ways, stitching {len(way_segments)} raw ways")

    if not way_segments:
        return None

    stitched = _stitch_ways(way_segments)
    result = _to_lon_lat(stitched)
    if clip_bbox and result:
        result = _clip_to_bbox(result, clip_bbox)
    return result or None


def _to_lon_lat(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Swap (lat, lon) pairs from OSM/Overpass to (lon, lat) for WKT/PostGIS."""
    return [(lon, lat) for lat, lon in pts]


def _stitch_ways(
    segments: list[list[tuple[float, float]]],
    tol: float = 0.0005,  # ~50 m at mid-latitudes
) -> list[tuple[float, float]]:
    """
    Greedily stitch ordered way segments into one continuous path.

    OSM relation members are already in route order, but adjacent ways share
    one endpoint that may need deduplication, and some ways must be reversed.
    """
    if not segments:
        return []

    path = list(segments[0])
    remaining = list(segments[1:])

    def near(a: tuple[float, float], b: tuple[float, float]) -> bool:
        return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

    changed = True
    while remaining and changed:
        changed = False
        for i, seg in enumerate(remaining):
            if not seg:
                remaining.pop(i)
                changed = True
                break

            if near(seg[0], path[-1]):
                # seg[0] == path end → append seg forward, skip duplicate
                path.extend(seg[1:])
            elif near(seg[-1], path[-1]):
                # seg[-1] == path end → append seg reversed, skip duplicate
                path.extend(seg[-2::-1])
            elif near(seg[-1], path[0]):
                # seg[-1] == path start → prepend seg forward, skip duplicate
                path = list(seg[:-1]) + path
            elif near(seg[0], path[0]):
                # seg[0] == path start → prepend seg reversed, skip duplicate
                # seg[:0:-1] == [seg[-1], seg[-2], ..., seg[1]]
                path = seg[:0:-1] + path
            else:
                continue  # no connection found yet

            remaining.pop(i)
            changed = True
            break

    if remaining:
        skipped = sum(len(s) for s in remaining)
        print(
            f"  Warning: {len(remaining)} disconnected segment(s) "
            f"({skipped} pts) appended without stitching"
        )
        for seg in remaining:
            path.extend(seg)

    return path


# ---------------------------------------------------------------------------
# Step 3 — Convert to WKT + calculate distance
# ---------------------------------------------------------------------------

def to_wkt(coords_lon_lat: list[tuple[float, float]]) -> str:
    """Build a PostGIS-compatible LINESTRING WKT from (lon, lat) pairs."""
    pts = ", ".join(f"{lon:.6f} {lat:.6f}" for lon, lat in coords_lon_lat)
    return f"LINESTRING({pts})"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    import math
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


def calculate_total_km(coords_lon_lat: list[tuple[float, float]]) -> float:
    """Total haversine distance of the route in km (coords are lon, lat)."""
    total = 0.0
    for i in range(1, len(coords_lon_lat)):
        lon1, lat1 = coords_lon_lat[i - 1]
        lon2, lat2 = coords_lon_lat[i]
        total += _haversine_km(lat1, lon1, lat2, lon2)
    return total


# ---------------------------------------------------------------------------
# Step 4 — Update database
# ---------------------------------------------------------------------------

def update_db(db_name: str, wkt: str, coords_lon_lat: list[tuple[float, float]]) -> bool:
    """Update path_geom and distance_km for a single route. Returns True on success."""
    total_km = calculate_total_km(coords_lon_lat)
    distance_km = max(1, round(total_km))

    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT id FROM routes WHERE name = :name"),
            {"name": db_name},
        ).fetchone()

        if not row:
            print(f"  Route not found in DB: {db_name!r}")
            return False

        conn.execute(
            text(
                "UPDATE routes "
                "SET path_geom = ST_GeomFromText(:wkt, 4326), "
                "    distance_km = :km "
                "WHERE id = :id"
            ),
            {"wkt": wkt, "km": distance_km, "id": row[0]},
        )
        conn.commit()
        print(f"  distance_km updated: {distance_km} km  (raw {total_km:.2f} km)")
        return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import real OSM hiking geometries into the Tropa DB."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and parse geometry but do not write to the database.",
    )
    args = parser.parse_args()

    if args.dry_run:
        print("DRY RUN — database will not be modified\n")

    for item in ROUTES_TO_FETCH:
        db_name = item["db_name"]
        queries = item["osm_queries"]

        print(f">> {db_name}")

        clip_bbox = item.get("clip_bbox")
        coords = None
        for query in queries:
            print(f"  Querying Overpass for: {query!r}")
            data = fetch_overpass(query, clip_bbox=clip_bbox)
            if data is None:
                print("  Overpass request failed, trying next query...")
                time.sleep(REQUEST_DELAY)
                continue
            coords = parse_geometry(data, clip_bbox=clip_bbox)
            if coords is not None:
                break
            print("  No geometry found, trying next query...")
            time.sleep(REQUEST_DELAY)

        if coords is None:
            print("  SKIP — exhausted all queries\n")
            time.sleep(REQUEST_DELAY)
            continue

        wkt = to_wkt(coords)
        print(f"  {len(coords)} coordinate points  |  WKT size: {len(wkt)} chars")

        if args.dry_run:
            sample = coords[:2] + (["..."] if len(coords) > 4 else []) + coords[-2:]
            print(f"  sample coords (lon, lat): {sample}")
            real_km = calculate_total_km(coords)
            print(f"  real distance: {real_km:.2f} km")
        else:
            ok = update_db(db_name, wkt, coords)
            print(f"  {'Updated OK' if ok else 'FAILED'}")

        print()
        time.sleep(REQUEST_DELAY)

    print("Done.")


if __name__ == "__main__":
    main()
