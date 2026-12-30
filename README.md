# Genesis Quantum Wallet

A locally hosted Ethereum wallet prototype for educational use, using Flask and Web3.py. The default network is **Sepolia testnet**. This is not a production or internet-facing wallet.

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env locally using a disposable Sepolia-only wallet key.
python run_app.py
```

Open http://127.0.0.1:5000. For the terminal workflow, use `python main.py`.

## Features

- Generate a new Ethereum account and optionally sign an initialization message.
- Check the configured account or another address's balance.
- Estimate gas and prepare legacy or EIP-1559 transactions.
- Sign locally, review the payload, and broadcast to the configured chain.
- Check receipts and update local transaction history.

## Safety

- Use a dedicated testnet-only key and never commit it. New generated keys are displayed once; save them securely if needed.
- The configured signing key is never returned by the web API. The app binds to loopback only, rejects foreign origins, and does not enable CORS.
- Do not expose this server to the LAN or public internet, or use it with mainnet funds. It is a prototype, not an audited wallet.
- `history.json` contains local transaction records; do not commit new private activity. Existing Git history is not rewritten.
- RPC endpoints must belong to the configured chain; a failed RPC can prevent balance and transaction operations.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The tests use ephemeral keys and mocked connectivity. They do not send transactions.
