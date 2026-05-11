import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.base import SessionLocal
from models.route import Route

db = SessionLocal()
route = db.query(Route).order_by(Route.name).first()
db.close()
print("Route:", route.name)
print("elevation_profile:", json.dumps(route.elevation_profile, indent=2))
