"""Price providers.

Only official flight-search APIs are used. Airline websites are never
scraped (it breaks their terms and gets blocked).

* DemoProvider    - deterministic fake prices, no network (default)
* AmadeusProvider - Amadeus Flight Offers Search API (needs your own key)
"""
from __future__ import annotations

import hashlib
import math
import os
from datetime import date, datetime
from typing import Protocol

import requests

from .models import Offer, Ticket


class PriceProvider(Protocol):
    def search(self, ticket: Ticket, on: date) -> list[Offer]: ...


class DemoProvider:
    """Price moves like a real fare: noise + a slow trend, stable per day."""

    def __init__(self, today: date | None = None):
        self.today = today or date.today()

    def _price(self, ticket: Ticket, on: date) -> float:
        seed = f"{ticket.origin}{ticket.destination}{ticket.carrier}{on}{self.today}"
        noise = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF  # 0..1
        days_out = max((on - self.today).days, 1)
        base = ticket.paid_price or 1000
        trend = 0.85 + 0.25 * math.exp(-days_out / 30)        # cheaper far out, pricier near date
        return round(base * trend * (0.9 + 0.2 * noise), 0)

    def search(self, ticket: Ticket, on: date) -> list[Offer]:
        return [Offer(ticket.carrier, ticket.flight_numbers, ticket.cabin, on,
                      self._price(ticket, on), ticket.currency)]


class AmadeusProvider:
    """Amadeus Self-Service Flight Offers Search (v2).

    Set AMADEUS_CLIENT_ID / AMADEUS_CLIENT_SECRET (and AMADEUS_HOST, default
    test.api.amadeus.com). Check Amadeus' current program terms before use.
    """

    def __init__(self, timeout: int = 30):
        self.host = os.environ.get("AMADEUS_HOST", "test.api.amadeus.com")
        self.client_id = os.environ["AMADEUS_CLIENT_ID"]
        self.secret = os.environ["AMADEUS_CLIENT_SECRET"]
        self.timeout = timeout
        self._token: tuple[str, float] | None = None

    def _auth(self) -> str:
        if self._token and self._token[1] > datetime.now().timestamp() + 60:
            return self._token[0]
        r = requests.post(
            f"https://{self.host}/v1/security/oauth2/token",
            data={"grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.secret},
            timeout=self.timeout,
        )
        r.raise_for_status()
        js = r.json()
        self._token = (js["access_token"], datetime.now().timestamp() + js.get("expires_in", 1700))
        return self._token[0]

    def search(self, ticket: Ticket, on: date) -> list[Offer]:
        r = requests.get(
            f"https://{self.host}/v2/shopping/flight-offers",
            headers={"Authorization": f"Bearer {self._auth()}"},
            params={
                "originLocationCode": ticket.origin,
                "destinationLocationCode": ticket.destination,
                "departureDate": on.isoformat(),
                "adults": 1,
                "travelClass": ticket.cabin,
                "includedAirlineCodes": ticket.carrier,
                "currencyCode": ticket.currency,
                "max": 50,
            },
            timeout=self.timeout,
        )
        r.raise_for_status()
        offers = []
        for o in r.json().get("data", []):
            segs = o["itineraries"][0]["segments"]
            numbers = tuple(f'{s["carrierCode"]}{s["number"]}' for s in segs)
            offers.append(Offer(ticket.carrier, numbers, ticket.cabin, on,
                                float(o["price"]["grandTotal"]), o["price"]["currency"]))
        return offers


def get_provider(name: str) -> PriceProvider:
    return AmadeusProvider() if name == "amadeus" else DemoProvider()
