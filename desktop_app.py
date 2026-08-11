"""Desktop app wrapper around the Streamlit dashboard.

Starts the Streamlit dashboard as a background subprocess bound to
localhost, waits for it to come up, then opens it in a native desktop
window (via pywebview) instead of a browser tab. Closing the window stops
the Streamlit server.

Usage:
    python desktop_app.py
    (or double-click run_desktop_app.bat on Windows)
"""
from __future__ import annotations

import socket
import subprocess
import sys
import time
from pathlib import Path

import webview

ROOT = Path(__file__).resolve().parent
DASHBOARD_SCRIPT = ROOT / "src" / "dashboard" / "streamlit_app.py"
HOST = "127.0.0.1"
PORT = 8765
STARTUP_TIMEOUT_SECONDS = 30.0


def port_is_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def wait_for_server(host: str, port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if port_is_open(host, port):
            return True
        time.sleep(0.3)
    return False


def main() -> int:
    process = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", str(DASHBOARD_SCRIPT),
            "--server.port", str(PORT),
            "--server.address", HOST,
            "--server.headless", "true",
            "--browser.gatherUsageStats", "false",
        ],
        cwd=ROOT,
    )
    try:
        if not wait_for_server(HOST, PORT, STARTUP_TIMEOUT_SECONDS):
            print(
                f"Streamlit server did not start within {STARTUP_TIMEOUT_SECONDS:.0f}s.",
                file=sys.stderr,
            )
            return 1
        webview.create_window(
            "Fanpage Pulse", f"http://{HOST}:{PORT}", width=1440, height=900, min_size=(1000, 700)
        )
        webview.start()
        return 0
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
