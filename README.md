# Stellar Agent Payment Safety Monitor

A small, auditable safety layer for AI agents that pay on Stellar.
An operator defines a payment policy once; the monitor checks every
outgoing payment from the agent's account against that policy and flags
violations, and can pre-check a planned payment before it is sent.

Built for **Stellar Hacks: Full Orbit** (DoraHacks BUIDL 55117).
Testnet only — no mainnet keys, no real funds.

## Policy checks

- **Destination allowlist** — payments may only go to approved accounts.
- **Per-payment amount cap** — a single payment may not exceed the cap.
- **Allowed assets** — e.g. native XLM only.
- **Mandatory memo with required prefix** — every payment must carry an
  auditable memo such as `SAPM:invoice-123`.

Every violation found is reported, not just the first one.

## Live testnet proof

- Agent account: `GAWVZYLS6FO3LSW4BLPD7AIPFSYGYSQXOSIDJ2TA5U4IJVVDQ2LFGL7D`
- Allowlisted destination: `GBJ2TJHBIUN5UP6QYUWA2PJWQLIEFNGSZ6EANLVXPKVG3YOS33TVNKUR`
- Demo payment: 1 XLM, memo `SAPM:demo-001`
- Transaction hash: `3a80ab5b202a59c0d15c32091be69c3b927e161d5b190b57de3a942783cef0be`
- Explorer: https://stellar.expert/explorer/testnet/tx/3a80ab5b202a59c0d15c32091be69c3b927e161d5b190b57de3a942783cef0be
- Horizon: https://horizon-testnet.stellar.org/transactions/3a80ab5b202a59c0d15c32091be69c3b927e161d5b190b57de3a942783cef0be

Both accounts were funded for free by Friendbot on testnet.

## Usage

The monitor itself uses only the Python standard library.

Watch recent outgoing payments of an account against a policy
(exit code 0 = all pass, 2 = at least one violation):

```bash
PYTHONPATH=src python3 -m agent_payment_monitor.cli watch \
  --account GAWVZYLS6FO3LSW4BLPD7AIPFSYGYSQXOSIDJ2TA5U4IJVVDQ2LFGL7D \
  --policy policy.json
# PASS  1.0000000 -> GBJ2TJHB...  memo='SAPM:demo-001'  tx=3a80ab5b...
```

Pre-check a planned payment before signing it:

```bash
PYTHONPATH=src python3 -m agent_payment_monitor.cli check-intent \
  --to GBJ2TJHBIUN5UP6QYUWA2PJWQLIEFNGSZ6EANLVXPKVG3YOS33TVNKUR \
  --amount 99 --memo SAPM:demo-002 --policy policy.json
# VIOLATION: amount 99 exceeds cap 5
```

Policy format (`policy.json`, see also `policy.example.json`):

```json
{
  "allowlist": ["GBJ2TJHBIUN5UP6QYUWA2PJWQLIEFNGSZ6EANLVXPKVG3YOS33TVNKUR"],
  "max_amount": "5",
  "allowed_assets": ["native"],
  "require_memo": true,
  "memo_prefix": "SAPM:"
}
```

## Send a testnet payment

Requires `stellar-sdk` (`pip install -r requirements.txt`). The secret
is read from the environment, never hardcoded:

```bash
export SAPM_AGENT_SECRET=S...        # testnet secret only
export SAPM_DESTINATION=G...
SAPM_AMOUNT=1 SAPM_MEMO=SAPM:demo-001 python3 send_test_payment.py
```

## Tests

```bash
python3 -m unittest discover -s tests -v
# Ran 9 tests ... OK
```

## Honest scope

This is a working prototype, not a production guardrail. It reads
payments from Horizon after they settle (watcher mode) and validates
intents before signing (check-intent mode); it does not hold keys,
co-sign, or block a transaction on-chain. A production version would
put the policy check in the signing path (e.g. a co-signer service or
a Soroban policy contract) so a violating payment cannot be submitted
at all.

## Layout

- `src/agent_payment_monitor/policy.py` — policy model + evaluation
- `src/agent_payment_monitor/horizon.py` — stdlib Horizon/Friendbot client
- `src/agent_payment_monitor/cli.py` — `watch` and `check-intent` commands
- `send_test_payment.py` — one real testnet payment via stellar-sdk
- `tests/test_policy.py` — 9 unit tests
