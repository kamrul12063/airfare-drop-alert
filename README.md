# Airfare Drop Alert ✈️

[![tests](https://github.com/kamrul12063/airfare-drop-alert/actions/workflows/tests.yml/badge.svg)](https://github.com/kamrul12063/airfare-drop-alert/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white) ![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

You bought **Dhaka → Toronto for 1,200 USD**. Two weeks later the same flight
costs 1,020 USD. Most people never find out.

This tool keeps checking the **exact same itinerary** (same flights, same
cabin) after you buy. It sends you a message when the price drops enough that
rebooking really saves money.

![Demo run](docs/demo.png)

## What makes it useful

- **Net saving, not just the drop:** `saving = paid − today's price − change fee`.
  A 50 USD drop with a 100 USD change fee does **not** trigger an alert.
- **Exact itinerary match:** a cheaper *different* flight is ignored, so you
  get no false alarms.
- **Nearby dates (±3 days)**, e.g. "Tip: 14 Jan is 940 USD"
- **No spam:** after one alert, it only alerts again if the price drops further
- **Price history** stored in SQLite (useful later for "buy now or wait?" prediction)
- **Telegram alerts** (optional), console output always

## Run the demo (no API key needed)

```bash
pip install -r requirements.txt
cd src
python -m airfare demo
cd .. && python -m pytest
```

## Real use

```bash
cd src
python -m airfare add --owner <telegram-chat-id> --from DAC --to YYZ --date 2027-01-20 \
    --carrier EK --flights EK585,EK241 --paid 1200 --change-fee 100
python -m airfare check --provider amadeus    # run every 6–12 h (cron / Task Scheduler)
```

Set `AMADEUS_CLIENT_ID`, `AMADEUS_CLIENT_SECRET` and optionally
`TELEGRAM_BOT_TOKEN` (see `.env.example`). Prices come from an **official
flight-search API**. Airline websites are never scraped.

## Structure

```
src/airfare/
  models.py     Ticket, Offer, CheckResult (+ alert message)
  providers.py  DemoProvider, AmadeusProvider
  checker.py    exact-itinerary match, net-saving rule, ±3-day scan
  store.py      SQLite tickets + price history, no-repeat alerts
  notify.py     console + Telegram
  cli.py        add / check / demo
tests/          pytest
```

## Ideas for next steps

- B2B mode for travel agencies: one dashboard for all customer tickets
- "Buy now or wait?" model trained on the stored price history
- WhatsApp alerts

## WordPress backend

Agencies can manage tickets in WordPress with the
[airfare-drop-alert-wp](https://github.com/kamrul12063/airfare-drop-alert-wp) plugin and run
`python -m airfare check-wp --wp https://your-site.com --key <API key>`.
