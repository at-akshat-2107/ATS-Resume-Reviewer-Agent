"""
ATS Resume Agent — Single-command launcher
==========================================
Run once from the project root:

    python run.py

What happens automatically:
  [1/6] System check   — Python 3.10+, Node 18+, npm
  [2/6] Backend venv   — create if missing
  [3/6] Pip deps       — install / verify all packages from requirements.txt
  [4/6] .env / API key — create if missing, prompt for GROQ_API_KEY
  [5/6] npm install    — only on first run
  [6/6] Launch         — backend + frontend in one terminal, live log stream

Press Ctrl+C to stop everything cleanly.
"""

# ── std-lib only (no third-party imports at module level) ─────────────────────
import json
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path

# ══════════════════════════════════════════════════════════════════════════════
# PATHS
# ══════════════════════════════════════════════════════════════════════════════

ROOT        = Path(__file__).resolve().parent
BACKEND     = ROOT / "backend"
FRONTEND    = ROOT / "frontend"
PORTS_FILE  = ROOT / ".ports.json"
ENV_FILE    = BACKEND / ".env"
ENV_EXAMPLE = BACKEND / ".env.example"
VENV        = BACKEND / "venv"
REQS        = BACKEND / "requirements.txt"
NODE_MODS   = FRONTEND / "node_modules"

BACKEND_PORT_PREF  = 8000
FRONTEND_PORT_PREF = 5173
PORT_SCAN_RANGE    = 30

IS_WIN = platform.system() == "Windows"

# ══════════════════════════════════════════════════════════════════════════════
# LOGGING
# ══════════════════════════════════════════════════════════════════════════════

def _enable_win_ansi():
    if IS_WIN:
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleMode(
                ctypes.windll.kernel32.GetStdHandle(-11), 7
            )
        except Exception:
            pass

_enable_win_ansi()

# colours
R  = "\033[0m"
B  = "\033[1m"         # bold
RD = "\033[91m"        # red
GR = "\033[92m"        # green
YL = "\033[93m"        # yellow
BL = "\033[94m"        # blue
MG = "\033[95m"        # magenta
CY = "\033[96m"        # cyan
GY = "\033[90m"        # grey

_LOG_LOCK = threading.Lock()

def _ts() -> str:
    return datetime.now().strftime("%H:%M:%S")

def _print(level_tag: str, color: str, msg: str):
    with _LOG_LOCK:
        print(f"{GY}{_ts()}{R}  {color}{B}{level_tag}{R}  {msg}")

def log_info(msg: str):   _print("INFO   ", CY,  msg)
def log_ok(msg: str):     _print("OK     ", GR,  msg)
def log_warn(msg: str):   _print("WARN   ", YL,  msg)
def log_error(msg: str):  _print("ERROR  ", RD,  msg)
def log_step(msg: str):   _print("STEP   ", BL,  msg)
def log_debug(msg: str):  _print("DEBUG  ", GY,  msg)

def log_stream(prefix: str, color: str, line: str):
    """Used for live output from backend/frontend subprocesses."""
    with _LOG_LOCK:
        print(f"{GY}{_ts()}{R}  {color}{B}[{prefix}]{R}  {line}")

def die(msg: str):
    log_error(msg)
    sys.exit(1)

def banner():
    w = 54
    print()
    print(f"{BL}{B}{'═' * w}{R}")
    print(f"{BL}{B}  {'ATS Resume Agent  —  Full Stack Launcher':^{w-4}}{R}")
    print(f"{BL}{B}  {'python run.py':^{w-4}}{R}")
    print(f"{BL}{B}{'═' * w}{R}")
    print()

def section(n: int, total: int, title: str):
    print()
    print(f"{MG}{B}[{n}/{total}]  {title}{R}")
    print(f"{GY}{'─' * 54}{R}")

def ready_banner(fe_port: int, be_port: int):
    print()
    print(f"{GR}{B}{'═' * 54}{R}")
    print(f"{GR}{B}  App         →  http://localhost:{fe_port}{R}")
    print(f"{CY}{B}  API Docs    →  http://localhost:{be_port}/docs{R}")
    print(f"{YL}{B}  Press Ctrl+C to stop both services{R}")
    print(f"{GR}{B}{'═' * 54}{R}")
    print()


# ══════════════════════════════════════════════════════════════════════════════
# PORT UTILITIES
# ══════════════════════════════════════════════════════════════════════════════

def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.1)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            return False          # something is already listening
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        opt = socket.SO_EXCLUSIVEADDRUSE if IS_WIN else socket.SO_REUSEADDR
        s.setsockopt(socket.SOL_SOCKET, opt, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def find_free_port(start: int, label: str) -> int:
    for port in range(start, start + PORT_SCAN_RANGE):
        if _port_free(port):
            if port != start:
                log_warn(f"{label}: port {start} busy → using {port}")
            return port
    die(f"{label}: no free port in {start}–{start + PORT_SCAN_RANGE - 1}. "
        "Close some applications and retry.")


def write_ports(be: int, fe: int):
    PORTS_FILE.write_text(json.dumps({"backend": be, "frontend": fe}, indent=2))
    log_debug(f".ports.json → backend={be}, frontend={fe}")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — SYSTEM REQUIREMENTS
# ══════════════════════════════════════════════════════════════════════════════

def check_python():
    v = sys.version_info
    if v < (3, 10):
        die(f"Python 3.10+ required — you have {v.major}.{v.minor}.{v.micro}. "
            "Download from https://www.python.org/downloads/")
    log_ok(f"Python {v.major}.{v.minor}.{v.micro}")


def check_node():
    if not shutil.which("node"):
        die("Node.js not found. Install v18+ from https://nodejs.org")
    r = subprocess.run(["node", "--version"], capture_output=True, text=True)
    ver = r.stdout.strip()
    try:
        major = int(ver.lstrip("v").split(".")[0])
        if major < 18:
            log_warn(f"Node.js {ver} detected — v18+ recommended")
        else:
            log_ok(f"Node.js {ver}")
    except ValueError:
        log_ok(f"Node.js {ver}")


def check_npm():
    if not shutil.which("npm") and not shutil.which("npm.cmd"):
        die("npm not found. Reinstall Node.js from https://nodejs.org")
    r = subprocess.run(
        ["npm.cmd" if IS_WIN else "npm", "--version"],
        capture_output=True, text=True,
    )
    log_ok(f"npm {r.stdout.strip()}")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — VIRTUAL ENVIRONMENT
# ══════════════════════════════════════════════════════════════════════════════

def _venv_py()  -> Path:
    return VENV / ("Scripts/python.exe" if IS_WIN else "bin/python")

def _venv_pip() -> Path:
    return VENV / ("Scripts/pip.exe"    if IS_WIN else "bin/pip")


def ensure_venv():
    if _venv_py().exists():
        log_ok("Virtual environment already exists")
        return
    log_info("Creating Python virtual environment…")
    subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    log_ok("Virtual environment created")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — PIP DEPENDENCIES
# ══════════════════════════════════════════════════════════════════════════════

# Key packages to probe — if all present, skip full pip install
_PROBE_PACKAGES = ["uvicorn", "fastapi", "groq", "pdfplumber", "fitz", "python_dotenv"]

def _all_deps_installed() -> bool:
    probe = ";".join(f"import {p}" for p in _PROBE_PACKAGES)
    r = subprocess.run(
        [str(_venv_py()), "-c", probe],
        capture_output=True,
    )
    return r.returncode == 0


def _count_requirements() -> int:
    if not REQS.exists():
        return 0
    return sum(
        1 for line in REQS.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    )


def ensure_pip_deps():
    total = _count_requirements()
    log_info(f"Checking {total} backend dependencies…")

    if _all_deps_installed():
        log_ok("All backend packages already installed")
        return

    log_info("Installing missing packages (first run may take 1–3 min)…")
    log_debug(f"pip install -r {REQS.name}")

    proc = subprocess.Popen(
        [str(_venv_pip()), "install", "-r", str(REQS), "--no-warn-script-location"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    installed, already = 0, 0
    for raw in iter(proc.stdout.readline, ""):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Successfully installed"):
            pkgs = line.replace("Successfully installed", "").strip().split()
            installed += len(pkgs)
            log_ok(f"Installed: {', '.join(pkgs)}")
        elif "already satisfied" in line:
            already += 1
        elif line.startswith("Collecting"):
            pkg = line.replace("Collecting", "").strip().split()[0]
            log_info(f"Downloading {pkg}…")
        elif line.lower().startswith("error") or "error:" in line.lower():
            log_warn(f"pip: {line}")

    proc.wait()
    if proc.returncode != 0:
        die("pip install failed — check requirements.txt and your internet connection.")

    summary = f"{installed} package(s) installed"
    if already:
        summary += f", {already} already up-to-date"
    log_ok(summary)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — .ENV / GROQ API KEY
# ══════════════════════════════════════════════════════════════════════════════

def ensure_env():
    if not ENV_FILE.exists():
        if ENV_EXAMPLE.exists():
            shutil.copy(ENV_EXAMPLE, ENV_FILE)
            log_info(".env created from .env.example")
        else:
            ENV_FILE.write_text(
                "GROQ_API_KEY=\n"
                "LLM_MODEL=llama-3.3-70b-versatile\n"
                "LLM_TEMPERATURE=0.3\n"
                "LLM_MAX_TOKENS=4096\n"
                "API_HOST=0.0.0.0\n"
                "CORS_ORIGINS=http://localhost:5173\n"
            )
            log_info(".env created with defaults")

    text = ENV_FILE.read_text(encoding="utf-8")
    has_key = any(
        ln.startswith("GROQ_API_KEY=") and len(ln.split("=", 1)[1].strip()) > 10
        for ln in text.splitlines()
    )

    if has_key:
        log_ok("GROQ_API_KEY is configured")
        return

    # Prompt user
    print()
    log_warn("GROQ_API_KEY is missing or empty in backend/.env")
    print(f"  {YL}Get a free key at: https://console.groq.com{R}")
    print()
    try:
        key = input(f"  {B}Paste your Groq API key (Enter to skip for now): {R}").strip()
    except (EOFError, KeyboardInterrupt):
        key = ""

    if key:
        lines = text.splitlines()
        new_lines, replaced = [], False
        for ln in lines:
            if ln.startswith("GROQ_API_KEY="):
                new_lines.append(f"GROQ_API_KEY={key}")
                replaced = True
            else:
                new_lines.append(ln)
        if not replaced:
            new_lines.append(f"GROQ_API_KEY={key}")
        ENV_FILE.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        log_ok("GROQ_API_KEY saved to backend/.env")
    else:
        log_warn("Skipped — LLM features will fail without a valid key")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 5 — NPM INSTALL
# ══════════════════════════════════════════════════════════════════════════════

def _npm(*args) -> list:
    return ["npm.cmd" if IS_WIN else "npm", *args]


def ensure_npm_deps():
    pkg_json = FRONTEND / "package.json"
    if not pkg_json.exists():
        die("frontend/package.json not found — is the repo intact?")

    if NODE_MODS.exists() and (NODE_MODS / "react").exists():
        log_ok("node_modules already installed")
        return

    log_info("Running npm install (first run only — may take a minute)…")
    proc = subprocess.Popen(
        _npm("install"),
        cwd=str(FRONTEND),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for raw in iter(proc.stdout.readline, ""):
        line = raw.strip()
        if line:
            log_debug(f"npm: {line}")
    proc.wait()
    if proc.returncode != 0:
        die("npm install failed — check Node.js version and internet connection.")
    log_ok("Frontend packages installed")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 6 — LAUNCH SERVICES
# ══════════════════════════════════════════════════════════════════════════════

_procs: list = []

def _stream(proc, prefix: str, color: str):
    """Continuously print labeled, timestamped lines from a subprocess."""
    def _read(stream):
        try:
            for raw in iter(stream.readline, b""):
                line = raw.decode("utf-8", errors="replace").rstrip()
                if line:
                    log_stream(prefix, color, line)
        except Exception:
            pass
    threading.Thread(target=_read, args=(proc.stdout,), daemon=True).start()
    threading.Thread(target=_read, args=(proc.stderr,), daemon=True).start()


def launch_backend(port: int) -> subprocess.Popen:
    log_info(f"Starting backend on http://localhost:{port} …")
    env = {**os.environ, "API_PORT": str(port)}
    proc = subprocess.Popen(
        [
            str(_venv_py()), "-m", "uvicorn", "app.main:app",
            "--host", "0.0.0.0",
            "--port", str(port),
            "--reload",
        ],
        cwd=str(BACKEND),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    _procs.append(proc)
    _stream(proc, "BACKEND ", BL)
    log_ok(f"Backend started  (PID {proc.pid})")
    return proc


def _wait_for_backend(port: int, timeout: int = 30):
    log_info(f"Waiting for backend to accept connections on port {port}…")
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                log_ok("Backend is accepting connections")
                return
        time.sleep(0.5)
    log_warn(f"Backend did not respond within {timeout}s — frontend will start anyway")


def launch_frontend(fe_port: int, be_port: int) -> subprocess.Popen:
    log_info(f"Starting frontend on http://localhost:{fe_port} …")
    env = {
        **os.environ,
        "FRONTEND_PORT": str(fe_port),
        "BACKEND_PORT":  str(be_port),
    }
    proc = subprocess.Popen(
        _npm("run", "dev"),
        cwd=str(FRONTEND),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    _procs.append(proc)
    _stream(proc, "FRONTEND", GR)
    log_ok(f"Frontend started (PID {proc.pid})")
    return proc


def _open_browser(fe_port: int):
    time.sleep(4)
    url = f"http://localhost:{fe_port}"
    log_info(f"Opening browser → {url}")
    webbrowser.open(url)


def shutdown(sig=None, frame=None):
    print()
    log_warn("Shutting down all services…")
    for proc in _procs:
        try:
            if IS_WIN:
                proc.send_signal(signal.CTRL_C_EVENT)
            else:
                proc.terminate()
        except Exception:
            pass
    time.sleep(1)
    for proc in _procs:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        PORTS_FILE.unlink(missing_ok=True)
    except Exception:
        pass
    log_ok("All services stopped. Goodbye.")
    sys.exit(0)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    banner()

    TOTAL = 6

    # ── [1/6] System requirements ─────────────────────────────────────────────
    section(1, TOTAL, "System Requirements")
    check_python()
    check_node()
    check_npm()

    # ── [2/6] Virtual environment ─────────────────────────────────────────────
    section(2, TOTAL, "Python Virtual Environment")
    ensure_venv()

    # ── [3/6] Backend pip deps ────────────────────────────────────────────────
    section(3, TOTAL, "Backend Dependencies  (pip)")
    ensure_pip_deps()

    # ── [4/6] .env / API key ──────────────────────────────────────────────────
    section(4, TOTAL, "Environment Config  (.env)")
    ensure_env()

    # ── [5/6] Frontend npm deps ───────────────────────────────────────────────
    section(5, TOTAL, "Frontend Dependencies  (npm)")
    ensure_npm_deps()

    # ── [6/6] Launch services ─────────────────────────────────────────────────
    section(6, TOTAL, "Launching Services")

    if PORTS_FILE.exists():
        PORTS_FILE.unlink()

    be_port = find_free_port(BACKEND_PORT_PREF,  "Backend ")
    fe_port = find_free_port(FRONTEND_PORT_PREF, "Frontend")
    log_ok(f"Backend  port → {be_port}")
    log_ok(f"Frontend port → {fe_port}")
    write_ports(be_port, fe_port)

    # Register shutdown handlers before starting processes
    signal.signal(signal.SIGINT,  shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    be_proc = launch_backend(be_port)
    _wait_for_backend(be_port)

    fe_proc = launch_frontend(fe_port, be_port)

    # Open browser in background thread (non-blocking)
    threading.Thread(target=_open_browser, args=(fe_port,), daemon=True).start()

    ready_banner(fe_port, be_port)

    # ── Keep alive: watch both processes ──────────────────────────────────────
    try:
        while True:
            b = be_proc.poll()
            f = fe_proc.poll()
            if b is not None:
                log_warn(f"Backend exited (code {b})")
                shutdown()
            if f is not None:
                log_warn(f"Frontend exited (code {f})")
                shutdown()
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown()


if __name__ == "__main__":
    main()
