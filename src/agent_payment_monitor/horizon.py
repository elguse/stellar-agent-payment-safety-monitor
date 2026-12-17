"""Minimal Horizon (testnet by default) client using only the stdlib."""
from __future__ import annotations

import json
import urllib.request

TESTNET_HORIZON = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"


def _get_json(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json",
                 "User-Agent": "stellar-agent-payment-safety-monitor/0.1"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def fetch_payments(account_id: str, limit: int = 20,
                   horizon: str = TESTNET_HORIZON) -> list[dict]:
    """Return recent payment operations for an account, newest first,
    with the parent transaction memo attached to each payment."""
    url = (f"{horizon}/accounts/{account_id}/payments"
           f"?limit={limit}&order=desc")
    records = _get_json(url)["_embedded"]["records"]
    payments = [r for r in records if r.get("type") == "payment"]
    memo_cache: dict[str, str] = {}
    for payment in payments:
        tx_hash = payment.get("transaction_hash", "")
        if tx_hash not in memo_cache:
            try:
                tx = _get_json(f"{horizon}/transactions/{tx_hash}")
                memo_cache[tx_hash] = tx.get("memo", "") or ""
            except Exception:
                memo_cache[tx_hash] = ""
        payment["memo"] = memo_cache[tx_hash]
    return payments


def fund_with_friendbot(account_id: str) -> dict:
    """Fund a fresh testnet account via Friendbot (testnet only, free)."""
    return _get_json(f"{FRIENDBOT}/?addr={account_id}")
