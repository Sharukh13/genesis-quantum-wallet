"""
GENESIS QUANTUM - Flask Web Server & Web3 REST API Backend.
Serves the 3D Web Frontend and exposes real Web3 blockchain REST endpoints.
"""

import os
import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit
from datetime import datetime, timezone
from flask import Flask, render_template, jsonify, request
from web3 import Web3
import config
import wallet
import balance
import transaction
import wallet_utils
import history

app = Flask(__name__)
# The signing service is intended only for the local browser.
app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1", "[::1]"]


@app.before_request
def enforce_local_api():
    if not request.path.startswith("/api/"):
        return None
    origin = request.headers.get("Origin")
    if origin and origin != request.host_url.rstrip("/"):
        return jsonify(success=False, error="Cross-origin wallet requests are forbidden."), 403
    if request.method == "POST" and not request.is_json:
        return jsonify(success=False, error="Use application/json."), 415
    return None


@app.after_request
def protect_sensitive_responses(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


def parse_amount(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("Enter a valid non-negative amount.")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid non-negative amount.") from None
    if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -18:
        raise ValueError("Enter a non-negative amount with at most 18 decimals.")
    if amount >= Decimal(2) ** 256 / Decimal(10**18):
        raise ValueError("Transaction amount is too large.")
    return amount


def normalize_transaction(payload):
    if not isinstance(payload, dict):
        raise ValueError("Transaction payload must be an object.")
    result = dict(payload)
    for key in ("chainId", "nonce", "value", "gas", "gasPrice", "maxFeePerGas", "maxPriorityFeePerGas", "type"):
        if key in result:
            value = result[key]
            if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 78:
                result[key] = int(value)
            elif type(value) is not int or value < 0:
                raise ValueError("Invalid transaction numeric field: " + key)
    if result.get("chainId") != config.CHAIN_ID:
        raise ValueError("Transaction chain does not match configured network.")
    return result



def mask_rpc_url(url: str) -> str:
    """Masks sensitive parameters or API keys in an RPC URL."""
    if not url:
        return ""
    parsed = urlsplit(url)
    # Do not display credentials, query strings, or RPC URL path tokens.
    return f"{parsed.scheme}://{parsed.hostname or ''}"

@app.route("/")
def index():
    """Renders the 3D Genesis Quantum Web UI."""
    return render_template("index.html")


@app.route("/api/status", methods=["GET"])
def get_status():
    """Returns network connection status, RPC details, chain ID, and latest block number."""
    try:
        connected = config.network_connected()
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
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


@app.route("/api/connection/test", methods=["POST"])
def test_connection():
    """Performs an active RPC ping test to confirm connection status."""
    try:
        connected = config.network_connected()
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
        return jsonify({"success": False, "connected": False, "error": "RPC connection failed."}), 500


@app.route("/api/wallet", methods=["GET"])
def get_loaded_wallet():
    """Returns loaded account details securely."""
    try:
        connected = config.network_connected()
        bal_wei = str(config.w3.eth.get_balance(config.ACCOUNT_ADDRESS)) if connected else "0"
        bal_eth = float(config.w3.from_wei(int(bal_wei), "ether"))

        data = {
            "address": config.ACCOUNT_ADDRESS,
            "public_key": config.ACCOUNT_ADDRESS,
            "is_pk_hidden": True,
            "balance_eth": bal_eth,
            "balance_wei": bal_wei,
            "network": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}",
            "chain_id": config.CHAIN_ID,
            "connection_status": "Connected" if connected else "Disconnected",
            "last_updated": datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
        }
        return jsonify({"success": True, "data": data})
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


@app.route("/api/wallet/balance", methods=["GET"])
def get_wallet_balance():
    """Returns current ETH balance for loaded account with timestamp."""
    try:
        bal_wei = str(config.w3.eth.get_balance(config.ACCOUNT_ADDRESS))
        bal_eth = float(config.w3.from_wei(int(bal_wei), "ether"))
        
        return jsonify({
            "success": True,
            "address": config.ACCOUNT_ADDRESS,
            "balance_eth": bal_eth,
            "balance_wei": bal_wei,
            "last_updated": datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
        })
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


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
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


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
        bal_wei = str(config.w3.eth.get_balance(checksum_addr))
        bal_eth = float(config.w3.from_wei(int(bal_wei), "ether"))
        
        return jsonify({
            "success": True,
            "address": checksum_addr,
            "balance_eth": bal_eth,
            "balance_wei": bal_wei,
            "network": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}",
            "query_status": "Success"
        })
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


@app.route("/api/transaction/estimate-gas", methods=["POST"])
def estimate_transaction_gas():
    """Estimates gas units required for a given transaction."""
    try:
        req_data = request.get_json() or {}
        to_addr = req_data.get("to_address")
        value_eth = parse_amount(req_data.get("value_in_ether"))
        from_addr = req_data.get("from_address", config.ACCOUNT_ADDRESS)
        
        if not to_addr or not Web3.is_address(to_addr):
            return jsonify({"success": False, "error": "Valid recipient address is required."}), 400

        value_wei = config.w3.to_wei(value_eth, "ether")
        
        tx_param = {
            "from": config.w3.to_checksum_address(from_addr),
            "to": config.w3.to_checksum_address(to_addr),
            "value": value_wei
        }

        estimated_gas = config.w3.eth.estimate_gas(tx_param)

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
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


@app.route("/api/transaction/create", methods=["POST"])
def create_tx_payload():
    """Constructs real Ethereum raw transaction payload."""
    try:
        req_data = request.get_json() or {}
        to_addr = req_data.get("to_address", "").strip()
        value_eth = parse_amount(req_data.get("value_in_ether"))
        is_eip1559 = req_data.get("is_eip1559", True)
        sender_addr = config.ACCOUNT_ADDRESS
        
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
            elif isinstance(v, int):
                formatted_tx[k] = str(v)
            else:
                formatted_tx[k] = v

        return jsonify({
            "success": True,
            "transaction": formatted_tx,
            "from": sender_addr,
            "to": formatted_tx.get("to"),
            "value_eth": str(value_eth),
            "chain_id": config.CHAIN_ID
        })
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


@app.route("/api/transaction/sign", methods=["POST"])
def sign_tx():
    """Signs a transaction payload using private key."""
    try:
        req_data = request.get_json() or {}
        tx_payload = req_data.get("transaction")
        pk = config.PRIVATE_KEY
        
        if not tx_payload:
            return jsonify({"success": False, "error": "Transaction payload is required."}), 400

        signed_tx = wallet_utils.sign_transaction(normalize_transaction(tx_payload), pk)
        
        return jsonify({
            "success": True,
            "signed_hash": signed_tx.hash.hex(),
            "raw_transaction": "0x" + signed_tx.raw_transaction.hex(),
            "signing_status": "Signed Successfully"
        })
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


@app.route("/api/transaction/broadcast", methods=["POST"])
@app.route("/api/transaction/send", methods=["POST"])
def sign_and_send_tx():
    """Signs and broadcasts a transaction to the network."""
    try:
        req_data = request.get_json() or {}
        tx_payload = req_data.get("transaction")
        signed_raw_hex = req_data.get("signed_raw_transaction") or req_data.get("raw_transaction")
        pk = config.PRIVATE_KEY

        # If tx_payload is not provided, but to_address and value_in_ether are provided, create payload
        if not tx_payload and not signed_raw_hex:
            to_addr = req_data.get("to_address")
            val_eth = parse_amount(req_data.get("value_in_ether"))
            is_eip1559 = req_data.get("is_eip1559", True)

            if not to_addr or not Web3.is_address(to_addr):
                return jsonify({"success": False, "error": "Recipient address is invalid or missing."}), 400

            tx_payload = transaction.create_transaction(
                to_address=to_addr,
                value_in_ether=val_eth,
                is_eip1559=is_eip1559
            )

        if not tx_payload:
            return jsonify(success=False, error="Transaction payload is required for broadcast."), 400
        tx_payload = normalize_transaction(tx_payload)
        signed_tx = wallet_utils.sign_transaction(tx_payload, pk)
        expected_raw = "0x" + signed_tx.raw_transaction.hex()
        if signed_raw_hex and signed_raw_hex.lower() != expected_raw.lower():
            return jsonify(success=False, error="Signed transaction does not match the confirmed payload."), 400
        tx_hash_hex = wallet_utils.send_transaction(signed_tx)
        signed_hash = signed_tx.hash.hex()

        to_recipient = tx_payload.get("to") if tx_payload else req_data.get("to_address", "Unknown")
        val_wei = tx_payload.get("value", 0) if tx_payload else 0
        val_eth = float(config.w3.from_wei(val_wei, "ether"))

        # Record in persistent history
        history_saved = True
        try:
            history.save_transaction({
            "tx_hash": tx_hash_hex,
            "from": config.ACCOUNT_ADDRESS,
            "to": to_recipient,
            "amount_eth": val_eth,
            "status": "PENDING",
            "block_number": "Pending",
            "network": "Sepolia Testnet" if config.CHAIN_ID == 11155111 else f"Chain #{config.CHAIN_ID}"
            })
        except (OSError, ValueError):
            history_saved = False
            app.logger.warning("Transaction broadcast but local history could not be saved.")

        return jsonify({
            "success": True,
            "tx_hash": tx_hash_hex,
            "signed_hash": signed_hash,
            "sender": config.ACCOUNT_ADDRESS,
            "receiver": to_recipient,
            "amount": val_eth,
            "status": "Broadcasted Success",
            "history_saved": history_saved
        })
    except Exception as e:
        err_msg = str(e)
        if isinstance(e, ValueError):
            return jsonify(success=False, error="Invalid transaction input or network."), 400
        if "insufficient funds" in err_msg.lower():
            err_msg = "Insufficient balance in account to cover transfer amount + gas fee."
        elif "nonce too low" in err_msg.lower():
            err_msg = "Transaction nonce too low. Please retry to sync account nonce."
        return jsonify({"success": False, "error": err_msg if err_msg.startswith(("Insufficient balance", "Transaction nonce")) else "Wallet operation failed; check RPC connectivity."}), 500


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

        if not re.fullmatch(r"0x[0-9a-fA-F]{64}", tx_hash):
            return jsonify(success=False, error="Invalid transaction hash."), 400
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
            "status": status_str,
            "block_number": receipt.get("blockNumber")
        })

        return jsonify({"success": True, "receipt": formatted})
    except TimeoutError:
        return jsonify(success=False, status="PENDING", error="Transaction pending block confirmation."), 404
    except Exception as e:
        err_msg = str(e)
        if "not found" in err_msg.lower():
            return jsonify({"success": False, "status": "PENDING", "error": "Transaction pending block confirmation."}), 404
        return jsonify({"success": False, "error": err_msg if err_msg.startswith(("Insufficient balance", "Transaction nonce")) else "Wallet operation failed; check RPC connectivity."}), 500


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    """Returns persistent list of past transactions."""
    try:
        txs = history.load_history()
        return jsonify({"success": True, "transactions": txs, "total": len(txs)})
    except ValueError:
        return jsonify(success=False, error="Invalid request or configuration."), 400
    except Exception:
        return jsonify(success=False, error="Wallet operation failed; check local configuration and RPC connectivity."), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"\n=======================================================")
    print(f"  GENESIS QUANTUM - WEB3 WALLET BACKEND SERVING ON 5000")
    print(f"  Access Dashboard at: http://127.0.0.1:{port}")
    print(f"=======================================================\n")
    app.run(host="127.0.0.1", port=port, debug=False)
