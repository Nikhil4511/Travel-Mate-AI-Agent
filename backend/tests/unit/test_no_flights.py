"""A traveller can choose "No flight": nothing is searched, no flight cost is invented, the rest of the plan runs."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest

from app.agents.coordinator import trip_type_from_text
from app.agents.langgraph.nodes import Nodes
from app.schemas.agents import TravelRequest
from app.services.planning import request_text


@pytest.mark.parametrize(("text", "expected"), [
    ("Plan a trip to Goa. Flights: not needed.", "no_flights"),
    ("plan manali trip, no flights please", "no_flights"),
    ("trip without a flight", "no_flights"),
    ("Flight type: one way.", "one_way"),
    ("Plan a trip to Goa", "round_trip"),
    ("I like flight-free days and nightlife", "round_trip"),
])
def test_trip_type_from_text(text: str, expected: str) -> None:
    assert trip_type_from_text(text) == expected


def _trip(prefs: dict[str, Any]) -> Any:
    return SimpleNamespace(destination_name="Manali", origin="Noida", start_date=date(2027, 3, 1),
                           end_date=date(2027, 3, 5), adults=2, children=0, budget_total=None, currency="INR",
                           preferences=prefs)


def test_no_flights_choice_reaches_the_planner_text() -> None:
    assert "Flights: not needed." in request_text(_trip({"trip_type": "no_flights"}))
    assert "Flights: not needed." not in request_text(_trip({"trip_type": "one_way"}))


async def test_flight_node_skips_the_search_when_no_flights_are_wanted() -> None:
    class Boom:
        async def search(self, query: object) -> object:
            raise AssertionError("no flight search may happen")

    nodes = Nodes(SimpleNamespace(flights=Boom()))  # type: ignore[arg-type]
    request = TravelRequest(destination="Manali", origin="Noida", start_date=date(2027, 3, 1),
                            end_date=date(2027, 3, 5), travelers=2, trip_type="no_flights")
    update = await nodes.flights({"request": request.model_dump(mode="json")})  # type: ignore[arg-type]
    assert update == {"flights": None, "stages": {"flights": "done"}}


def test_the_request_accepts_only_known_trip_types() -> None:
    with pytest.raises(ValueError):
        TravelRequest(destination="a", origin="b", start_date=None, end_date=None, trip_type="teleport")
