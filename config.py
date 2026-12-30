"""
Configuration Module for GENESIS QUANTUM Blockchain Wallet.
Loads environment variables from .env and exposes initialized Web3 & Account objects.
"""

import os
import sys
from dotenv import load_dotenv
from web3 import Web3
from eth_account import Account

# Load environment variables from .env
load_dotenv()

FALLBACK_RPC_PROVIDERS = [
    "https://ethereum-sepolia-rpc.publicnode.com",
    "https://1rpc.io/sepolia",
    "https://sepolia.drpc.org",
    "https://rpc.sepolia.org"
]

ENV_RPC_URL = os.getenv("RPC_URL", "https://ethereum-sepolia-rpc.publicnode.com")
CHAIN_ID_STR = os.getenv("CHAIN_ID", "11155111")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")

if not PRIVATE_KEY:
    raise ValueError("Missing PRIVATE_KEY in environment configuration (.env).")

try:
    CHAIN_ID = int(CHAIN_ID_STR)
except ValueError:
    raise ValueError("CHAIN_ID must be a valid integer.") from None

# Format private key properly
if not PRIVATE_KEY.startswith("0x"):
    PRIVATE_KEY = f"0x{PRIVATE_KEY}"

# Function to find working Web3 provider
def initialize_web3_provider():
    primary_url = ENV_RPC_URL
    rpc_list = [primary_url] + ([url for url in FALLBACK_RPC_PROVIDERS if url != primary_url] if CHAIN_ID == 11155111 else [])
    
    for url in rpc_list:
        try:
            provider = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 5}))
            if provider.is_connected() and provider.eth.chain_id == CHAIN_ID:
                return provider, url
        except Exception:
            continue
            
    # Fallback default
    return Web3(Web3.HTTPProvider(primary_url, request_kwargs={"timeout": 5})), primary_url

w3, RPC_URL = initialize_web3_provider()

# Derive Account from Private Key
try:
    ACCOUNT = Account.from_key(PRIVATE_KEY)
    ACCOUNT_ADDRESS = ACCOUNT.address
except Exception as e:
    raise ValueError("Invalid PRIVATE_KEY in local configuration.") from None


def network_connected():
    """Require both RPC connectivity and the configured network."""
    try:
        return w3.is_connected() and w3.eth.chain_id == CHAIN_ID
    except Exception:
        return False


def print_config_summary(show_private_key: bool = False):
    """Prints a summary of the current configuration and connection status."""
    connected = network_connected()
    print("=" * 60)
    print(" GENESIS QUANTUM - Wallet Configuration Status")
    print("=" * 60)
    print("  RPC Endpoint : configured locally")
    print(f"  Chain ID     : {CHAIN_ID}")
    print(f"  Connected    : {'[SUCCESS] Yes' if connected else '[FAILED] No'}")
    print(f"  Public Addr  : {ACCOUNT_ADDRESS}")
    # Never print the loaded signing key.
    print("=" * 60)


if __name__ == "__main__":
    print_config_summary()
