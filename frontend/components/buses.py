"""Buses: we do not show bus fares or seats. We open the AbhiBus results for the route (a link built from AbhiBus's
published search format) and point to redBus and a web search. Prices and seats are live on those sites."""

from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import quote_plus

import streamlit as st

from components import shell
from utils.i18n import t

ABHIBUS_URL = "https://www.abhibus.com/"
REDBUS_URL = "https://www.redbus.in/"
BUS_NOTE = ("Bus fares, timings and seats change all day, and there is no free official live feed for them. "
            "So we do not guess them here. We open the booking sites for your route, where they are live.")


def google_url(origin: str, destination: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(f"bus from {origin} to {destination}")


def lookup(origin: str, destination: str, day: date) -> tuple[str | None, str]:
    """(AbhiBus results link or None, message). A failed lookup never blocks the page."""
    try:
        with shell.api() as client:
            found = client.bus_links(origin, destination, day.isoformat())
    except Exception:  # noqa: BLE001 - the fallback links below still work
        return None, ""
    return found.abhibus_url, found.message


def links(origin: str, destination: str, day: date, *, key: str) -> None:
    cache = f"{key}_link"
    wanted = (origin, destination, day.isoformat())
    if st.session_state.get(f"{cache}_for") != wanted:
        st.session_state[cache] = lookup(origin, destination, day)
        st.session_state[f"{cache}_for"] = wanted
    url, message = st.session_state[cache]
    a, b, c = st.columns(3)
    a.link_button(t("Buses on AbhiBus"), url or ABHIBUS_URL, type="primary", icon=":material/directions_bus:",
                  width="stretch")
    b.link_button(t("Buses on redBus"), REDBUS_URL, width="stretch")
    c.link_button(t("Search the web"), google_url(origin, destination), width="stretch")
    if url:
        st.caption(t("The AbhiBus link opens {origin} to {destination} on {day}. Fares and seats are live there.",
                     origin=origin, destination=destination, day=f"{day:%d %b %Y}"))
    elif message:
        st.caption(t(message))
    st.caption(t(BUS_NOTE))


def panel(*, key: str = "bus") -> None:
    """The Buses option on the home page: a small form, then links for that route."""
    with st.form(f"{key}_form", border=False):
        c1, c2, c3, c4 = st.columns([1.6, 1.6, 1.2, 0.9], vertical_alignment="bottom")
        origin = c1.text_input(t("Travelling from"), placeholder="Delhi, Etawah, Pune...", max_chars=120,
                               key=f"{key}_from")
        destination = c2.text_input(t("Where to?"), placeholder="Goa, Jaipur, Manali...", max_chars=120,
                                    key=f"{key}_to")
        day = c3.date_input(t("Travel date"), value=date.today() + timedelta(days=7), min_value=date.today(),
                            key=f"{key}_day")
        go = c4.form_submit_button(t("Find buses"), type="primary", width="stretch")
    if go:
        st.session_state[f"{key}_ask"] = (origin.strip(), destination.strip(), day)
    ask = st.session_state.get(f"{key}_ask")
    if ask and len(ask[0]) >= 2 and len(ask[1]) >= 2:
        links(*ask, key=key)
    elif go:
        st.caption(t("Enter both places to see bus links."))
    else:
        st.caption(t(BUS_NOTE))
