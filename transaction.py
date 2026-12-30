"""
Transaction Construction Module for GENESIS QUANTUM Blockchain Wallet.
Prepares EIP-1559 and Legacy Ethereum transaction payload dictionaries.
"""

from web3 import Web3
import config


def create_transaction(
    to_address: str,
    value_in_ether: float,
    data: bytes = b"",
    is_eip1559: bool = True,
    sender_address: str = None,
    w3_instance: Web3 = None
) -> dict:
    """
    Constructs a raw Ethereum transaction dictionary ready for signing.

    Args:
        to_address (str): Destination Ethereum address.
        value_in_ether (float): Amount of ETH to send.
        data (bytes, optional): Optional payload data. Defaults to b"".
        is_eip1559 (bool, optional): Whether to build EIP-1559 (Type 2) tx. Defaults to True.
        sender_address (str, optional): Sender address for nonce lookup. Defaults to config.ACCOUNT_ADDRESS.
        w3_instance (Web3, optional): Web3 instance. Defaults to config.w3.

    Returns:
        dict: Prepared transaction dictionary.
    """
    provider = w3_instance or config.w3
    from_addr = provider.to_checksum_address(sender_address or config.ACCOUNT_ADDRESS)
    recipient = provider.to_checksum_address(to_address)
    value_wei = provider.to_wei(value_in_ether, "ether")
    
    # Get current nonce for sender
    if provider.eth.chain_id != config.CHAIN_ID:
        raise ValueError("RPC chain does not match configured chain.")
    if value_wei < 0:
        raise ValueError("Transaction amount cannot be negative.")
    nonce = provider.eth.get_transaction_count(from_addr, "pending")
    chain_id = config.CHAIN_ID

    gas = provider.eth.estimate_gas({"from": from_addr, "to": recipient, "value": value_wei, "data": data})

    if is_eip1559:
        # EIP-1559 Gas Estimation
        latest_block = provider.eth.get_block("latest")
        base_fee = latest_block.get("baseFeePerGas", provider.to_wei(2, "gwei"))
        
        try:
            max_priority_fee = provider.eth.max_priority_fee
        except Exception:
            max_priority_fee = provider.to_wei(1.5, "gwei")
            
        max_fee_per_gas = (base_fee * 2) + max_priority_fee

        tx_payload = {
            "chainId": chain_id,
            "nonce": nonce,
            "to": recipient,
            "value": value_wei,
            "gas": gas,
            "maxFeePerGas": max_fee_per_gas,
            "maxPriorityFeePerGas": max_priority_fee,
            "data": data,
            "type": 2
        }
    else:
        # Legacy Gas Estimation
        gas_price = provider.eth.gas_price

        tx_payload = {
            "chainId": chain_id,
            "nonce": nonce,
            "to": recipient,
            "value": value_wei,
            "gas": gas,
            "gasPrice": gas_price,
            "data": data
        }

    return tx_payload


if __name__ == "__main__":
    test_recipient = "0x000000000000000000000000000000000000dEaD"
    print(f"Creating test EIP-1559 transaction to {test_recipient}...")
    tx = create_transaction(to_address=test_recipient, value_in_ether=0.001, is_eip1559=True)
    print("Prepared Transaction Payload:")
    for k, v in tx.items():
        print(f"  {k:20s}: {v}")
