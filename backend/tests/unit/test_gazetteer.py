from app.services.flights.airports import nearest_airports
from app.services.flights.gazetteer import GAZETTEER, lookup


def test_every_listed_place_is_in_india_and_has_an_airport_within_400_km() -> None:
    for name, (lat, lon, state) in GAZETTEER.items():
        assert 6.0 <= lat <= 37.5 and 68.0 <= lon <= 98.0, name
        assert state
        assert nearest_airports(lat, lon, limit=1, max_km=400), f"no airport within 400 km of {name}"


def test_lookup_uses_the_first_part_of_the_name() -> None:
    assert lookup("Rishikesh, Uttarakhand") == lookup("rishikesh")
    assert lookup("Atlantis") is None


def test_regions_are_covered() -> None:
    for name in ("leh", "jaipur", "goa", "munnar", "kolkata", "kaziranga", "mumbai", "puri"):
        assert name in GAZETTEER


def test_a_few_known_nearest_airports() -> None:
    expected = {"rishikesh": "DED", "munnar": "COK", "puri": "BBI", "pachmarhi": "BHO"}
    for place, code in expected.items():
        lat, lon, _ = GAZETTEER[place]
        assert nearest_airports(lat, lon)[0][0] == code, place
