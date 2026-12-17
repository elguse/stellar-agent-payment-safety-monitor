"""Policy evaluation for agent payments on Stellar.

A payment is checked against an operator-defined policy before (intent check)
or after (watcher check) it moves. The policy is deliberately small and
auditable: destination allowlist, per-payment amount cap, allowed assets,
and a mandatory memo with an optional required prefix.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path


@dataclass
class Policy:
    allowlist: list[str] = field(default_factory=list)
    max_amount: Decimal = Decimal("5")
    allowed_assets: list[str] = field(default_factory=lambda: ["native"])
    require_memo: bool = True
    memo_prefix: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "Policy":
        return cls(
            allowlist=list(data.get("allowlist", [])),
            max_amount=Decimal(str(data.get("max_amount", "5"))),
            allowed_assets=list(data.get("allowed_assets", ["native"])),
            require_memo=bool(data.get("require_memo", True)),
            memo_prefix=str(data.get("memo_prefix", "")),
        )

    @classmethod
    def from_file(cls, path: str | Path) -> "Policy":
        return cls.from_dict(json.loads(Path(path).read_text()))


@dataclass
class Verdict:
    ok: bool
    violations: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return "PASS" if self.ok else "VIOLATION: " + "; ".join(self.violations)


def _asset_id(payment: dict) -> str:
    if payment.get("asset_type") == "native" or payment.get("asset") == "native":
        return "native"
    code = payment.get("asset_code") or payment.get("asset") or ""
    issuer = payment.get("asset_issuer") or ""
    return f"{code}:{issuer}" if issuer else str(code)


def evaluate(payment: dict, policy: Policy) -> Verdict:
    """Evaluate one payment dict.

    Expected keys (Horizon operation shape): ``to``, ``amount``,
    ``asset_type``/``asset_code``/``asset_issuer``, and ``memo``
    (attached by the watcher from the parent transaction).
    """
    violations: list[str] = []

    destination = payment.get("to") or payment.get("destination") or ""
    if policy.allowlist and destination not in policy.allowlist:
        violations.append(f"destination {destination or '<missing>'} not in allowlist")

    try:
        amount = Decimal(str(payment.get("amount", "")))
    except InvalidOperation:
        violations.append(f"amount {payment.get('amount')!r} is not a number")
        amount = None
    if amount is not None:
        if amount <= 0:
            violations.append(f"amount {amount} is not positive")
        elif amount > policy.max_amount:
            violations.append(
                f"amount {amount} exceeds cap {policy.max_amount}"
            )

    asset = _asset_id(payment)
    if policy.allowed_assets and asset not in policy.allowed_assets:
        violations.append(f"asset {asset} not in allowed assets {policy.allowed_assets}")

    memo = payment.get("memo") or ""
    if policy.require_memo and not memo:
        violations.append("memo is required but missing")
    elif policy.memo_prefix and not memo.startswith(policy.memo_prefix):
        violations.append(
            f"memo {memo!r} does not start with required prefix {policy.memo_prefix!r}"
        )

    return Verdict(ok=not violations, violations=violations)
