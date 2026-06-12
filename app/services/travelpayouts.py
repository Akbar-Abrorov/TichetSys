"""
Travelpayouts (Aviasales) Data API
Docs: https://travelpayouts.github.io/slate/
Free tier: cached prices (updated every few hours), no real-time cost
Revenue model: affiliate commission when user books via our link
"""
import httpx
from datetime import date
from typing import Optional
from app.models.flight import FlightOffer
from app.config import settings

BASE = "https://api.travelpayouts.com/v1"
AFFILIATE_MARKER = "chipta_uz"  # replace with your Travelpayouts marker ID


async def search(
    origin: str,
    destination: str,
    depart_date: date,
    return_date: Optional[date],
    currency: str,
) -> list[FlightOffer]:
    if not settings.travelpayouts_token:
        return []

    params = {
        "origin": origin,
        "destination": destination,
        "depart_date": depart_date.strftime("%Y-%m"),
        "currency": currency,
        "token": settings.travelpayouts_token,
        "one_way": "false" if return_date else "true",
    }
    if return_date:
        params["return_date"] = return_date.strftime("%Y-%m")

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{BASE}/prices/cheap", params=params)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPError, Exception):
        return []

    offers: list[FlightOffer] = []
    flights = data.get("data", {}).get(destination, {})

    for flight_num, details in flights.items():
        try:
            book_url = (
                f"https://www.aviasales.com/search/{origin}{depart_date.strftime('%d%m')}"
                f"{destination}1?marker={AFFILIATE_MARKER}"
            )
            offers.append(FlightOffer(
                provider="travelpayouts",
                price=float(details["price"]),
                currency=currency,
                airline=details.get("airline", "Unknown"),
                flight_number=flight_num,
                origin=origin,
                destination=destination,
                depart_at=details.get("departure_at", ""),
                arrive_at=details.get("return_at", details.get("departure_at", "")),
                duration_minutes=details.get("duration", 0),
                stops=details.get("transfers", 0),
                is_direct_booking=False,
                book_url=book_url,
            ))
        except (KeyError, ValueError):
            continue

    return offers


async def get_calendar_prices(
    origin: str,
    destination: str,
    year: int,
    month: int,
    currency: str = "USD",
) -> dict:
    """Returns a dict of {date: price} for the whole month — used for flexible date grid."""
    if not settings.travelpayouts_token:
        return {}

    params = {
        "origin": origin,
        "destination": destination,
        "depart_date": f"{year}-{month:02d}",
        "currency": currency,
        "token": settings.travelpayouts_token,
        "one_way": "true",
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{BASE}/prices/calendar", params=params)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPError, Exception):
        return {}

    calendar: dict = {}
    for entry in data.get("data", []):
        try:
            calendar[entry["depart_date"]] = entry["price"]
        except KeyError:
            continue

    return calendar
