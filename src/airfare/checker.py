"""Compare today's price with the price paid and decide whether to alert."""
from __future__ import annotations

from datetime import timedelta

from .models import CheckResult, Offer, Ticket
from .providers import PriceProvider


def same_itinerary(ticket: Ticket, offer: Offer) -> bool:
    """Only the exact same flights and cabin count. Any other flight is a different product."""
    return offer.flight_numbers == ticket.flight_numbers and offer.cabin == ticket.cabin


def evaluate(ticket: Ticket, current: float | None, min_pct: float = 5.0, min_net: float = 30.0) -> CheckResult:
    if current is None:
        return CheckResult(ticket, None)
    drop = round(ticket.paid_price - current, 2)
    pct = round(drop / ticket.paid_price * 100, 1) if ticket.paid_price else 0.0
    net = round(drop - ticket.change_fee, 2)
    alert = drop > 0 and pct >= min_pct and net >= min_net
    return CheckResult(ticket, current, drop, pct, net, alert)


def check(ticket: Ticket, provider: PriceProvider, flex_days: int = 3, **thresholds) -> CheckResult:
    offers = [o for o in provider.search(ticket, ticket.departure) if same_itinerary(ticket, o)]
    current = min((o.price for o in offers), default=None)
    result = evaluate(ticket, current, **thresholds)
    for delta in range(-flex_days, flex_days + 1):
        if delta == 0:
            continue
        day = ticket.departure + timedelta(days=delta)
        prices = [o.price for o in provider.search(ticket, day) if o.cabin == ticket.cabin]
        if prices:
            result.nearby.append((day, min(prices)))
    return result
