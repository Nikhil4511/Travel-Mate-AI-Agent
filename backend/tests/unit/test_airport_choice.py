"""Why a trip to Manali searched flights to Chennai, and the guards that stop it happening again."""

from __future__ import annotations

from datetime import date

from pydantic import SecretStr

from app.schemas.travel import FlightQuery
from app.services.cache import MemoryCache
from app.services.flights.airports import NEARBY, airport_options, nearest_airports
from app.services.flights.serpapi import SerpApiFlightProvider
from app.services.geocoding.base import GeoLocation

KEY = SecretStr("test-key-not-real")
PAYLOAD = {"best_flights": [{"flights": [{"airline": "Alliance Air", "flight_number": "9I 1",
                                         "departure_airport": {"id": "DEL", "name": "Delhi", "time": "2027-03-01 06:30"},
                                         "arrival_airport": {"id": "KUU", "name": "Kullu Manali Airport",
                                                             "time": "2027-03-01 08:00"}, "duration": 90}],
                             "total_duration": 90, "price": 6000}]}


class Client:
    def __init__(self, payload: object) -> None:
        self.payload, self.calls = payload, []

    async def get_json(self, url: str, *, params: dict | None = None) -> object:
        self.calls.append(params)
        return self.payload


class ChennaiManaliGeocoder:
    """What happened: a geocoder returns the famous match, Manali the suburb of Chennai, not Manali in Himachal."""

    async def geocode(self, name: str) -> GeoLocation:
        return GeoLocation(query=name, display_name="Manali, Chennai, Tamil Nadu, India", latitude=13.1667,
                           longitude=80.2667, country_code="IN", provider="fake")


def _query(destination: str) -> FlightQuery:
    return FlightQuery(origin="Noida", destination=destination, depart_date=date(2027, 3, 1), adults=2, currency="INR")


def test_manali_has_a_curated_airport_list_with_bhuntar_first() -> None:
    options = airport_options("Manali, Himachal Pradesh")
    assert options[0][0] == "KUU" and "Bhuntar" in options[0][1]
    assert all(len(code) == 3 and km > 0 for code, _, km in NEARBY["manali"])
    assert airport_options("Atlantis") == []


def test_the_chennai_manali_really_is_next_to_chennai_airport() -> None:
    assert nearest_airports(13.1667, 80.2667)[0][0] == "MAA"      # the wrong match is what made the old search wrong
    assert nearest_airports(32.2396, 77.1887)[0][0] == "KUU"      # Manali in Himachal Pradesh


async def test_manali_search_uses_kullu_manali_even_if_the_geocoder_would_say_chennai() -> None:
    client = Client(PAYLOAD)
    provider = SerpApiFlightProvider(client, MemoryCache(), KEY, geocoder=ChennaiManaliGeocoder())  # type: ignore[arg-type]
    result = await provider.search(_query("Manali"))
    assert client.calls[0]["departure_id"] == "DEL" and client.calls[0]["arrival_id"] == "KUU"
    assert any("Bhuntar" in n and "about 50 km" in n for n in result.notes)


async def test_geocoded_places_show_what_they_were_matched_to() -> None:
    client = Client(PAYLOAD)
    provider = SerpApiFlightProvider(client, MemoryCache(), KEY, geocoder=ChennaiManaliGeocoder())  # type: ignore[arg-type]
    result = await provider.search(_query("Zzyzx Falls"))
    note = " ".join(result.notes)
    assert "Manali, Chennai, Tamil Nadu" in note and "MAA" in note and "enter an airport code" in note


async def test_a_listed_destination_is_never_sent_to_the_geocoder_and_shows_distances() -> None:
    class NoGeocoder:
        async def geocode(self, name: str) -> GeoLocation:
            raise AssertionError("the geocoder must not be asked about a listed destination")

    client = Client(PAYLOAD)
    provider = SerpApiFlightProvider(client, MemoryCache(), KEY, geocoder=NoGeocoder())  # type: ignore[arg-type]
    result = await provider.search(_query("Pachmarhi"))
    assert client.calls[0]["arrival_id"] == "BHO"
    note = " ".join(result.notes)
    assert "Pachmarhi (Madhya Pradesh) has no airport of its own" in note and "(BHO), about" in note and "km" in note
