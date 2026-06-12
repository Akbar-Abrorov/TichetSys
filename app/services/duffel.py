"""
Duffel API — modern NDC flight aggregator
Docs: https://duffel.com/docs/api
Free sandbox: sign up at app.duffel.com, get a key starting with "duffel_test_"
No business verification needed for sandbox. Production needs approval.

How it works (2-step):
  1. POST /air/offer_requests  → creates a search, returns offer_request_id
  2. GET  /air/offers          → returns actual flight offers for that request
"""
import httpx
from datetime import date
from typing import Optional
from app.models.flight import FlightOffer
from app.config import settings

BASE = "https://api.duffel.com"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.duffel_api_key}",
        "Duffel-Version": "v2",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


async def search(
    origin: str,
    destination: str,
    depart_date: date,
    return_date: Optional[date],
    adults: int,
    currency: str,
) -> list[FlightOffer]:
    if not settings.duffel_api_key:
        return []

    slices = [{"origin": origin, "destination": destination, "departure_date": depart_date.isoformat()}]
    if return_date:
        slices.append({"origin": destination, "destination": origin, "departure_date": return_date.isoformat()})

    payload = {
        "data": {
            "slices": slices,
            "passengers": [{"type": "adult"} for _ in range(adults)],
            "cabin_class": "economy",
            "currency": currency,
        }
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            # Step 1: create offer request
            req_resp = await client.post(
                f"{BASE}/air/offer_requests",
                json=payload,
                headers=_headers(),
                params={"return_offers": "true"},  # get offers in one call
            )
            req_resp.raise_for_status()
            req_data = req_resp.json()
    except (httpx.HTTPError, Exception):
        return []

    offers: list[FlightOffer] = []

    for item in req_data.get("data", {}).get("offers", [])[:10]:
        try:
            price = float(item["total_amount"])
            item_currency = item.get("total_currency", currency)
            slice_0 = item["slices"][0]
            segments = slice_0["segments"]
            first_seg = segments[0]
            last_seg = segments[-1]
            stops = len(segments) - 1

            airline_code = first_seg["operating_carrier"]["iata_code"]
            airline_name = first_seg["operating_carrier"].get("name", airline_code)
            flight_num = f"{airline_code}{first_seg.get('operating_carrier_flight_number', '')}"

            # Parse duration PT2H30M → minutes
            raw_dur = slice_0.get("duration", "PT0M")
            duration_min = _parse_duration(raw_dur)

            offers.append(FlightOffer(
                provider="duffel",
                price=price,
                currency=item_currency,
                airline=airline_code,
                flight_number=flight_num,
                origin=first_seg["origin"]["iata_code"],
                destination=last_seg["destination"]["iata_code"],
                depart_at=first_seg.get("departing_at", ""),
                arrive_at=last_seg.get("arriving_at", ""),
                duration_minutes=duration_min,
                stops=stops,
                is_direct_booking=False,
                book_url=f"https://app.duffel.com/",  # replaced with booking link when production
            ))
        except (KeyError, ValueError, TypeError, IndexError):
            continue

    return offers


def _parse_duration(iso: str) -> int:
    import re
    h = int(m.group(1)) if (m := re.search(r"(\d+)H", iso)) else 0
    mins = int(m.group(1)) if (m := re.search(r"(\d+)M", iso)) else 0
    return h * 60 + mins
