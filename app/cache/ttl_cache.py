import json
from typing import Any, Optional
from cachetools import TTLCache


# Search results cache — prices change every ~15 min
_cache: TTLCache = TTLCache(maxsize=512, ttl=900)

# Reveal token cache — tokens valid for 30 min (longer than search cache)
_reveal_cache: TTLCache = TTLCache(maxsize=20000, ttl=1800)


def _make_key(*args) -> str:
    return json.dumps(args, default=str, sort_keys=True)


def get(key: str) -> Optional[Any]:
    return _cache.get(key)


def set(key: str, value: Any) -> None:
    _cache[key] = value


def search_key(origin: str, dest: str, depart: str, ret: Optional[str], adults: int, currency: str) -> str:
    return _make_key("search", origin, dest, depart, ret, adults, currency)


def store_reveal(token: str, offer_data: dict) -> None:
    _reveal_cache[token] = offer_data


def get_reveal(token: str) -> Optional[dict]:
    return _reveal_cache.get(token)
