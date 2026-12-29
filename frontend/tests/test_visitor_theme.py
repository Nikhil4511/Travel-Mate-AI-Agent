"""Themes: Indian (default) and Sky blue change only colours and fonts. Layout and features are identical."""
from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from services.config import FrontendSettings, get_frontend_settings
from utils import theme
from utils.assets import load_css, load_india_css

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = FrontendSettings.__dataclass_fields__["ui_theme"].default   # whichever theme the project starts in


def _landing(monkeypatch: pytest.MonkeyPatch, value: str | None) -> AppTest:
    if value is None:
        monkeypatch.delenv("UI_THEME", raising=False)
    else:
        monkeypatch.setenv("UI_THEME", value)
    at = AppTest.from_file(str(ROOT / "pages/landing.py"), default_timeout=30)
    at.run()
    return at


def _keys(at: AppTest) -> set[str]:
    return {str(b.key) for b in at.button}


def test_default_theme_is_one_of_the_two(monkeypatch: pytest.MonkeyPatch) -> None:
    _landing(monkeypatch, None)
    assert DEFAULT in {"india", "sky"}
    assert get_frontend_settings().ui_theme == DEFAULT


@pytest.mark.parametrize(("value", "expected"), [("india", "india"), ("sky", "sky"), ("classic", "sky"),
                                                 ("pastel", DEFAULT), ("neon", DEFAULT), ("", DEFAULT)])
def test_env_value_maps_to_a_theme(monkeypatch: pytest.MonkeyPatch, value: str, expected: str) -> None:
    _landing(monkeypatch, value)
    assert get_frontend_settings().ui_theme == expected


def test_both_themes_have_the_same_features(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []
    for value in ("india", "sky"):
        at = _landing(monkeypatch, value)
        assert not at.exception
        seen.append(_keys(at))
    assert seen[0] == seen[1]
    assert "land_guide" in seen[0]


def test_set_theme_ignores_unknown_codes() -> None:
    state: dict[str, str] = {}
    theme.set_theme("sky", state)
    assert theme.current(state) == "sky"
    theme.set_theme("bogus", state)
    assert theme.current(state) in theme.THEMES


def test_css_for_each_theme() -> None:
    india = load_india_css("india")
    assert "prefers-color-scheme: dark" in india and '[data-theme="dark"]' in india
    assert sorted(theme.THEMES) == ["india", "sky"]
    assert "fonts.googleapis" not in india
    assert ".stApp .stButton > button" in load_css()   # the calmer buttons apply to every theme


def test_no_language_switch_and_no_separate_trains_page() -> None:
    assert not (ROOT / "pages" / "trains.py").exists()
    source = (ROOT / "components" / "shell.py").read_text(encoding="utf-8")
    assert "language_button" not in source and "pages/trains.py" not in source


def test_clock_shows_no_seconds() -> None:
    source = (ROOT / "components" / "shell.py").read_text(encoding="utf-8")
    assert "second:" not in source and "hour:" in source


def test_how_to_plan_video_autoplays() -> None:
    at = AppTest.from_file(str(ROOT / "pages/guide.py"), default_timeout=30)
    at.run()
    assert not at.exception
    videos = at.get("video")
    assert videos and videos[0].proto.autoplay is True


def test_trains_is_an_option_on_flights_and_hotels() -> None:
    at = AppTest.from_file(str(ROOT / "pages/flights_hotels.py"), default_timeout=30)
    at.session_state["tm_preview"] = True
    at.run()
    assert not at.exception
    assert [tab.label for tab in at.tabs] == ["Flights", "Hotels", "Trains", "Buses"]
    links = [b.proto.url for b in at.get("link_button")]
    assert any(u.startswith("https://www.irctc.co.in/") for u in links)


def test_trains_pill_on_home_page_links_to_irctc(monkeypatch: pytest.MonkeyPatch) -> None:
    for value in ("india", "sky"):
        monkeypatch.setenv("UI_THEME", value)
        at = AppTest.from_file(str(ROOT / "pages/landing.py"), default_timeout=30)
        at.session_state["land_mode"] = "Trains"
        at.run()
        assert not at.exception
        links = [b.proto.url for b in at.get("link_button")]
        assert links == ["https://www.irctc.co.in/nget/train-search"]


def test_header_has_no_visitor_tagline() -> None:
    source = (ROOT / "components" / "shell.py").read_text(encoding="utf-8")
    assert "Plan trips across India" not in source


def test_destination_page_with_highlight_pictures_does_not_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression: a local variable named `pictures` hid the pictures module and crashed the Highlights section."""
    from components import shell
    from services.api_client import Destination, PlaceImage

    dest = Destination(slug="goa", name="Goa", state="Goa", categories=["Beaches"], tagline="Sun and sea",
                       blurb="Beaches.", best_time="Nov-Feb", highlights=["Baga Beach", "Fort Aguada"],
                       start_from="Goa")
    shots = [PlaceImage(name="Baga Beach", image_url="https://example.invalid/a.jpg",
                        page_url="https://example.invalid/a", credit="Someone")]

    class FakeClient:
        def destinations(self) -> list[Destination]:
            return [dest]

        def destination_pictures(self, slug: str) -> list[PlaceImage]:
            return shots

    monkeypatch.setattr(shell, "call", lambda action, *, quiet=False: action(FakeClient()))
    at = AppTest.from_file(str(ROOT / "pages/destination.py"), default_timeout=30)
    at.session_state["tm_destination"] = "goa"
    at.run()
    assert not at.exception
    assert any("Fort Aguada" in m.value for m in at.markdown)
    assert [b.key for b in at.button if b.key == "dest_back"] == ["dest_back"]


def test_buses_tab_on_flights_and_hotels_links_to_booking_sites(monkeypatch: pytest.MonkeyPatch) -> None:
    from components import buses

    url = "https://www.abhibus.com/bus_search/A/1/B/2/01-01-2099/O"
    monkeypatch.setattr(buses, "lookup", lambda o, d, day: (url, ""))
    at = AppTest.from_file(str(ROOT / "pages/flights_hotels.py"), default_timeout=30)
    at.session_state["tm_preview"] = True
    at.run()
    assert not at.exception
    links = [b.proto.url for b in at.get("link_button")]
    assert url in links
    assert "https://www.redbus.in/" in links
    assert any(u.startswith("https://www.google.com/search?q=bus+from+") for u in links)


def test_buses_pill_on_home_page_asks_for_the_route_then_links(monkeypatch: pytest.MonkeyPatch) -> None:
    from components import buses

    monkeypatch.setattr(buses, "lookup", lambda o, d, day: (None, "We could not match both places on AbhiBus."))
    at = AppTest.from_file(str(ROOT / "pages/landing.py"), default_timeout=30)
    at.session_state["land_mode"] = "Buses"
    at.run()
    assert not at.exception
    assert not at.get("link_button")          # nothing to link until a route is entered
    at.text_input(key="land_bus_from").set_value("Kanpur")
    at.text_input(key="land_bus_to").set_value("Goa")
    next(b for b in at.button if b.label == "Find buses").click().run()
    assert not at.exception
    links = [b.proto.url for b in at.get("link_button")]
    assert links[0] == "https://www.abhibus.com/"          # lookup failed: the AbhiBus home page, not a made-up link
    assert links[1] == "https://www.redbus.in/"
    assert "We could not match both places on AbhiBus." in " ".join(str(c.value) for c in at.caption)


def test_bus_fares_are_never_invented() -> None:
    source = (ROOT / "components" / "buses.py").read_text(encoding="utf-8")
    assert "₹" not in source and "price" not in source.lower().replace("prices", "")


def test_flight_summary_tells_why_these_airports_were_searched() -> None:
    import json

    from services import plan as P

    plan = json.loads((ROOT / "sample_data" / "sample_plan.json").read_text(encoding="utf-8"))
    plan["flights"]["airport_notes"] = ["Manali has no big airport. Nearest: Kullu Manali Airport (Bhuntar) (KUU)."]
    summary = P.flight_summary(plan)
    assert summary and "Bhuntar" in summary["airport_note"]
    plan["flights"].pop("airport_notes")
    assert P.flight_summary(plan)["airport_note"] == ""   # plans saved before this existed still open


def test_no_flights_trip_points_to_trains_and_buses(monkeypatch: pytest.MonkeyPatch) -> None:
    import json

    from components import plan_page

    plan = json.loads((ROOT / "sample_data" / "sample_plan.json").read_text(encoding="utf-8"))
    plan["flights"] = None
    plan["request"]["trip_type"] = "no_flights"
    monkeypatch.setattr(plan_page, "load_plan", lambda: plan)
    at = AppTest.from_file(str(ROOT / "pages/flights_hotels.py"), default_timeout=30)
    at.run()
    assert not at.exception
    assert any("You chose no flights" in str(i.value) for i in at.info)


def test_itinerary_page_shows_a_destination_photo_banner(monkeypatch: pytest.MonkeyPatch) -> None:
    from components import pictures

    seen: list[tuple[str, str]] = []
    monkeypatch.setattr(pictures, "hero", lambda name, kicker: seen.append((name, kicker)))
    at = AppTest.from_file(str(ROOT / "pages/itinerary.py"), default_timeout=30)
    at.session_state["tm_preview"] = True
    at.run()
    assert not at.exception
    assert seen and seen[0][1] == "Your plan" and seen[0][0]
