"""
GENESIS QUANTUM 3D Web Application Launcher.
Ensures dependencies are present and starts the Flask web app on http://127.0.0.1:5000.
"""

import sys
import subprocess
import os

def ensure_dependencies():
    """Checks and installs missing requirements."""
    required = ["flask", "flask_cors", "web3", "eth_account", "dotenv"]
    missing = []
    
    for pkg in required:
        try:
            if pkg == "dotenv":
                import dotenv
            elif pkg == "flask_cors":
                import flask_cors
            elif pkg == "eth_account":
                import eth_account
            else:
                __import__(pkg)
        except ImportError:
            missing.append(pkg)
            
    if missing:
        print(f"Installing missing dependencies: {missing}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def main():
    print("\n" + "=" * 65)
    print("      GENESIS QUANTUM - 3D ETHEREUM WEB APPLICATION")
    print("=" * 65)
    
    ensure_dependencies()
    
    from app import app
    port = int(os.getenv("PORT", 5000))
    
    print(f"\n[SUCCESS] Server starting!")
    print(f"  Access 3D Quantum UI at: http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop.\n")
    
    app.run(host="0.0.0.0", port=port, debug=False)

if __name__ == "__main__":
    main()
