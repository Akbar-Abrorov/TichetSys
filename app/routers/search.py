import uuid
from fastapi import APIRouter, HTTPException
from datetime import date
from typing import Optional
from app.models.flight import (
    FlightSearchRequest, FlightOffer,
    FlightOfferPublic, RevealResponse, SearchResponse,
    InternalSearchResult,
)
from app.services import aggregator
from app.cache import ttl_cache

router = APIRouter(prefix="/search", tags=["search"])


def _to_public(offer: FlightOffer) -> FlightOfferPublic:
    token = str(uuid.uuid4())
    ttl_cache.store_reveal(token, {
        "price": offer.price,
        "currency": offer.currency,
        "book_url": offer.book_url,
        "book_direct_url": offer.book_direct_url,
        "direct_price": offer.direct_price,
    })
    return FlightOfferPublic(
        reveal_token=token,
        provider=offer.provider,
        currency=offer.currency,
        airline=offer.airline,
        flight_number=offer.flight_number,
        origin=offer.origin,
        destination=offer.destination,
        depart_at=offer.depart_at,
        arrive_at=offer.arrive_at,
        duration_minutes=offer.duration_minutes,
        stops=offer.stops,
        is_direct_booking=offer.is_direct_booking,
    )


def _build_response(internal: InternalSearchResult) -> SearchResponse:
    public_results = [_to_public(o) for o in internal.results]
    return SearchResponse(
        results=public_results,
        cheapest_overall=_to_public(internal.cheapest_overall) if internal.cheapest_overall else None,
        cheapest_direct_booking=_to_public(internal.cheapest_direct_booking) if internal.cheapest_direct_booking else None,
        providers_queried=internal.providers_queried,
        providers_failed=internal.providers_failed,
        cached=internal.cached,
        total_found=len(internal.results),
    )


@router.post("/flights", response_model=SearchResponse)
async def search_flights(req: FlightSearchRequest):
    req.origin = req.origin.upper()
    req.destination = req.destination.upper()

    if req.origin == req.destination:
        raise HTTPException(400, "Origin and destination cannot be the same")
    if req.depart_date < date.today():
        raise HTTPException(400, "Departure date cannot be in the past")

    cache_key = ttl_cache.search_key(
        req.origin, req.destination,
        str(req.depart_date), str(req.return_date),
        req.adults, req.currency,
    )

    cached = ttl_cache.get(cache_key)
    if cached:
        cached.cached = True
        return _build_response(cached)

    result = await aggregator.search_all(
        origin=req.origin,
        destination=req.destination,
        depart_date=req.depart_date,
        return_date=req.return_date,
        adults=req.adults,
        currency=req.currency,
    )

    ttl_cache.set(cache_key, result)
    return _build_response(result)


@router.post("/reveal/{token}", response_model=RevealResponse)
async def reveal_price(token: str):
    data = ttl_cache.get_reveal(token)
    if not data:
        raise HTTPException(404, "Token expired or invalid — please search again")
    return RevealResponse(**data)


@router.get("/calendar", tags=["search"])
async def price_calendar(
    origin: str,
    destination: str,
    year: int,
    month: int,
    currency: str = "USD",
):
    """Returns cheapest price per day for the given month — powers the flexible date grid."""
    from app.services.travelpayouts import get_calendar_prices
    return await get_calendar_prices(
        origin.upper(), destination.upper(), year, month, currency
    )
