from datetime import date as DateType
from typing import Optional

from fastapi import APIRouter
from services.weather import get_weather_for_date

router = APIRouter()

_REGION_CENTERS = {
    "Chornohora": (48.15, 24.50),
    "Svydovets":  (48.22, 24.18),
}


@router.get("/")
async def carpathian_weather(date: Optional[DateType] = None):
    """
    Current or forecasted weather for both Carpathian regions.
    Pass ?date=YYYY-MM-DD to get the forecast for a specific date (up to 5 days ahead).
    """
    results = {}
    for name, (lat, lon) in _REGION_CENTERS.items():
        results[name] = await get_weather_for_date(lat, lon, date)
    return results
