"""CLI: watch an agent account's payments, or pre-check a payment intent."""
from __future__ import annotations

import argparse
import json
import sys

from .horizon import TESTNET_HORIZON, fetch_payments
from .policy import Policy, evaluate


def cmd_watch(args) -> int:
    policy = Policy.from_file(args.policy)
    payments = fetch_payments(args.account, limit=args.limit, horizon=args.horizon)
    outgoing = [p for p in payments if p.get("from") == args.account]
    results = []
    for p in outgoing:
        verdict = evaluate(p, policy)
        results.append({
            "tx": p.get("transaction_hash"),
            "to": p.get("to"),
            "amount": p.get("amount"),
            "asset": p.get("asset_type"),
            "memo": p.get("memo", ""),
            "verdict": str(verdict),
        })
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        if not results:
            print(f"No outgoing payments found for {args.account}")
        for r in results:
            print(f"{r['verdict']}  {r['amount']} -> {r['to']}  "
                  f"memo={r['memo']!r}  tx={r['tx']}")
    return 0 if all(r["verdict"] == "PASS" for r in results) else 2


def cmd_check_intent(args) -> int:
    policy = Policy.from_file(args.policy)
    verdict = evaluate(
        {"to": args.to, "amount": args.amount,
         "asset_type": "native", "memo": args.memo or ""},
        policy,
    )
    print(verdict)
    return 0 if verdict.ok else 2


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="agent-payment-monitor")
    sub = parser.add_subparsers(dest="command", required=True)

    watch = sub.add_parser("watch", help="check recent outgoing payments")
    watch.add_argument("--account", required=True)
    watch.add_argument("--policy", required=True)
    watch.add_argument("--limit", type=int, default=20)
    watch.add_argument("--horizon", default=TESTNET_HORIZON)
    watch.add_argument("--json", action="store_true")
    watch.set_defaults(func=cmd_watch)

    intent = sub.add_parser("check-intent", help="pre-check a planned payment")
    intent.add_argument("--to", required=True)
    intent.add_argument("--amount", required=True)
    intent.add_argument("--memo", default="")
    intent.add_argument("--policy", required=True)
    intent.set_defaults(func=cmd_check_intent)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
