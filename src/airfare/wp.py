"""Use the "Airfare Drop Alert" WordPress plugin as the backend.

WordPress keeps the tickets and price history; this script only fetches
prices and reports them. WordPress decides whether an alert is worth sending.

    python -m airfare check-wp --wp https://example.com --provider amadeus
    (WP_API_KEY from env or --key)
"""
from __future__ import annotations

from datetime import date

import requests

from . import notify
from .checker import same_itinerary
from .models import Ticket
from .providers import PriceProvider


class WordPressBackend:
    def __init__(self, base_url: str, api_key: str, timeout: int = 30):
        # ?rest_route= works on every WordPress site, with or without pretty permalinks
        self.site = base_url.rstrip("/") + "/"
        self.ns = "/airfare/v1"
        self.session = requests.Session()
        self.session.headers["X-Api-Key"] = api_key
        self.timeout = timeout

    def tickets(self) -> list[Ticket]:
        r = self.session.get(self.site, params={"rest_route": f"{self.ns}/tickets"}, timeout=self.timeout)
        r.raise_for_status()
        return [
            Ticket(t["owner"], t["origin"], t["destination"], date.fromisoformat(t["departure"]), t["carrier"],
                   tuple(t["flight_numbers"]), t["cabin"], t["paid_price"], t["currency"], t["change_fee"], id=t["id"])
            for t in r.json()
        ]

    def report(self, ticket_id: int, price: float | None) -> dict:
        r = self.session.post(self.site, params={"rest_route": f"{self.ns}/checks"},
                              json={"ticket_id": ticket_id, "price": price}, timeout=self.timeout)
        r.raise_for_status()
        return r.json()


def run(backend: WordPressBackend, provider: PriceProvider) -> int:
    alerts = 0
    for t in backend.tickets():
        offers = [o for o in provider.search(t, t.departure) if same_itinerary(t, o)]
        price = min((o.price for o in offers), default=None)
        res = backend.report(t.id, price)
        print(f"#{t.id} {t.origin}-{t.destination}: now {price} -> {'ALERT' if res['send_alert'] else 'no alert'}")
        if res["send_alert"]:
            notify.send(t.owner, res["message"])
            alerts += 1
    return alerts
