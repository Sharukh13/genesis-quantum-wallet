"""Local transaction history, updated atomically when a receipt arrives."""
import json
import os
import tempfile
from datetime import datetime, timezone
from threading import RLock

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "history.json")
_lock = RLock()


def load_history():
    with _lock:
        try:
            with open(HISTORY_FILE, encoding="utf-8") as file:
                records = json.load(file)
            return records if isinstance(records, list) else []
        except FileNotFoundError:
            return []


def save_transaction(tx_data):
    """Insert or update by hash, preserving the original amount and timestamp."""
    tx_hash = tx_data.get("tx_hash")
    if not isinstance(tx_hash, str) or not tx_hash:
        raise ValueError("Transaction history requires a hash.")
    with _lock:
        records = load_history()
        record = next((item for item in records if str(item.get("tx_hash")).lower() == tx_hash.lower()), None)
        if record is None:
            record = {
                "id": max((item.get("id", 0) for item in records), default=0) + 1,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                "tx_hash": tx_hash,
                "amount_eth": 0.0,
                "network": "Sepolia Testnet",
                "status": "PENDING",
            }
            records.insert(0, record)
        for key in ("from", "to", "amount_eth", "status", "block_number", "network"):
            if key in tx_data and tx_data[key] is not None:
                record[key] = tx_data[key]
        directory = os.path.dirname(os.path.abspath(HISTORY_FILE))
        path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as file:
                path = file.name
                json.dump(records, file, indent=2)
            os.replace(path, HISTORY_FILE)
        finally:
            if path and os.path.exists(path):
                os.unlink(path)
        return record
