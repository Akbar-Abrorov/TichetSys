"""
Amadeus Flight Offers Search API
Docs: https://developers.amadeus.com/self-service/category/flights/api-doc/flight-offers-search
Free sandbox: test data only, switch AMADEUS_ENV=production for live
OAuth2: fetches a token automatically, tokens last 30 min
"""
import httpx
import time
from datetime import date
from typing import Optional
from app.models.flight import FlightOffer
from app.config import settings

_TEST_BASE = "https://test.api.amadeus.com"
_PROD_BASE = "https://api.amadeus.com"

# Simple in-memory token store — Amadeus tokens last 30 min
_token_cache: dict = {"token": None, "expires_at": 0}


def _base_url() -> str:
    return _PROD_BASE if settings.amadeus_env == "production" else _TEST_BASE


async def _get_token() -> Optional[str]:
    """Fetches or reuses an OAuth2 bearer token."""
    if not settings.amadeus_client_id or not settings.amadeus_client_secret:
        return None

    if _token_cache["token"] and time.time() < _token_cache["expires_at"]:
        return _token_cache["token"]

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{_base_url()}/v1/security/oauth2/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": settings.amadeus_client_id,
                    "client_secret": settings.amadeus_client_secret,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            resp.raise_for_status()
            body = resp.json()
            _token_cache["token"] = body["access_token"]
            _token_cache["expires_at"] = time.time() + body.get("expires_in", 1799) - 60
            return _token_cache["token"]
    except (httpx.HTTPError, KeyError):
        return None


async def search(
    origin: str,
    destination: str,
    depart_date: date,
    return_date: Optional[date],
    adults: int,
    currency: str,
) -> list[FlightOffer]:
    token = await _get_token()
    if not token:
        return []

    params = {
        "originLocationCode": origin,
        "destinationLocationCode": destination,
        "departureDate": depart_date.isoformat(),
        "adults": adults,
        "currencyCode": currency,
        "max": 10,
    }
    if return_date:
        params["returnDate"] = return_date.isoformat()

    headers = {"Authorization": f"Bearer {token}"}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                f"{_base_url()}/v2/shopping/flight-offers",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPError, Exception):
        return []

    offers: list[FlightOffer] = []
    for item in data.get("data", []):
        try:
            price = float(item["price"]["grandTotal"])
            itinerary = item["itineraries"][0]
            segments = itinerary["segments"]
            first_seg = segments[0]
            last_seg = segments[-1]
            stops = len(segments) - 1

            # Parse ISO 8601 duration PT2H30M → minutes
            raw_duration = itinerary.get("duration", "PT0M")
            duration_min = _parse_duration(raw_duration)

            airline = first_seg["carrierCode"]
            flight_num = f"{airline}{first_seg['number']}"

            offers.append(FlightOffer(
                provider="amadeus",
                price=price,
                currency=currency,
                airline=airline,
                flight_number=flight_num,
                origin=first_seg["departure"]["iataCode"],
                destination=last_seg["arrival"]["iataCode"],
                depart_at=first_seg["departure"].get("at", ""),
                arrive_at=last_seg["arrival"].get("at", ""),
                duration_minutes=duration_min,
                stops=stops,
                is_direct_booking=False,
                book_url=f"https://www.amadeus.com/",
            ))
        except (KeyError, ValueError, TypeError, IndexError):
            continue

    return offers


def _parse_duration(iso: str) -> int:
    """Converts 'PT2H30M' → 150 minutes."""
    import re
    h = int(m.group(1)) if (m := re.search(r"(\d+)H", iso)) else 0
    mins = int(m.group(1)) if (m := re.search(r"(\d+)M", iso)) else 0
    return h * 60 + mins
