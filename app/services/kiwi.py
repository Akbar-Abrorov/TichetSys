"""
Kiwi.com Tequila API
Docs: https://tequila.kiwi.com/portal/docs/tequila_api/search_api
Free tier: up to 50k MAU, then needs negotiation
Key feature: finds self-transfer combos that airlines don't show
e.g. TAS -> DXB -> IST cheaper than direct TAS -> IST
"""
import httpx
from datetime import date, timedelta
from typing import Optional
from app.models.flight import FlightOffer
from app.config import settings

BASE = "https://api.tequila.kiwi.com"


async def search(
    origin: str,
    destination: str,
    depart_date: date,
    return_date: Optional[date],
    adults: int,
    currency: str,
) -> list[FlightOffer]:
    if not settings.kiwi_api_key:
        return []

    # Allow ±3 days flexibility to find cheaper options
    date_from = depart_date - timedelta(days=0)
    date_to = depart_date + timedelta(days=3)

    params = {
        "fly_from": origin,
        "fly_to": destination,
        "date_from": date_from.strftime("%d/%m/%Y"),
        "date_to": date_to.strftime("%d/%m/%Y"),
        "adults": adults,
        "curr": currency,
        "limit": 10,
        "sort": "price",
        "partner": "picky",
    }
    if return_date:
        params["return_from"] = return_date.strftime("%d/%m/%Y")
        params["return_to"] = (return_date + timedelta(days=3)).strftime("%d/%m/%Y")

    headers = {"apikey": settings.kiwi_api_key}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(f"{BASE}/v2/search", params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPError, Exception):
        return []

    offers: list[FlightOffer] = []
    for item in data.get("data", []):
        try:
            # Each "route" in Kiwi is one leg; count layovers
            route_legs = item.get("route", [])
            stops = max(0, len(route_legs) - 1)
            airline = route_legs[0].get("airline", "Unknown") if route_legs else "Unknown"
            first_leg_num = route_legs[0].get("flight_no", "") if route_legs else ""

            offers.append(FlightOffer(
                provider="kiwi",
                price=float(item["price"]),
                currency=currency,
                airline=airline,
                flight_number=first_leg_num,
                origin=origin,
                destination=destination,
                depart_at=item.get("local_departure", ""),
                arrive_at=item.get("local_arrival", ""),
                duration_minutes=item.get("duration", {}).get("total", 0) // 60,
                stops=stops,
                is_direct_booking=False,
                book_url=item.get("deep_link", f"https://www.kiwi.com/"),
            ))
        except (KeyError, ValueError, TypeError):
            continue

    return offers
