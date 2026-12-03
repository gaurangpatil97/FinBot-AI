"""Local development launcher for FinBot (stdlib only)."""

from __future__ import annotations

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"

BACKEND_PORT = 8000
FRONTEND_PORT = 3000
READY_TIMEOUT_SECS = 90

# ANSI color codes
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[36m"
MAGENTA = "\033[35m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"

_print_lock = threading.Lock()


def enable_windows_ansi() -> None:
    """Enable ANSI escape processing in Windows console."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        pass


def log_line(prefix: str, color: str, text: str) -> None:
    """Thread-safe prefixed console output."""
    with _print_lock:
        print(f"{color}[{prefix}]{RESET} {text}", flush=True)


def is_port_in_use(port: int) -> bool:
    """Check if a TCP port is currently accepting connections on localhost."""
    for host in ("127.0.0.1", "::1"):
        family = socket.AF_INET6 if ":" in host else socket.AF_INET
        try:
            with socket.socket(family, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.5)
                if sock.connect_ex((host, port)) == 0:
                    return True
        except OSError:
            continue
    return False


def choose_backend_command() -> list[str]:
    """Build backend uvicorn command using the current interpreter (never --reload)."""
    return [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(BACKEND_PORT)]


def start_monitoring() -> None:
    """Start monitoring containers via docker compose if Docker is available."""
    if not shutil.which("docker"):
        log_line("monitoring", YELLOW, "Docker is not installed or not on PATH; continuing without monitoring.")
        return

    cmd = ["docker", "compose", "up", "-d", "prometheus", "grafana", "loki", "promtail"]
    log_line("monitoring", YELLOW, "Starting prometheus, grafana, loki, promtail...")
    try:
        res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    except Exception as exc:
        log_line("monitoring", YELLOW, f"Failed to run docker compose ({exc}); continuing without monitoring.")
        return

    if res.returncode != 0:
        detail = (res.stderr or res.stdout or "").strip()
        log_line(
            "monitoring",
            YELLOW,
            f"Docker is not running or compose failed (exit {res.returncode}). Continuing without monitoring.\n{detail}",
        )
    else:
        log_line("monitoring", GREEN, "Monitoring stack started.")


def stream_output(name: str, color: str, proc: subprocess.Popen[str]) -> None:
    """Read lines from a process stdout and print with prefix."""
    assert proc.stdout is not None
    try:
        for line in iter(proc.stdout.readline, ""):
            if not line:
                break
            log_line(name, color, line.rstrip("\r\n"))
    except Exception:
        pass


def poll_ready(name: str, url: str, color: str, proc: subprocess.Popen[str], stop_event: threading.Event) -> None:
    """Poll service URL until it responds or times out."""
    deadline = time.monotonic() + READY_TIMEOUT_SECS
    while not stop_event.is_set():
        if proc.poll() is not None:
            return
        try:
            with urllib.request.urlopen(url, timeout=2):
                log_line(name, color, f"{BOLD}{GREEN}{name} ready{RESET} -> {url}")
                return
        except urllib.error.HTTPError:
            # Server responded with an HTTP status code, so it is up.
            log_line(name, color, f"{BOLD}{GREEN}{name} ready{RESET} -> {url}")
            return
        except Exception:
            pass

        if time.monotonic() >= deadline:
            log_line(name, RED, f"Timed out after {READY_TIMEOUT_SECS}s waiting for {url}")
            return
        stop_event.wait(1.0)


def stop_process_tree(name: str, proc: subprocess.Popen[str]) -> None:
    """Terminate a subprocess and all of its children."""
    if proc.poll() is not None:
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=5)
        except Exception:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                proc.kill()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FinBot local development launcher")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Start backend and frontend")
    group.add_argument("--backend", action="store_true", help="Start backend only")
    group.add_argument("--frontend", action="store_true", help="Start frontend only")
    parser.add_argument("--monitoring", action="store_true", help="Also start prometheus, grafana, loki, promtail")
    return parser.parse_args()


def _raise_keyboard_interrupt(signum: int, frame: object) -> None:
    raise KeyboardInterrupt()


def main() -> int:
    enable_windows_ansi()
    signal.signal(signal.SIGTERM, _raise_keyboard_interrupt)
    if sys.platform == "win32" and hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, _raise_keyboard_interrupt)
    args = parse_args()

    log_line("launcher", CYAN, f"Python interpreter: {sys.executable}")
    project_venv = Path(os.path.normcase(os.path.abspath(ROOT / ".venv")))
    current_py = Path(os.path.normcase(os.path.abspath(sys.executable)))
    if not current_py.is_relative_to(project_venv):
        log_line("launcher", YELLOW, "Not running from the project .venv")

    run_backend = args.all or args.backend
    run_frontend = args.all or args.frontend

    # Pre-checks: ports
    if run_backend and is_port_in_use(BACKEND_PORT):
        log_line("launcher", RED, f"Port {BACKEND_PORT} is already in use. Stop the existing process and retry.")
        return 1
    if run_frontend and is_port_in_use(FRONTEND_PORT):
        log_line("launcher", RED, f"Port {FRONTEND_PORT} is already in use. Stop the existing process and retry.")
        return 1

    # Pre-check: frontend dependencies
    if run_frontend and not (FRONTEND_DIR / "node_modules").exists():
        log_line(
            "launcher",
            RED,
            f"Missing {FRONTEND_DIR / 'node_modules'}. Please run `npm install` inside frontend/ first.",
        )
        return 1

    # Backend command
    backend_cmd: list[str] = choose_backend_command() if run_backend else []

    if args.monitoring:
        start_monitoring()

    processes: list[tuple[str, str, subprocess.Popen[str]]] = []
    stop_event = threading.Event()

    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    popen_extra = {"creationflags": creationflags} if sys.platform == "win32" else {"start_new_session": True}

    try:
        if run_backend:
            log_line("launcher", CYAN, f"Starting backend: {' '.join(backend_cmd)}")
            backend_env = os.environ.copy()
            backend_env["PYTHONUNBUFFERED"] = "1"
            b_proc = subprocess.Popen(
                backend_cmd,
                cwd=str(BACKEND_DIR),
                env=backend_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                encoding="utf-8",
                errors="replace",
                **popen_extra,
            )
            processes.append(("backend", CYAN, b_proc))
            threading.Thread(target=stream_output, args=("backend", CYAN, b_proc), daemon=True).start()
            threading.Thread(
                target=poll_ready,
                args=("backend", f"http://localhost:{BACKEND_PORT}/", CYAN, b_proc, stop_event),
                daemon=True,
            ).start()

        if run_frontend:
            npm_bin = "npm.cmd" if sys.platform == "win32" else "npm"
            frontend_cmd = [npm_bin, "run", "dev"]
            log_line("launcher", MAGENTA, f"Starting frontend: {' '.join(frontend_cmd)}")
            f_proc = subprocess.Popen(
                frontend_cmd,
                cwd=str(FRONTEND_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                encoding="utf-8",
                errors="replace",
                **popen_extra,
            )
            processes.append(("frontend", MAGENTA, f_proc))
            threading.Thread(target=stream_output, args=("frontend", MAGENTA, f_proc), daemon=True).start()
            threading.Thread(
                target=poll_ready,
                args=("frontend", f"http://localhost:{FRONTEND_PORT}/", MAGENTA, f_proc, stop_event),
                daemon=True,
            ).start()

        # Monitor running processes
        while True:
            for name, color, proc in processes:
                rc = proc.poll()
                if rc is not None:
                    log_line("launcher", RED, f"{name} exited unexpectedly with code {rc}. Stopping remaining services...")
                    stop_event.set()
                    for other_name, _, other_proc in processes:
                        if other_proc is not proc:
                            stop_process_tree(other_name, other_proc)
                    return rc if rc != 0 else 1
            time.sleep(0.2)

    except KeyboardInterrupt:
        log_line("launcher", YELLOW, "Ctrl+C received. Stopping all services...")
        stop_event.set()
        for name, _, proc in processes:
            stop_process_tree(name, proc)
        log_line("launcher", GREEN, "All services stopped.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
