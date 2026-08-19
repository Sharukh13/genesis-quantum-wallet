"""
Wallet Generation and Account Management Module.
Provides capabilities to generate new Ethereum wallets and sign initialization messages.
"""

from eth_account import Account
from eth_account.messages import encode_defunct


def create_wallet():
    """
    Generates a brand new random Ethereum wallet.

    Returns:
        dict: Containing 'address', 'private_key', and 'account' object.
    """
    account = Account.create()
    return {
        "address": account.address,
        "private_key": account.key.hex(),
        "account": account
    }


def sign_message(private_key: str, message_text: str) -> dict:
    """
    Signs a plain text message using an account's private key.

    Args:
        private_key (str): Hex private key.
        message_text (str): Plain text string message to sign.

    Returns:
        dict: Containing 'message', 'signature', and 'signer_address'.
    """
    if not private_key.startswith("0x"):
        private_key = f"0x{private_key}"
    
    account = Account.from_key(private_key)
    encoded_msg = encode_defunct(text=message_text)
    signed_msg = account.sign_message(encoded_msg)

    return {
        "message": message_text,
        "signature": signed_msg.signature.hex(),
        "signer_address": account.address
    }


if __name__ == "__main__":
    print("Generating new Ethereum test wallet...")
    new_wallet = create_wallet()
    print(f"  Address     : {new_wallet['address']}")
    print(f"  Private Key : {new_wallet['private_key']}")

    init_msg = "Genesis Quantum Wallet Initialized"
    signed = sign_message(new_wallet['private_key'], init_msg)
    print(f"\nSigning initialization message: '{init_msg}'")
    print(f"  Signature   : {signed['signature'][:30]}...")
