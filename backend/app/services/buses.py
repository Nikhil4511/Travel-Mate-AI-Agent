"""Bus search links. TravelMate shows NO bus fares, timetables or seat counts of its own.

AbhiBus publishes a public, read-only interface for agents (https://www.abhibus.com/agents.md): a city search at
`/abus-autocompleter/api/v1/results?s=<text>` and a results page at
`/bus_search/{From}/{fromId}/{To}/{toId}/{DD-MM-YYYY}/O`. We use only those two documented pieces to build a link that
opens the AbhiBus results for the traveller's route and date. The site shows the live fares and seats; booking happens
there. If the city search fails or finds nothing, no link is invented: the caller falls back to the AbhiBus home page.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any
from urllib.parse import quote

from app.core.exceptions import ProviderError
from app.core.logging import get_logger
from app.services.cache import JsonCache
from app.services.external import ExternalApiClient

log = get_logger(__name__)

AUTOCOMPLETE_URL = "https://www.abhibus.com/abus-autocompleter/api/v1/results"
SEARCH_URL = "https://www.abhibus.com/bus_search/{origin}/{origin_id}/{destination}/{destination_id}/{day}/O"
CITY_TTL_SECONDS = 24 * 3600
MISS_TTL_SECONDS = 600


@dataclass(frozen=True)
class CityRef:
    id: str
    name: str
    state: str = ""


def pick_city(payload: Any, wanted: str) -> CityRef | None:
    """Choose a city from the autocomplete answer. Only `id` and `display_text` are required (see agents.md)."""
    if not isinstance(payload, list):
        return None
    cities: list[CityRef] = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        city_id, name = row.get("id"), row.get("display_text")
        if isinstance(city_id, bool) or not isinstance(city_id, (int, str)) or not str(city_id).isdigit():
            continue
        if not isinstance(name, str) or not name.strip() or "/" in name:
            continue
        state = row.get("state_name")
        cities.append(CityRef(id=str(city_id), name=name.strip(),
                              state=state.strip() if isinstance(state, str) else ""))
    if not cities:
        return None
    key = wanted.strip().lower()
    for city in cities:
        if city.name.lower() == key:
            return city
    return cities[0]


def search_url(origin: CityRef, destination: CityRef, day: date) -> str:
    return SEARCH_URL.format(origin=quote(origin.name, safe=""), origin_id=origin.id,
                             destination=quote(destination.name, safe=""), destination_id=destination.id,
                             day=day.strftime("%d-%m-%Y"))


class BusLinkFinder:
    def __init__(self, client: ExternalApiClient, cache: JsonCache) -> None:
        self._client, self._cache = client, cache

    async def city(self, text: str) -> CityRef | None:
        query = " ".join(text.split())[:80]
        if len(query) < 2:
            return None
        key = f"bus:city:{query.lower()}"
        hit = await self._cache.get(key)
        if hit is not None:
            v = hit.value
            return CityRef(**v) if isinstance(v, dict) else None
        try:
            payload = await self._client.get_json(AUTOCOMPLETE_URL, params={"s": query})
        except ProviderError as exc:
            log.warning("bus_city_lookup_failed", error_code=getattr(exc, "error_code", "provider_error"))
            return None   # not cached, so the next try asks again
        city = pick_city(payload, query)
        await self._cache.set(key, city.__dict__ if city else None, CITY_TTL_SECONDS if city else MISS_TTL_SECONDS)
        return city

    async def link(self, origin: str, destination: str, day: date) -> tuple[str | None, CityRef | None, CityRef | None]:
        start, end = await self.city(origin), await self.city(destination)
        if start is None or end is None or start.id == end.id:
            return None, start, end
        return search_url(start, end, day), start, end
