from pydantic import BaseModel
from typing import Optional
from datetime import date


class FlightSearchRequest(BaseModel):
    origin: str
    destination: str
    depart_date: date
    return_date: Optional[date] = None
    adults: int = 1
    currency: str = "USD"


# Internal model — includes price and booking URLs, used by aggregator + cache
class FlightOffer(BaseModel):
    provider: str
    price: float
    currency: str
    airline: str
    flight_number: Optional[str]
    origin: str
    destination: str
    depart_at: str
    arrive_at: str
    duration_minutes: int
    stops: int
    is_direct_booking: bool
    book_url: str
    book_direct_url: Optional[str] = None
    direct_price: Optional[float] = None


# Internal search result — stored in cache with full prices
class InternalSearchResult(BaseModel):
    results: list[FlightOffer]
    cheapest_overall: Optional[FlightOffer]
    cheapest_direct_booking: Optional[FlightOffer]
    providers_queried: list[str]
    providers_failed: list[str]
    cached: bool


# Public model — price and booking links stripped, replaced by reveal_token
class FlightOfferPublic(BaseModel):
    reveal_token: str
    provider: str
    currency: str
    airline: str
    flight_number: Optional[str]
    origin: str
    destination: str
    depart_at: str
    arrive_at: str
    duration_minutes: int
    stops: int
    is_direct_booking: bool


# What the reveal endpoint returns after the user watches an ad
class RevealResponse(BaseModel):
    price: float
    currency: str
    book_url: str
    book_direct_url: Optional[str] = None
    direct_price: Optional[float] = None


# Public search response — no prices, only tokens
class SearchResponse(BaseModel):
    results: list[FlightOfferPublic]
    cheapest_overall: Optional[FlightOfferPublic]
    cheapest_direct_booking: Optional[FlightOfferPublic]
    providers_queried: list[str]
    providers_failed: list[str]
    cached: bool
    total_found: int
