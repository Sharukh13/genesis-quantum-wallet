"""Offline regression tests; no transaction is broadcast or RPC contacted."""
import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from eth_account import Account

# Generate an ephemeral key and prevent import-time RPC calls.
with patch.dict(os.environ, {"PRIVATE_KEY": Account.create().key.hex(), "CHAIN_ID": "11155111"}):
    with patch("web3.Web3.is_connected", return_value=False):
        import app as wallet_app
import config
import history


class WalletTests(unittest.TestCase):
    def setUp(self):
        self.client = wallet_app.app.test_client()

    def test_loaded_key_never_returned(self):
        with patch.object(config.w3, "is_connected", return_value=False):
            response = self.client.get("/api/wallet?show_pk=true")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(config.PRIVATE_KEY, response.get_data(as_text=True))
        self.assertNotIn("private_key", response.json["data"])
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_cross_origin_and_host_rejected(self):
        response = self.client.post("/api/wallet/generate", json={}, headers={"Origin": "https://untrusted.example"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/api/wallet", headers={"Host": "untrusted.example"}).status_code, 400)
        self.assertEqual(self.client.post("/api/wallet/generate", data="test").status_code, 415)

    def test_decimal_validation(self):
        self.assertEqual(wallet_app.parse_amount("0.000000000000000001"), Decimal("1e-18"))
        for invalid in (None, True, "NaN", "-1", "1e-19", "Infinity"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                wallet_app.parse_amount(invalid)

    def test_signing_with_exact_integer_strings_and_wrong_chain(self):
        tx = {
            "chainId": "11155111", "nonce": "0", "to": Account.create().address,
            "value": "9007199254740993", "gas": "21000", "gasPrice": "1000000000",
            "data": "0x",
        }
        normalized = wallet_app.normalize_transaction(tx)
        self.assertEqual(normalized["value"], 9007199254740993)
        response = self.client.post("/api/transaction/sign", json={"transaction": tx})
        self.assertEqual(response.status_code, 200, response.get_json())
        tx["chainId"] = "1"
        self.assertEqual(self.client.post("/api/transaction/sign", json={"transaction": tx}).status_code, 400)

    def test_broadcast_rejects_mismatched_signature_without_sending(self):
        tx = {
            "chainId": "11155111", "nonce": "0", "to": Account.create().address,
            "value": "100", "gas": "21000", "gasPrice": "1000000000", "data": "0x",
        }
        with patch.object(wallet_app.wallet_utils, "send_transaction") as send:
            response = self.client.post("/api/transaction/send", json={
                "transaction": tx, "signed_raw_transaction": "0xdeadbeef"
            })
            self.assertEqual(response.status_code, 400)
            send.assert_not_called()

    def test_history_receipt_updates_without_losing_amount(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(history, "HISTORY_FILE", str(Path(directory) / "history.json")):
            history.save_transaction({"tx_hash": "0xabc", "amount_eth": 0.5, "status": "PENDING"})
            history.save_transaction({"tx_hash": "0xABC", "status": "SUCCESS", "block_number": 7})
            records = history.load_history()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["amount_eth"], 0.5)
            self.assertEqual(records[0]["status"], "SUCCESS")
            self.assertEqual(records[0]["block_number"], 7)


if __name__ == "__main__":
    unittest.main()
