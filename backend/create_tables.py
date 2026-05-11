from models.base import Base, engine
from models.user import User, UserProfile  # noqa: F401
from models.route import Region, Route  # noqa: F401
from models.plan import HikingPlan  # noqa: F401

Base.metadata.create_all(engine)
print("All tables created successfully.")
