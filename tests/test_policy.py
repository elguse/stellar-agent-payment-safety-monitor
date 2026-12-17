import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_payment_monitor.policy import Policy, evaluate

DEST = "GBRPYHIL2CI3FNQ4BXLFMNDLFJUNPU2HY3ZMFSHONUCEOASW7QC7OX2H"
OTHER = "GA5ZSEJYB37JRC5AVCIA5MOP4RHTM335X2KGX3IHOJAPP5RE34K4KZVN"

POLICY = Policy(
    allowlist=[DEST],
    max_amount=Decimal("5"),
    allowed_assets=["native"],
    require_memo=True,
    memo_prefix="SAPM:",
)


def payment(**overrides):
    base = {"to": DEST, "amount": "1.0000000",
            "asset_type": "native", "memo": "SAPM:demo-001"}
    base.update(overrides)
    return base


class TestPolicy(unittest.TestCase):
    def test_compliant_payment_passes(self):
        self.assertTrue(evaluate(payment(), POLICY).ok)

    def test_amount_at_cap_passes(self):
        self.assertTrue(evaluate(payment(amount="5"), POLICY).ok)

    def test_amount_over_cap_rejected(self):
        verdict = evaluate(payment(amount="5.0000001"), POLICY)
        self.assertFalse(verdict.ok)
        self.assertIn("exceeds cap", verdict.violations[0])

    def test_destination_not_allowlisted_rejected(self):
        verdict = evaluate(payment(to=OTHER), POLICY)
        self.assertFalse(verdict.ok)
        self.assertIn("not in allowlist", verdict.violations[0])

    def test_missing_memo_rejected(self):
        verdict = evaluate(payment(memo=""), POLICY)
        self.assertFalse(verdict.ok)
        self.assertIn("memo is required", verdict.violations[0])

    def test_wrong_memo_prefix_rejected(self):
        verdict = evaluate(payment(memo="hello"), POLICY)
        self.assertFalse(verdict.ok)
        self.assertIn("does not start with", verdict.violations[0])

    def test_non_native_asset_rejected(self):
        verdict = evaluate(
            payment(asset_type="credit_alphanum4", asset_code="USDC",
                    asset_issuer=OTHER),
            POLICY,
        )
        self.assertFalse(verdict.ok)
        self.assertIn("not in allowed assets", verdict.violations[0])

    def test_multiple_violations_all_reported(self):
        verdict = evaluate(payment(to=OTHER, amount="99", memo=""), POLICY)
        self.assertFalse(verdict.ok)
        self.assertEqual(len(verdict.violations), 3)

    def test_policy_from_dict(self):
        policy = Policy.from_dict({"allowlist": [DEST], "max_amount": "2.5"})
        self.assertEqual(policy.max_amount, Decimal("2.5"))
        self.assertTrue(policy.require_memo)


if __name__ == "__main__":
    unittest.main()
