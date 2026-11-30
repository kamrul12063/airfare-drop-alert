"""Command line.

    python -m airfare demo
    python -m airfare add --owner 123456789 --from DAC --to YYZ --date 2027-01-20 \
        --carrier EK --flights EK585,EK241 --paid 1200 --change-fee 100
    python -m airfare check [--provider amadeus]
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta

from . import notify
from .checker import check
from .models import Ticket
from .providers import get_provider
from .store import Store


def run_checks(store: Store, provider_name: str) -> int:
    provider = get_provider(provider_name)
    alerts = 0
    for t in store.tickets():
        result = check(t, provider)
        send = result.alert and not store.already_alerted_at(t.id, result.current_price)
        store.log(t.id, result.current_price, send)
        print(f"#{t.id} {t.origin}-{t.destination}: paid {t.paid_price:.0f}, now {result.current_price}, "
              f"net saving {result.net_saving:.0f} -> {'ALERT' if send else 'no alert'}")
        if send:
            notify.send(t.owner, result.message())
            alerts += 1
    return alerts


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Windows consoles default to cp1252
    p = argparse.ArgumentParser(prog="airfare")
    p.add_argument("--db", default="airfare.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--owner", required=True)
    a.add_argument("--from", dest="origin", required=True)
    a.add_argument("--to", dest="destination", required=True)
    a.add_argument("--date", type=date.fromisoformat, required=True)
    a.add_argument("--carrier", required=True)
    a.add_argument("--flights", required=True, help="comma separated, e.g. EK585,EK241")
    a.add_argument("--cabin", default="ECONOMY")
    a.add_argument("--paid", type=float, required=True)
    a.add_argument("--currency", default="USD")
    a.add_argument("--change-fee", type=float, default=0)
    c = sub.add_parser("check")
    c.add_argument("--provider", default="demo", choices=["demo", "amadeus"])
    sub.add_parser("demo")
    w = sub.add_parser("check-wp", help="use the WordPress plugin as backend")
    w.add_argument("--wp", required=True, help="WordPress site URL")
    w.add_argument("--key", default=os.environ.get("WP_API_KEY", ""))
    w.add_argument("--provider", default="demo", choices=["demo", "amadeus"])
    args = p.parse_args(argv)

    if args.cmd == "check-wp":
        from .wp import WordPressBackend, run
        run(WordPressBackend(args.wp, args.key), get_provider(args.provider))
        return

    if args.cmd == "demo":
        store = Store(":memory:")
        store.add(Ticket("demo-user", "DAC", "YYZ", date.today() + timedelta(days=60), "EK",
                         ("EK585", "EK241"), paid_price=1200, change_fee=100))
        store.add(Ticket("demo-user", "DAC", "LHR", date.today() + timedelta(days=20), "BG",
                         ("BG201",), paid_price=650, change_fee=150))
        run_checks(store, "demo")
        return

    store = Store(args.db)
    if args.cmd == "add":
        tid = store.add(Ticket(args.owner, args.origin.upper(), args.destination.upper(), args.date,
                               args.carrier.upper(), tuple(f.strip().upper() for f in args.flights.split(",")),
                               args.cabin.upper(), args.paid, args.currency.upper(), args.change_fee))
        print(f"Tracking ticket #{tid}")
    elif args.cmd == "check":
        run_checks(store, args.provider)


if __name__ == "__main__":
    main()
