"""Data models for tracked tickets and price checks."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Ticket:
    """A ticket the user already bought and wants to watch."""

    owner: str                      # name or chat id to notify
    origin: str                     # IATA code, e.g. DAC
    destination: str                # IATA code, e.g. YYZ
    departure: date
    carrier: str                    # airline IATA code, e.g. EK
    flight_numbers: tuple[str, ...] # e.g. ("EK585", "EK241") — the exact itinerary
    cabin: str = "ECONOMY"
    paid_price: float = 0.0
    currency: str = "USD"
    change_fee: float = 0.0         # fee the fare rules charge to rebook / refund difference
    id: int | None = None


@dataclass
class Offer:
    """One price quote returned by a provider."""

    carrier: str
    flight_numbers: tuple[str, ...]
    cabin: str
    departure: date
    price: float
    currency: str


@dataclass
class CheckResult:
    ticket: Ticket
    current_price: float | None
    drop: float = 0.0               # paid - current
    drop_pct: float = 0.0
    net_saving: float = 0.0         # drop - change fee
    alert: bool = False
    nearby: list[tuple[date, float]] = field(default_factory=list)

    def message(self) -> str:
        t = self.ticket
        route = f"{t.origin}→{t.destination} {t.departure:%d %b %Y} ({'/'.join(t.flight_numbers)})"
        if self.current_price is None:
            return f"{route}: same itinerary not found today."
        lines = [
            f"✈️ {route}",
            f"Paid {t.paid_price:,.0f} {t.currency} → now {self.current_price:,.0f} {t.currency}"
            f" ({self.drop_pct:.1f}% cheaper)" if self.drop > 0 else
            f"Paid {t.paid_price:,.0f} {t.currency} → now {self.current_price:,.0f} {t.currency} (no drop)",
        ]
        if self.drop > 0:
            lines.append(f"Change fee {t.change_fee:,.0f} → net saving {self.net_saving:,.0f} {t.currency}")
        cheaper = [(d, p) for d, p in self.nearby if p < (self.current_price or t.paid_price)]
        if cheaper:
            d, p = min(cheaper, key=lambda x: x[1])
            lines.append(f"Tip: {d:%d %b} is {p:,.0f} {t.currency}")
        return "\n".join(lines)
