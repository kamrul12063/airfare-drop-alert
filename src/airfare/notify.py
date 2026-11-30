"""Send alerts. Console always; Telegram when TELEGRAM_BOT_TOKEN is set."""
from __future__ import annotations

import os

import requests


def send(chat_id: str, text: str) -> None:
    print(f"\n--- alert for {chat_id} ---\n{text}\n")
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if token and chat_id.lstrip("-").isdigit():
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      json={"chat_id": chat_id, "text": text}, timeout=20)
