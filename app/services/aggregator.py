"""
Aggregator: queries all providers in parallel, merges results,
and identifies the transparent "book direct" option.
"""
import asyncio
from datetime import date
from typing import Optional
from app.models.flight import FlightOffer, InternalSearchResult
from app.services import travelpayouts, duffel, skyscrapper

# Direct booking URLs for airlines that operate UZ routes
# These let us show "book without our margin" option
AIRLINE_DIRECT_URLS: dict[str, str] = {
    "HY": "https://booking.uzairways.com",          # Uzbekistan Airways
    "OV": "https://pss.silk-avia.com/ibe/search",   # Silk Avia
    "TK": "https://www.turkishairlines.com",         # Turkish Airlines
    "FZ": "https://www.flydubai.com",               # flydubai
    "KC": "https://www.airchina.com.cn",            # Air China
    "SU": "https://www.aeroflot.ru",                # Aeroflot
    "RJ": "https://www.rj.com",                     # Royal Jordanian
    "WY": "https://www.omanair.com",                # Oman Air
}


async def search_all(  # noqa: C901
    origin: str,
    destination: str,
    depart_date: date,
    return_date: Optional[date],
    adults: int,
    currency: str,
) -> InternalSearchResult:
    providers_failed: list[str] = []

    # Fire all three providers at the same time
    tp_task = travelpayouts.search(origin, destination, depart_date, return_date, currency)
    duffel_task = duffel.search(origin, destination, depart_date, return_date, adults, currency)
    sky_task = skyscrapper.search(origin, destination, depart_date, return_date, adults, currency)

    results_raw = await asyncio.gather(tp_task, duffel_task, sky_task, return_exceptions=True)

    all_offers: list[FlightOffer] = []
    provider_names = ["travelpayouts", "duffel", "skyscrapper"]

    for name, result in zip(provider_names, results_raw):
        if isinstance(result, Exception) or result is None:
            providers_failed.append(name)
        else:
            all_offers.extend(result)

    providers_queried = [p for p in provider_names if p not in providers_failed]

    # Attach direct booking URL when we know the airline's own site
    for offer in all_offers:
        direct_url = AIRLINE_DIRECT_URLS.get(offer.airline)
        if direct_url:
            offer.book_direct_url = direct_url

    # Deduplicate: same airline + same depart time + similar price → keep cheapest
    all_offers = _deduplicate(all_offers)

    # Sort by price ascending
    all_offers.sort(key=lambda o: o.price)

    cheapest_overall = all_offers[0] if all_offers else None

    # "Book direct" = offer where we know the airline's own site
    # We show this even if it costs the same — no middleman margin
    direct_options = [o for o in all_offers if o.book_direct_url]
    cheapest_direct = direct_options[0] if direct_options else None

    return InternalSearchResult(
        results=all_offers[:20],
        cheapest_overall=cheapest_overall,
        cheapest_direct_booking=cheapest_direct,
        providers_queried=providers_queried,
        providers_failed=providers_failed,
        cached=False,
    )


def _deduplicate(offers: list[FlightOffer]) -> list[FlightOffer]:
    """Remove near-duplicate results across providers."""
    seen: dict[str, FlightOffer] = {}
    for offer in offers:
        # Key: airline + depart datetime (first 16 chars = YYYY-MM-DDTHH:MM)
        key = f"{offer.airline}_{offer.depart_at[:16]}_{offer.stops}"
        if key not in seen or offer.price < seen[key].price:
            seen[key] = offer
    return list(seen.values())
