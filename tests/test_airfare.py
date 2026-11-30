from datetime import date, timedelta

from airfare.checker import check, evaluate, same_itinerary
from airfare.models import Offer, Ticket
from airfare.providers import DemoProvider
from airfare.store import Store

T = Ticket("u1", "DAC", "YYZ", date.today() + timedelta(days=40), "EK", ("EK585", "EK241"),
           paid_price=1200, change_fee=100)


def test_net_saving_includes_change_fee():
    r = evaluate(T, 1020)
    assert r.drop == 180 and r.net_saving == 80 and r.drop_pct == 15.0 and r.alert


def test_no_alert_when_fee_eats_the_saving():
    r = evaluate(T, 1150)            # 50 cheaper but fee is 100
    assert r.net_saving == -50 and not r.alert


def test_no_alert_when_price_went_up():
    assert not evaluate(T, 1300).alert


def test_only_exact_itinerary_counts():
    assert same_itinerary(T, Offer("EK", ("EK585", "EK241"), "ECONOMY", T.departure, 900, "USD"))
    assert not same_itinerary(T, Offer("EK", ("EK583", "EK241"), "ECONOMY", T.departure, 900, "USD"))
    assert not same_itinerary(T, Offer("EK", ("EK585", "EK241"), "BUSINESS", T.departure, 900, "USD"))


def test_check_with_demo_provider_returns_nearby_dates():
    r = check(T, DemoProvider(), flex_days=3)
    assert r.current_price is not None
    assert len(r.nearby) == 6


def test_store_does_not_repeat_same_alert():
    s = Store(":memory:")
    tid = s.add(T)
    s.log(tid, 1000, True)
    assert s.already_alerted_at(tid, 1000)
    assert s.already_alerted_at(tid, 1050)
    assert not s.already_alerted_at(tid, 950)   # dropped further -> alert again
