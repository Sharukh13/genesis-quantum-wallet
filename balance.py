"""
Balance Module for GENESIS QUANTUM Blockchain Wallet.
Queries native Ethereum (ETH) account balances via Web3.
"""

from web3 import Web3
import config


def get_balance(address: str, w3_instance: Web3 = None) -> float:
    """
    Retrieves native ETH balance for a given Ethereum address.

    Args:
        address (str): Ethereum address.
        w3_instance (Web3, optional): Web3 instance to use. Defaults to config.w3.

    Returns:
        float: Balance in ETH (Ether).
    """
    provider = w3_instance or config.w3
    checksum_addr = provider.to_checksum_address(address)
    balance_wei = provider.eth.get_balance(checksum_addr)
    balance_eth = provider.from_wei(balance_wei, "ether")
    return float(balance_eth)


def show_balance(address: str, w3_instance: Web3 = None) -> float:
    """
    Retrieves and nicely displays the ETH balance for a given address.

    Args:
        address (str): Ethereum address.
        w3_instance (Web3, optional): Web3 instance to use. Defaults to config.w3.

    Returns:
        float: Balance in ETH.
    """
    provider = w3_instance or config.w3
    checksum_addr = provider.to_checksum_address(address)
    balance = get_balance(checksum_addr, provider)
    
    print("-" * 50)
    print(f" Account Address : {checksum_addr}")
    print(f" Native Balance  : {balance:.6f} ETH")
    print("-" * 50)
    return balance


if __name__ == "__main__":
    target_address = config.ACCOUNT_ADDRESS
    print(f"Checking balance for loaded config account: {target_address}")
    show_balance(target_address)
