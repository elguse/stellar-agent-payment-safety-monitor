"""Send one real Stellar TESTNET payment for the demo.

Reads the agent secret from the SAPM_AGENT_SECRET environment variable
(never hardcode secrets, never use mainnet keys here). Requires
stellar-sdk:  pip install stellar-sdk
"""
import os
import sys

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

HORIZON = "https://horizon-testnet.stellar.org"


def main() -> int:
    secret = os.environ.get("SAPM_AGENT_SECRET")
    destination = os.environ.get("SAPM_DESTINATION")
    if not secret or not destination:
        print("Set SAPM_AGENT_SECRET and SAPM_DESTINATION", file=sys.stderr)
        return 1
    amount = os.environ.get("SAPM_AMOUNT", "1")
    memo = os.environ.get("SAPM_MEMO", "SAPM:demo-001")

    server = Server(HORIZON)
    source = Keypair.from_secret(secret)
    account = server.load_account(source.public_key)
    tx = (
        TransactionBuilder(account, Network.TESTNET_NETWORK_PASSPHRASE,
                           base_fee=100)
        .append_payment_op(destination, Asset.native(), amount)
        .add_text_memo(memo)
        .set_timeout(300)
        .build()
    )
    tx.sign(source)
    response = server.submit_transaction(tx)
    print(response["hash"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
