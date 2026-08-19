"""
GENESIS QUANTUM - Interactive Blockchain Wallet Application.
Integrates wallet generation, balance checking, transaction creation, signing, broadcasting, and receipt inspection.
"""

import sys
import config
import wallet
import balance
import transaction
import wallet_utils


def print_header():
    print("\n" + "=" * 65)
    print("        GENESIS QUANTUM - ETHEREUM BLOCKCHAIN WALLET        ")
    print("=" * 65)


def print_menu():
    print("\nSelect an operation:")
    print("  [1] Generate New Ethereum Wallet")
    print("  [2] View Loaded Account Keys & Balance (Public & Private Key)")
    print("  [3] Check Balance of Any Address")
    print("  [4] Create Transaction Payload")
    print("  [5] Sign & Broadcast Transaction")
    print("  [6] Check Transaction Receipt")
    print("  [7] Show Configuration & Connection Status")
    print("  [0] Exit")
    print("-" * 65)


def menu_generate_wallet():
    print("\n--- [1] Generate New Ethereum Wallet ---")
    new_w = wallet.create_wallet()
    print(f"Generated Public Address (Public Key) : {new_w['address']}")
    print(f"Generated Private Key                 : {new_w['private_key']}")
    
    sign_init = input("Sign initialization message with this wallet? (y/n): ").strip().lower()
    if sign_init == "y":
        msg = "Genesis Quantum Wallet Initialized"
        res = wallet.sign_message(new_w["private_key"], msg)
        print(f"Signed Message: '{res['message']}'")
        print(f"Signature:      {res['signature']}")


def menu_view_loaded_account():
    print("\n--- [2] View Loaded Account Keys & Balance ---")
    print("=" * 60)
    print(f"  Public Address (Public Key) : {config.ACCOUNT_ADDRESS}")
    print(f"  Private Key                 : {config.PRIVATE_KEY}")
    print("=" * 60)
    balance.show_balance(config.ACCOUNT_ADDRESS)


def menu_check_balance():
    print("\n--- [3] Check Balance of Any Address ---")
    target_addr = input("Enter Ethereum Address (0x...): ").strip()
    if not target_addr:
        print("Address cannot be empty.")
        return
    try:
        balance.show_balance(target_addr)
    except Exception as e:
        print(f"Error fetching balance: {e}")


def menu_create_transaction():
    print("\n--- [4] Create Transaction Payload ---")
    to_addr = input("Enter Recipient Address (0x...): ").strip()
    if not to_addr:
        print("Recipient address is required.")
        return dict()
    
    val_str = input("Enter Value in ETH (e.g. 0.001): ").strip()
    try:
        val_eth = float(val_str)
    except ValueError:
        print("Invalid ETH amount.")
        return dict()

    tx_type_str = input("Use EIP-1559 Type 2 Transaction? (y/n, default=y): ").strip().lower()
    is_eip1559 = tx_type_str != "n"

    try:
        raw_tx = transaction.create_transaction(
            to_address=to_addr,
            value_in_ether=val_eth,
            is_eip1559=is_eip1559
        )
        print("\nSuccessfully Created Transaction Payload:")
        for k, v in raw_tx.items():
            print(f"  {k:22s}: {v}")
        return raw_tx
    except Exception as e:
        print(f"Error creating transaction: {e}")
        return dict()


def menu_sign_and_send(stashed_tx=None):
    print("\n--- [5] Sign & Broadcast Transaction ---")
    raw_tx = stashed_tx
    if not raw_tx:
        print("No prepared transaction found. Creating one now...")
        raw_tx = menu_create_transaction()

    if not raw_tx:
        print("Aborting sign & send: No transaction payload.")
        return

    confirm = input("Confirm signing & broadcasting this transaction to network? (y/n): ").strip().lower()
    if confirm != "y":
        print("Transaction canceled by user.")
        return

    try:
        signed_tx = wallet_utils.sign_transaction(raw_tx, config.PRIVATE_KEY)
        print(f"\nTransaction Signed!")
        print(f"  Tx Hash: {signed_tx.hash.hex()}")

        tx_hash_hex = wallet_utils.send_transaction(signed_tx)
        print(f"\n[SUCCESS] Transaction Broadcasted!")
        print(f"  Tx Hash: {tx_hash_hex}")

        check_receipt = input("\nWait for transaction receipt now? (y/n): ").strip().lower()
        if check_receipt == "y":
            wallet_utils.show_receipt(tx_hash_hex)
    except Exception as e:
        print(f"Error signing/sending transaction: {e}")


def menu_check_receipt():
    print("\n--- [6] Check Transaction Receipt ---")
    tx_hash = input("Enter Transaction Hash (0x...): ").strip()
    if not tx_hash:
        print("Transaction hash cannot be empty.")
        return
    wallet_utils.show_receipt(tx_hash)


def main():
    print_header()
    config.print_config_summary()

    last_created_tx = None

    while True:
        print_menu()
        choice = input("Enter choice (0-7): ").strip()

        if choice == "1":
            menu_generate_wallet()
        elif choice == "2":
            menu_view_loaded_account()
        elif choice == "3":
            menu_check_balance()
        elif choice == "4":
            last_created_tx = menu_create_transaction()
        elif choice == "5":
            menu_sign_and_send(last_created_tx)
            last_created_tx = None
        elif choice == "6":
            menu_check_receipt()
        elif choice == "7":
            config.print_config_summary(show_private_key=True)
        elif choice == "0":
            print("\nExiting Genesis Quantum Wallet. Goodbye!")
            sys.exit(0)
        else:
            print("Invalid choice. Please enter a number between 0 and 7.")


if __name__ == "__main__":
    main()
