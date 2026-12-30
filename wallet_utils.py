"""
Wallet Utilities Module for GENESIS QUANTUM Blockchain Wallet.
Consolidates transaction signing, network broadcasting, and transaction receipt tracking.
"""

from eth_account import Account
from web3 import Web3
from web3.exceptions import TransactionNotFound, TimeExhausted
import config


def sign_transaction(raw_tx: dict, private_key: str = None):
    """
    Signs a raw transaction payload using a private key.

    Args:
        raw_tx (dict): Prepared raw transaction payload dictionary.
        private_key (str, optional): Private key to sign with. Defaults to config.PRIVATE_KEY.

    Returns:
        SignedTransaction:eth_account SignedTransaction object with raw_transaction attribute.
    """
    if raw_tx.get("chainId") != config.CHAIN_ID:
        raise ValueError("Transaction chain does not match configured network.")
    key = private_key or config.PRIVATE_KEY
    if not key.startswith("0x"):
        key = f"0x{key}"
    
    signed_tx = Account.sign_transaction(raw_tx, key)
    return signed_tx


def send_transaction(signed_tx, w3_instance: Web3 = None) -> str:
    """
    Broadcasts a signed transaction to the Ethereum network.

    Args:
        signed_tx: SignedTransaction object from sign_transaction.
        w3_instance (Web3, optional): Web3 instance. Defaults to config.w3.

    Returns:
        str: Hex string representation of the transaction hash.
    """
    provider = w3_instance or config.w3
    
    if provider.eth.chain_id != config.CHAIN_ID:
        raise ValueError("RPC chain does not match configured network.")

    # Handle signed_tx whether it's a SignedTransaction object or raw bytes
    raw_bytes = getattr(signed_tx, "raw_transaction", signed_tx)
    
    tx_hash_bytes = provider.eth.send_raw_transaction(raw_bytes)
    tx_hash_hex = provider.to_hex(tx_hash_bytes)
    return tx_hash_hex


def get_receipt(tx_hash: str, timeout: int = 120, w3_instance: Web3 = None) -> dict:
    """
    Waits for and retrieves the transaction receipt for a given transaction hash.

    Args:
        tx_hash (str): Hex string transaction hash.
        timeout (int, optional): Max seconds to wait. Defaults to 120.
        w3_instance (Web3, optional): Web3 instance. Defaults to config.w3.

    Returns:
        dict: Transaction receipt dictionary.
    """
    provider = w3_instance or config.w3
    
    if isinstance(tx_hash, str) and not tx_hash.startswith("0x"):
        tx_hash = f"0x{tx_hash}"

    try:
        receipt = provider.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
        return dict(receipt)
    except TimeExhausted:
        raise TimeoutError(f"Transaction receipt polling timed out after {timeout} seconds.")
    except TransactionNotFound:
        raise ValueError(f"Transaction hash {tx_hash} not found on the network.")


def show_receipt(tx_hash: str, timeout: int = 120, w3_instance: Web3 = None) -> dict:
    """
    Retrieves and nicely formats transaction receipt details.

    Args:
        tx_hash (str): Hex string transaction hash.
        timeout (int, optional): Max seconds to wait. Defaults to 120.
        w3_instance (Web3, optional): Web3 instance. Defaults to config.w3.

    Returns:
        dict: Transaction receipt object.
    """
    provider = w3_instance or config.w3
    print(f"Polling receipt for Tx Hash: {tx_hash}...")
    
    try:
        receipt = get_receipt(tx_hash, timeout=timeout, w3_instance=provider)
        status_str = "[SUCCESS] Confirmed" if receipt.get("status") == 1 else "[FAILED] Reverted"
        
        gas_used = receipt.get("gasUsed", 0)
        effective_gas_price = receipt.get("effectiveGasPrice", 0)
        total_fee_eth = provider.from_wei(gas_used * effective_gas_price, "ether")

        print("=" * 60)
        print(" TRANSACTION RECEIPT DETAILS")
        print("=" * 60)
        print(f"  Status          : {status_str}")
        print(f"  Tx Hash         : {provider.to_hex(receipt.get('transactionHash'))}")
        print(f"  Block Number    : {receipt.get('blockNumber')}")
        print(f"  From Address    : {receipt.get('from')}")
        print(f"  To Address      : {receipt.get('to')}")
        print(f"  Gas Used        : {gas_used:,}")
        print(f"  Tx Fee (ETH)    : {total_fee_eth:.8f} ETH")
        print("=" * 60)
        return receipt
    except Exception as e:
        print(f"Error obtaining receipt: {e}")
        return None


if __name__ == "__main__":
    print("Testing wallet_utils module structure...")
    import transaction
    
    # Create sample transaction
    sample_tx = transaction.create_transaction(
        to_address="0x000000000000000000000000000000000000dEaD",
        value_in_ether=0.0001
    )
    
    # Sign sample transaction
    signed = sign_transaction(sample_tx)
    print(f"Sample transaction signed successfully!")
    print(f"  Hash: {signed.hash.hex()}")
    print(f"  Raw Tx Bytes: {signed.raw_transaction.hex()[:40]}...")
