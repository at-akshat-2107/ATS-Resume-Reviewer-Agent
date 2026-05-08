"""
Smart backend runner.
Finds the first available port starting from the preferred port,
writes it to a shared .ports file so the frontend proxy can pick it up,
then starts uvicorn.
"""
import socket
import sys
import os
import json
import subprocess
from pathlib import Path

ROOT_DIR   = Path(__file__).resolve().parent.parent   # project root
PORTS_FILE = ROOT_DIR / ".ports.json"                 # shared port manifest

PREFERRED_BACKEND_PORT = 8000
SCAN_RANGE             = 20   # try up to 20 ports


def is_port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def find_free_port(start: int, scan: int = SCAN_RANGE) -> int:
    for port in range(start, start + scan):
        if is_port_free(port):
            return port
    raise RuntimeError(
        f"No free port found in range {start}–{start + scan - 1}. "
        "Close some applications and try again."
    )


def write_ports_file(backend_port: int) -> None:
    """Write the chosen ports to a JSON file the frontend vite.config.js reads."""
    existing = {}
    if PORTS_FILE.exists():
        try:
            existing = json.loads(PORTS_FILE.read_text())
        except Exception:
            pass

    existing["backend"] = backend_port
    PORTS_FILE.write_text(json.dumps(existing, indent=2))
    print(f"[run.py] Ports manifest written → {PORTS_FILE}")


def main():
    # ── Resolve backend port ──────────────────────────────────────────────
    preferred = int(os.getenv("API_PORT", PREFERRED_BACKEND_PORT))

    if is_port_free(preferred):
        port = preferred
        print(f"[run.py] Port {port} is free — using it.")
    else:
        print(f"[run.py] Port {preferred} is busy — scanning for next available…")
        port = find_free_port(preferred + 1)
        print(f"[run.py] Found free port: {port}")

    write_ports_file(port)

    # ── Print banner ──────────────────────────────────────────────────────
    print()
    print("=" * 52)
    print("  ATS Resume Agent — Backend")
    print(f"  API:  http://localhost:{port}")
    print(f"  Docs: http://localhost:{port}/docs")
    print("=" * 52)
    print()

    # ── Start uvicorn ─────────────────────────────────────────────────────
    os.environ["API_PORT"] = str(port)   # expose to settings.py

    try:
        import uvicorn
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=port,
            reload=True,
            reload_dirs=["app", "config"],
        )
    except ImportError:
        # Fallback: subprocess call
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "app.main:app",
             "--host", "0.0.0.0", "--port", str(port), "--reload"],
            check=True,
        )


if __name__ == "__main__":
    main()
