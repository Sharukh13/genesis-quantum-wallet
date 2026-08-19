"""
GENESIS QUANTUM - Flask Web Server & Web3 REST API Backend.
Serves the 3D Web Frontend and exposes real Web3 blockchain REST endpoints.
"""

import os
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from web3 import Web3
import config
import wallet
import balance
import transaction
import wallet_utils
import history

app = Flask(__name__)
CORS(app)


def mask_rpc_url(url: str) -> str:
    """Masks sensitive parameters or API keys in an RPC URL."""
    if not url:
        return ""
    if "api_key" in url or "infura.io" in url or "alchemy.com" in url:
        parts = url.split("/")
        if len(parts) > 3:
            parts[-1] = "••••••••••••"
            return "/".join(parts)
    return url


@app.route("/")
def index():
    """Renders the 3D Genesis Quantum Web UI."""
    return render_template("index.html")


@app.route("/api/status", methods=["GET"])
def get_status():
    """Returns network connection status, RPC details, chain ID, and latest block number."""
    try:
        connected = config.w3.is_connected()
        latest_block = config.w3.eth.block_number if connected else None
        
        return jsonify({
            "success": True,
            "connected": connected,
            "rpc_url": mask_rpc_url(config.RPC_URL),
            "chain_id": config.CHAIN_ID,
            "network_name": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}",
            "current_account": config.ACCOUNT_ADDRESS,
            "latest_block": latest_block,
            "web3_connected": connected
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/connection/test", methods=["POST"])
def test_connection():
    """Performs an active RPC ping test to confirm connection status."""
    try:
        connected = config.w3.is_connected()
        if connected:
            block_num = config.w3.eth.block_number
            gas_price = config.w3.eth.gas_price
            gas_price_gwei = float(config.w3.from_wei(gas_price, "gwei"))
            
            return jsonify({
                "success": True,
                "connected": True,
                "status_text": "Connected",
                "latest_block": block_num,
                "gas_price_gwei": round(gas_price_gwei, 2),
                "chain_id": config.CHAIN_ID,
                "rpc_url": mask_rpc_url(config.RPC_URL)
            })
        else:
            return jsonify({
                "success": False,
                "connected": False,
                "status_text": "Disconnected",
                "error": "Failed to connect to Ethereum RPC endpoint."
            })
    except Exception as e:
        return jsonify({"success": False, "connected": False, "error": str(e)}), 500


@app.route("/api/wallet", methods=["GET"])
def get_loaded_wallet():
    """Returns loaded account details securely."""
    try:
        include_pk = request.args.get("show_pk", "false").lower() == "true"
        connected = config.w3.is_connected()
        bal_eth = balance.get_balance(config.ACCOUNT_ADDRESS) if connected else 0.0
        bal_wei = str(config.w3.to_wei(bal_eth, "ether")) if connected else "0"

        data = {
            "address": config.ACCOUNT_ADDRESS,
            "public_key": config.ACCOUNT_ADDRESS,
            "private_key": config.PRIVATE_KEY if include_pk else "••••••••••••••••••••••••••••••••••••",
            "is_pk_hidden": not include_pk,
            "balance_eth": bal_eth,
            "balance_wei": bal_wei,
            "network": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}",
            "chain_id": config.CHAIN_ID,
            "connection_status": "Connected" if connected else "Disconnected",
            "last_updated": datetime.utcnow().strftime("%H:%M:%S UTC")
        }
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/wallet/balance", methods=["GET"])
def get_wallet_balance():
    """Returns current ETH balance for loaded account with timestamp."""
    try:
        bal_eth = balance.get_balance(config.ACCOUNT_ADDRESS)
        bal_wei = str(config.w3.to_wei(bal_eth, "ether"))
        
        return jsonify({
            "success": True,
            "address": config.ACCOUNT_ADDRESS,
            "balance_eth": bal_eth,
            "balance_wei": bal_wei,
            "last_updated": datetime.utcnow().strftime("%H:%M:%S UTC")
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/wallet/generate", methods=["POST"])
def generate_new_wallet():
    """Generates a real new random Ethereum account using Python wallet module."""
    try:
        req_data = request.get_json() or {}
        sign_init = req_data.get("sign_init", False)
        
        new_w = wallet.create_wallet()
        result = {
            "address": new_w["address"],
            "public_key": new_w["address"],
            "private_key": new_w["private_key"],
            "warning": "SECURITY WARNING: Keep your private key secret! Never share or publish your private key."
        }
        
        if sign_init:
            init_msg = "Genesis Quantum Wallet Initialized"
            signed_res = wallet.sign_message(new_w["private_key"], init_msg)
            result["signed_message"] = signed_res
            
        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/address/balance", methods=["POST"])
def check_address_balance():
    """Validates Ethereum address and returns native ETH & Wei balance."""
    try:
        req_data = request.get_json() or {}
        target_addr = req_data.get("address", "").strip()
        
        if not target_addr:
            return jsonify({"success": False, "error": "Ethereum address cannot be empty."}), 400
            
        if not Web3.is_address(target_addr):
            return jsonify({"success": False, "error": f"'{target_addr}' is not a valid Ethereum address."}), 400

        checksum_addr = config.w3.to_checksum_address(target_addr)
        bal_eth = balance.get_balance(checksum_addr)
        bal_wei = str(config.w3.to_wei(bal_eth, "ether"))
        
        return jsonify({
            "success": True,
            "address": checksum_addr,
            "balance_eth": bal_eth,
            "balance_wei": bal_wei,
            "network": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}",
            "query_status": "Success"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/transaction/estimate-gas", methods=["POST"])
def estimate_transaction_gas():
    """Estimates gas units required for a given transaction."""
    try:
        req_data = request.get_json() or {}
        to_addr = req_data.get("to_address")
        value_eth = float(req_data.get("value_in_ether", 0))
        from_addr = req_data.get("from_address", config.ACCOUNT_ADDRESS)
        
        if not to_addr or not Web3.is_address(to_addr):
            return jsonify({"success": False, "error": "Valid recipient address is required."}), 400

        value_wei = config.w3.to_wei(value_eth, "ether")
        
        tx_param = {
            "from": config.w3.to_checksum_address(from_addr),
            "to": config.w3.to_checksum_address(to_addr),
            "value": value_wei
        }

        try:
            estimated_gas = config.w3.eth.estimate_gas(tx_param)
        except Exception:
            estimated_gas = 21000  # Default standard transfer gas limit

        gas_price = config.w3.eth.gas_price
        est_fee_wei = estimated_gas * gas_price
        est_fee_eth = float(config.w3.from_wei(est_fee_wei, "ether"))

        return jsonify({
            "success": True,
            "estimated_gas": estimated_gas,
            "gas_price_wei": gas_price,
            "gas_price_gwei": round(float(config.w3.from_wei(gas_price, "gwei")), 2),
            "estimated_fee_eth": est_fee_eth
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/transaction/create", methods=["POST"])
def create_tx_payload():
    """Constructs real Ethereum raw transaction payload."""
    try:
        req_data = request.get_json() or {}
        to_addr = req_data.get("to_address", "").strip()
        value_eth = float(req_data.get("value_in_ether", 0))
        is_eip1559 = req_data.get("is_eip1559", True)
        sender_addr = req_data.get("from_address", config.ACCOUNT_ADDRESS)
        
        if not to_addr or not Web3.is_address(to_addr):
            return jsonify({"success": False, "error": "Invalid recipient address."}), 400
            
        if value_eth < 0:
            return jsonify({"success": False, "error": "Transaction amount cannot be negative."}), 400

        tx_payload = transaction.create_transaction(
            to_address=to_addr,
            value_in_ether=value_eth,
            is_eip1559=is_eip1559,
            sender_address=sender_addr
        )
        
        # Format payload for clean JSON rendering
        formatted_tx = {}
        for k, v in tx_payload.items():
            if isinstance(v, bytes):
                formatted_tx[k] = "0x" + v.hex() if v else "0x"
            else:
                formatted_tx[k] = v

        return jsonify({
            "success": True,
            "transaction": formatted_tx,
            "from": sender_addr,
            "to": formatted_tx.get("to"),
            "value_eth": value_eth,
            "chain_id": config.CHAIN_ID
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/transaction/sign", methods=["POST"])
def sign_tx():
    """Signs a transaction payload using private key."""
    try:
        req_data = request.get_json() or {}
        tx_payload = req_data.get("transaction")
        pk = req_data.get("private_key") or config.PRIVATE_KEY
        
        if not tx_payload:
            return jsonify({"success": False, "error": "Transaction payload is required."}), 400

        signed_tx = wallet_utils.sign_transaction(tx_payload, pk)
        
        return jsonify({
            "success": True,
            "signed_hash": signed_tx.hash.hex(),
            "raw_transaction": "0x" + signed_tx.raw_transaction.hex(),
            "signing_status": "Signed Successfully"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/transaction/broadcast", methods=["POST"])
@app.route("/api/transaction/send", methods=["POST"])
def sign_and_send_tx():
    """Signs and broadcasts a transaction to the network."""
    try:
        req_data = request.get_json() or {}
        tx_payload = req_data.get("transaction")
        signed_raw_hex = req_data.get("signed_raw_transaction") or req_data.get("raw_transaction")
        pk = req_data.get("private_key") or config.PRIVATE_KEY

        # If tx_payload is not provided, but to_address and value_in_ether are provided, create payload
        if not tx_payload and not signed_raw_hex:
            to_addr = req_data.get("to_address")
            val_eth = float(req_data.get("value_in_ether", 0))
            is_eip1559 = req_data.get("is_eip1559", True)

            if not to_addr or not Web3.is_address(to_addr):
                return jsonify({"success": False, "error": "Recipient address is invalid or missing."}), 400

            tx_payload = transaction.create_transaction(
                to_address=to_addr,
                value_in_ether=val_eth,
                is_eip1559=is_eip1559
            )

        if signed_raw_hex:
            raw_bytes = bytes.fromhex(signed_raw_hex.replace("0x", ""))
            tx_hash_bytes = config.w3.eth.send_raw_transaction(raw_bytes)
            tx_hash_hex = config.w3.to_hex(tx_hash_bytes)
            signed_hash = tx_hash_hex
        else:
            signed_tx = wallet_utils.sign_transaction(tx_payload, pk)
            tx_hash_hex = wallet_utils.send_transaction(signed_tx)
            signed_hash = signed_tx.hash.hex()

        to_recipient = tx_payload.get("to") if tx_payload else req_data.get("to_address", "Unknown")
        val_wei = tx_payload.get("value", 0) if tx_payload else 0
        val_eth = float(config.w3.from_wei(val_wei, "ether")) if val_wei else float(req_data.get("value_in_ether", 0))

        # Record in persistent history
        history.save_transaction({
            "tx_hash": tx_hash_hex,
            "from": config.ACCOUNT_ADDRESS,
            "to": to_recipient,
            "amount_eth": val_eth,
            "status": "SUCCESS",
            "block_number": "Pending",
            "network": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}"
        })

        return jsonify({
            "success": True,
            "tx_hash": tx_hash_hex,
            "signed_hash": signed_hash,
            "sender": config.ACCOUNT_ADDRESS,
            "receiver": to_recipient,
            "amount": val_eth,
            "status": "Broadcasted Success"
        })
    except Exception as e:
        err_msg = str(e)
        if "insufficient funds" in err_msg.lower():
            err_msg = "Insufficient balance in account to cover transfer amount + gas fee."
        elif "nonce too low" in err_msg.lower():
            err_msg = "Transaction nonce too low. Please retry to sync account nonce."
        return jsonify({"success": False, "error": err_msg}), 500


@app.route("/api/transaction/receipt/<tx_hash>", methods=["GET"])
@app.route("/api/transaction/receipt", methods=["POST"])
def get_receipt(tx_hash=None):
    """Retrieves transaction receipt status from the network."""
    try:
        if not tx_hash and request.is_json:
            req_data = request.get_json() or {}
            tx_hash = req_data.get("tx_hash")

        if not tx_hash:
            return jsonify({"success": False, "error": "Transaction hash is required."}), 400

        if not tx_hash.startswith("0x"):
            tx_hash = f"0x{tx_hash}"

        receipt = wallet_utils.get_receipt(tx_hash, timeout=10)
        status_code = receipt.get("status")
        gas_used = receipt.get("gasUsed", 0)
        effective_gas_price = receipt.get("effectiveGasPrice", 0)
        total_fee_wei = gas_used * effective_gas_price
        total_fee_eth = float(config.w3.from_wei(total_fee_wei, "ether"))

        status_str = "SUCCESS" if status_code == 1 else "FAILED"

        formatted = {
            "status": status_str,
            "status_code": status_code,
            "transaction_hash": config.w3.to_hex(receipt.get("transactionHash")),
            "block_number": receipt.get("blockNumber"),
            "from": receipt.get("from"),
            "to": receipt.get("to"),
            "gas_used": gas_used,
            "effective_gas_price_gwei": round(float(config.w3.from_wei(effective_gas_price, "gwei")), 2),
            "total_fee_eth": total_fee_eth,
            "confirmation_status": "Confirmed in Block #" + str(receipt.get("blockNumber"))
        }

        # Update status in persistent history
        history.save_transaction({
            "tx_hash": formatted["transaction_hash"],
            "from": receipt.get("from"),
            "to": receipt.get("to"),
            "amount_eth": 0.0,
            "status": status_str,
            "block_number": receipt.get("blockNumber")
        })

        return jsonify({"success": True, "receipt": formatted})
    except Exception as e:
        err_msg = str(e)
        if "not found" in err_msg.lower():
            return jsonify({"success": False, "status": "PENDING", "error": "Transaction pending block confirmation."}), 404
        return jsonify({"success": False, "error": err_msg}), 500


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    """Returns persistent list of past transactions."""
    try:
        txs = history.load_history()
        return jsonify({"success": True, "transactions": txs, "total": len(txs)})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"\n=======================================================")
    print(f"  GENESIS QUANTUM - WEB3 WALLET BACKEND SERVING ON 5000")
    print(f"  Access Dashboard at: http://127.0.0.1:{port}")
    print(f"=======================================================\n")
    app.run(host="0.0.0.0", port=port, debug=True)
