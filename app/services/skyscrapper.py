"""
Sky Scrapper API via RapidAPI — scrapes Skyscanner under the hood
Docs: rapidapi.com/apiheya/api/sky-scrapper
Free tier: 50 requests/month, no credit card required
Sign up at rapidapi.com → search "Sky Scrapper" → Subscribe to Basic (free)

Two-step process:
  1. Search for itinerary  → returns a sessionId
  2. Poll results with sessionId → returns flight offers
"""
import httpx
from datetime import date
from typing import Optional
from app.models.flight import FlightOffer
from app.config import settings

BASE = "https://sky-scrapper.p.rapidapi.com/api/v2/flights"


def _headers() -> dict:
    return {
        "X-RapidAPI-Key": settings.rapidapi_key,
        "X-RapidAPI-Host": "sky-scrapper.p.rapidapi.com",
    }


async def _get_airport_entity_id(client: httpx.AsyncClient, iata: str) -> Optional[str]:
    """Sky Scrapper needs an internal entityId, not just the IATA code."""
    try:
        resp = await client.get(
            "https://sky-scrapper.p.rapidapi.com/api/v1/flights/searchAirport",
            params={"query": iata, "locale": "en-US"},
            headers=_headers(),
            timeout=8,
        )
        resp.raise_for_status()
        data = resp.json()
        airports = data.get("data", [])
        if airports:
            return airports[0].get("entityId")
    except (httpx.HTTPError, Exception):
        pass
    return None


async def search(
    origin: str,
    destination: str,
    depart_date: date,
    return_date: Optional[date],
    adults: int,
    currency: str,
) -> list[FlightOffer]:
    if not settings.rapidapi_key:
        return []

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            # Resolve IATA → entityId (Sky Scrapper requirement)
            origin_id, dest_id = await _get_airport_entity_id(client, origin), await _get_airport_entity_id(client, destination)
            if not origin_id or not dest_id:
                return []

            params = {
                "originSkyId": origin,
                "destinationSkyId": destination,
                "originEntityId": origin_id,
                "destinationEntityId": dest_id,
                "date": depart_date.isoformat(),
                "adults": adults,
                "currency": currency,
                "market": "en-US",
                "countryCode": "US",
            }
            if return_date:
                params["returnDate"] = return_date.isoformat()

            resp = await client.get(f"{BASE}/searchFlights", params=params, headers=_headers())
            resp.raise_for_status()
            data = resp.json()
    except (httpx.HTTPError, Exception):
        return []

    offers: list[FlightOffer] = []
    itineraries = data.get("data", {}).get("itineraries", [])

    for item in itineraries[:10]:
        try:
            price = float(item["price"]["raw"])
            legs = item.get("legs", [])
            if not legs:
                continue
            leg = legs[0]
            segments = leg.get("segments", [])
            first_seg = segments[0] if segments else {}
            last_seg = segments[-1] if segments else {}

            airline = leg.get("carriers", {}).get("marketing", [{}])[0].get("alternateId", "??")
            stops = leg.get("stopCount", 0)
            duration_min = leg.get("durationInMinutes", 0)

            deep_link = item.get("deeplink", "https://www.skyscanner.com")

            offers.append(FlightOffer(
                provider="skyscrapper",
                price=price,
                currency=currency,
                airline=airline,
                flight_number=first_seg.get("flightNumber", ""),
                origin=leg.get("origin", {}).get("displayCode", origin),
                destination=leg.get("destination", {}).get("displayCode", destination),
                depart_at=leg.get("departure", ""),
                arrive_at=leg.get("arrival", ""),
                duration_minutes=duration_min,
                stops=stops,
                is_direct_booking=False,
                book_url=deep_link,
            ))
        except (KeyError, ValueError, TypeError, IndexError):
            continue

    return offers
