import uuid
from datetime import datetime, timezone

from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Region(Base):
    __tablename__ = "regions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)

    routes: Mapped[list["Route"]] = relationship("Route", back_populates="region")


class Route(Base):
    __tablename__ = "routes"
    __table_args__ = (
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="ck_route_difficulty_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    distance_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    elevation_gain: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_elevation: Mapped[int | None] = mapped_column(Integer, nullable=True)
    difficulty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_equipment: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    winter_equipment: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    path_geom: Mapped[object | None] = mapped_column(
        Geometry("LINESTRING", srid=4326), nullable=True
    )
    elevation_profile: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    region_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("regions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    region: Mapped["Region | None"] = relationship("Region", back_populates="routes")

    @property
    def region_name(self) -> str | None:
        return self.region.name if self.region else None

    @property
    def coordinates(self) -> list[list[float]] | None:
        if self.path_geom is None:
            return None
        try:
            shape = to_shape(self.path_geom)
            # WKT stores (lon, lat) — Leaflet needs [lat, lon]
            return [[lat, lon] for lon, lat in shape.coords]
        except Exception:
            return None
