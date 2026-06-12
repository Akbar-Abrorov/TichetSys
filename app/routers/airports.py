"""
Static airport lookup — autocomplete for the search form.
Focuses on routes relevant to Uzbekistan travelers.
"""
from fastapi import APIRouter
from typing import Optional

router = APIRouter(prefix="/airports", tags=["airports"])

# Curated list: all UZ airports + most popular international destinations from TAS
AIRPORTS = [
    # Uzbekistan
    {"iata": "TAS", "name": "Tashkent International", "city": "Tashkent", "country": "UZ"},
    {"iata": "SKD", "name": "Samarkand International", "city": "Samarkand", "country": "UZ"},
    {"iata": "BHK", "name": "Bukhara International", "city": "Bukhara", "country": "UZ"},
    {"iata": "UGC", "name": "Urgench International", "city": "Urgench", "country": "UZ"},
    {"iata": "FEG", "name": "Fergana International", "city": "Fergana", "country": "UZ"},
    {"iata": "NVI", "name": "Navoi International", "city": "Navoi", "country": "UZ"},
    {"iata": "KSQ", "name": "Karshi Airport", "city": "Karshi", "country": "UZ"},
    {"iata": "TMZ", "name": "Termez Airport", "city": "Termez", "country": "UZ"},
    # Most popular international from TAS
    {"iata": "IST", "name": "Istanbul Airport", "city": "Istanbul", "country": "TR"},
    {"iata": "DXB", "name": "Dubai International", "city": "Dubai", "country": "AE"},
    {"iata": "SVO", "name": "Sheremetyevo", "city": "Moscow", "country": "RU"},
    {"iata": "DME", "name": "Domodedovo", "city": "Moscow", "country": "RU"},
    {"iata": "JFK", "name": "John F Kennedy International", "city": "New York", "country": "US"},
    {"iata": "ALA", "name": "Almaty International", "city": "Almaty", "country": "KZ"},
    {"iata": "PEK", "name": "Beijing Capital", "city": "Beijing", "country": "CN"},
    {"iata": "DEL", "name": "Indira Gandhi International", "city": "New Delhi", "country": "IN"},
    {"iata": "ICN", "name": "Incheon International", "city": "Seoul", "country": "KR"},
    {"iata": "GYD", "name": "Heydar Aliyev International", "city": "Baku", "country": "AZ"},
    {"iata": "MCT", "name": "Muscat International", "city": "Muscat", "country": "OM"},
    {"iata": "AMM", "name": "Queen Alia International", "city": "Amman", "country": "JO"},
    {"iata": "FRA", "name": "Frankfurt Airport", "city": "Frankfurt", "country": "DE"},
    {"iata": "LHR", "name": "Heathrow", "city": "London", "country": "GB"},
    {"iata": "CDG", "name": "Charles de Gaulle", "city": "Paris", "country": "FR"},
    {"iata": "MXP", "name": "Milan Malpensa", "city": "Milan", "country": "IT"},
    {"iata": "FCO", "name": "Leonardo da Vinci", "city": "Rome", "country": "IT"},
    {"iata": "KBL", "name": "Kabul International", "city": "Kabul", "country": "AF"},
    {"iata": "KHI", "name": "Jinnah International", "city": "Karachi", "country": "PK"},
]


@router.get("/")
async def list_airports(q: Optional[str] = None):
    """Search airports by IATA code, city, or name."""
    if not q:
        return AIRPORTS
    q_lower = q.lower()
    return [
        a for a in AIRPORTS
        if q_lower in a["iata"].lower()
        or q_lower in a["city"].lower()
        or q_lower in a["name"].lower()
    ]
