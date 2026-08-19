"""
Transaction History Persistence Module for GENESIS QUANTUM.
Saves and retrieves transaction execution records to history.json.
"""

import os
import json
from datetime import datetime

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "history.json")


def load_history():
    """Loads transaction history list from history.json."""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_transaction(tx_data: dict):
    """
    Appends a new transaction record to history.json.

    Args:
        tx_data (dict): Dictionary containing tx_hash, from, to, amount_eth, status, block_number, network.
    """
    history = load_history()
    
    record = {
        "id": len(history) + 1,
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "tx_hash": tx_data.get("tx_hash"),
        "from": tx_data.get("from"),
        "to": tx_data.get("to"),
        "amount_eth": tx_data.get("amount_eth", 0.0),
        "status": tx_data.get("status", "SUCCESS"),
        "block_number": tx_data.get("block_number"),
        "network": tx_data.get("network", "Sepolia Testnet")
    }
    
    # Avoid duplicate tx hashes
    if not any(item.get("tx_hash") == record["tx_hash"] for item in history if record["tx_hash"]):
        history.insert(0, record)  # Newest first
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2)
        except Exception as e:
            print(f"Error saving transaction history: {e}")
            
    return record


if __name__ == "__main__":
    print("Testing history module...")
    save_transaction({
        "tx_hash": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
        "from": "0x9E8d0700C46639e66fe253079A7EB29A9C5c8076",
        "to": "0x000000000000000000000000000000000000dEaD",
        "amount_eth": 0.001,
        "status": "SUCCESS",
        "block_number": 1234567
    })
    print(f"Loaded records: {len(load_history())}")
