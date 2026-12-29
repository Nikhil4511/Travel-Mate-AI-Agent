"""Bus links: a link to the AbhiBus results page for a route and date. No fares or seats are stored or shown here."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from app.api.dependencies.auth import ip_rate_limit

router = APIRouter(prefix="/buses", tags=["buses"])


class BusLinkOut(BaseModel):
    abhibus_url: str | None = None
    origin: str = ""
    destination: str = ""
    message: str = ""


@router.get("/links", response_model=BusLinkOut, dependencies=[Depends(ip_rate_limit)])
async def bus_links(request: Request, origin: Annotated[str, Query(min_length=2, max_length=120)],
                    destination: Annotated[str, Query(min_length=2, max_length=120)],
                    day: date | None = None) -> BusLinkOut:
    finder = getattr(request.app.state, "bus_links", None)
    if finder is None:
        return BusLinkOut(message="Bus links are not available right now.")
    when = max(day or date.today(), date.today())
    url, start, end = await finder.link(origin, destination, when)
    if url is None:
        return BusLinkOut(origin=start.name if start else "", destination=end.name if end else "",
                          message="We could not match both places on AbhiBus. Search them there yourself.")
    return BusLinkOut(abhibus_url=url, origin=start.name if start else "", destination=end.name if end else "")
