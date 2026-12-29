from datetime import date

from app.core.exceptions import ProviderError
from app.services.buses import BusLinkFinder, CityRef, pick_city, search_url
from app.services.cache import MemoryCache


class _Client:
    def __init__(self, answers: dict[str, object]) -> None:
        self.answers, self.calls, self.fail = answers, [], False

    async def get_json(self, url: str, *, params: dict | None = None) -> object:
        self.calls.append(params["s"])
        if self.fail:
            raise ProviderError("down")
        return self.answers.get(params["s"].lower(), [])


GOA = [{"id": 11, "display_text": "Goa", "state_name": "Goa"}, {"id": 12, "display_text": "Goa Velha"}]
KANPUR = [{"id": "7", "display_text": "Kanpur", "state_name": "Uttar Pradesh"}]


def test_pick_city_prefers_exact_name_and_ignores_bad_rows() -> None:
    rows = ["x", {"id": "abc", "display_text": "Bad"}, {"id": 1, "display_text": "a/b"}, *GOA]
    assert pick_city(rows, "goa") == CityRef("11", "Goa", "Goa")
    assert pick_city(rows, "velha") == CityRef("11", "Goa", "Goa")   # no exact match: first valid row
    assert pick_city("nope", "x") is None and pick_city([], "x") is None
    assert pick_city([{"id": True, "display_text": "T"}], "t") is None


def test_search_url_follows_the_documented_grammar() -> None:
    url = search_url(CityRef("7", "Kanpur"), CityRef("11", "Goa Velha"), date(2026, 12, 9))
    assert url == "https://www.abhibus.com/bus_search/Kanpur/7/Goa%20Velha/11/09-12-2026/O"


async def test_link_is_built_from_resolved_ids_and_cities_are_cached() -> None:
    client = _Client({"kanpur": KANPUR, "goa": GOA})
    finder = BusLinkFinder(client, MemoryCache())  # type: ignore[arg-type]
    url, start, end = await finder.link("Kanpur", "Goa", date(2026, 12, 9))
    assert url == "https://www.abhibus.com/bus_search/Kanpur/7/Goa/11/09-12-2026/O"
    assert (start.id, end.id) == ("7", "11")
    await finder.link("kanpur", "goa", date(2026, 12, 10))
    assert client.calls == ["Kanpur", "Goa"]


async def test_no_link_is_invented_when_a_place_is_unknown_or_the_lookup_fails() -> None:
    client = _Client({"kanpur": KANPUR})
    finder = BusLinkFinder(client, MemoryCache())  # type: ignore[arg-type]
    assert (await finder.link("Kanpur", "Nowhere", date(2026, 12, 9)))[0] is None
    client.fail = True
    assert (await finder.link("Delhi", "Pune", date(2026, 12, 9)))[0] is None
    assert await finder.city("a") is None


async def test_same_city_gives_no_link() -> None:
    finder = BusLinkFinder(_Client({"kanpur": KANPUR}), MemoryCache())  # type: ignore[arg-type]
    assert (await finder.link("Kanpur", "kanpur", date(2026, 12, 9)))[0] is None


def _app(finder: object | None):  # type: ignore[no-untyped-def]
    from fastapi import FastAPI

    from app.api.dependencies.auth import ip_rate_limit
    from app.api.routes import buses

    app = FastAPI()
    app.include_router(buses.router)
    app.dependency_overrides[ip_rate_limit] = lambda: None
    app.state.bus_links = finder
    return app


def test_route_returns_the_link_and_validates_input() -> None:
    from fastapi.testclient import TestClient

    finder = BusLinkFinder(_Client({"kanpur": KANPUR, "goa": GOA}), MemoryCache())  # type: ignore[arg-type]
    client = TestClient(_app(finder))
    body = client.get("/buses/links", params={"origin": "Kanpur", "destination": "Goa", "day": "2099-01-05"}).json()
    assert body["abhibus_url"] == "https://www.abhibus.com/bus_search/Kanpur/7/Goa/11/05-01-2099/O"
    assert client.get("/buses/links", params={"origin": "K", "destination": "Goa"}).status_code == 422
    missing = client.get("/buses/links", params={"origin": "Kanpur", "destination": "Zzz"}).json()
    assert missing["abhibus_url"] is None and "could not match" in missing["message"]


def test_route_without_a_finder_says_so() -> None:
    from fastapi.testclient import TestClient

    body = TestClient(_app(None)).get("/buses/links", params={"origin": "Kanpur", "destination": "Goa"}).json()
    assert body["abhibus_url"] is None and body["message"]
