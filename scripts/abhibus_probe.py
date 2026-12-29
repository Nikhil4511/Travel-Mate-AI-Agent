"""Run on YOUR computer (the build sandbox cannot reach abhibus.com): shows what AbhiBus's public agent interface
returns, so live fares and seats can be added to TravelMate with the real response format, not a guess.

    python scripts/abhibus_probe.py Kanpur Lucknow          # route; date defaults to 7 days from today
    python scripts/abhibus_probe.py Delhi Manali 2027-01-20

It needs no key (see https://www.abhibus.com/agents.md), makes about five requests, and only prints what comes back.
Send the output (it holds no secrets) so the parser can be written against it.
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta

import httpx

BASE = "https://www.abhibus.com"
HEADERS = {"User-Agent": "TravelMateAI-probe/0.1", "Accept": "application/json, text/event-stream",
           "Content-Type": "application/json", "MCP-Protocol-Version": "2025-06-18"}


def decode(response: httpx.Response) -> object:
    text = response.text
    if "text/event-stream" in response.headers.get("content-type", ""):
        data = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")]
        text = data[-1] if data else ""
    try:
        return json.loads(text)
    except ValueError:
        return text[:2000]


def show(title: str, payload: object) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(payload, indent=2, ensure_ascii=False)[:6000] if not isinstance(payload, str) else payload)


def main() -> None:
    origin, destination = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("Kanpur", "Lucknow")
    day = sys.argv[3] if len(sys.argv) > 3 else (date.today() + timedelta(days=7)).isoformat()
    with httpx.Client(timeout=30, headers=HEADERS) as client:
        for city in (origin, destination):
            r = client.get(f"{BASE}/abus-autocompleter/api/v1/results", params={"s": city})
            show(f"autocompleter {city} (HTTP {r.status_code})", decode(r)[:3] if isinstance(decode(r), list) else decode(r))
        rpc = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                          "clientInfo": {"name": "travelmate-probe", "version": "0.1"}}}
        r = client.post(f"{BASE}/mcp", json=rpc)
        show(f"mcp initialize (HTTP {r.status_code})", decode(r))
        session = r.headers.get("mcp-session-id")
        if session:
            client.headers["Mcp-Session-Id"] = session
        client.post(f"{BASE}/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
        r = client.post(f"{BASE}/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = decode(r)
        show(f"mcp tools/list (HTTP {r.status_code})", tools)
        call = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                "params": {"name": "search_buses",
                           "arguments": {"from": origin, "to": destination, "date": day}}}
        r = client.post(f"{BASE}/mcp", json=call)
        show(f"mcp search_buses {origin}->{destination} {day} (HTTP {r.status_code}; argument names are a guess, "
             "fix them from tools/list above if this errors)", decode(r))


if __name__ == "__main__":
    main()
