"""Start the offline Windows demo with an isolated, locked Python environment."""
import argparse
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import threading
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
READY_MESSAGE = "NETSAVIOUR X"


def prepare():
    if os.name != "nt" or sys.version_info[:2] != (3, 12) or struct.calcsize("P") != 8:
        raise RuntimeError("The offline kit uses 64-bit Python 3.12 on Windows. See README.md for the cross-platform setup.")
    env_dir = ROOT / ".venv"
    python = env_dir / "Scripts" / "python.exe"
    if not python.exists():
        print("Creating local Python environment...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(env_dir)], check=True)
    print("Checking locally bundled dependencies...", flush=True)
    subprocess.run([str(python), "-m", "pip", "--isolated", "--disable-pip-version-check", "install",
                    "--no-index", "--require-hashes", "--only-binary=:all:", "--find-links",
                    str(ROOT / "vendor" / "windows-py312"), "-r", str(ROOT / "vendor" / "windows-lock.txt")],
                   cwd=ROOT, check=True)
    return python


def serve(port, show_browser):
    import uvicorn

    url = f"http://127.0.0.1:{port}"
    server = uvicorn.Server(uvicorn.Config("backend.main:app", host="127.0.0.1", port=port))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(f"Port {port} is unavailable. Close the previous instance or run python launcher.py --port 8766.") from exc
        if show_browser:
            def open_when_ready():
                while not server.started and not server.should_exit:
                    time.sleep(0.1)
                if server.started:
                    webbrowser.open(url)
            threading.Thread(target=open_when_ready, daemon=True).start()
        print(f"{READY_MESSAGE}   {url}   |   Ctrl+C to stop", flush=True)
        server.run(sockets=[sock])
    return 0 if server.started else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    os.chdir(ROOT)
    if args.serve:
        return serve(args.port, not args.no_browser)
    python = prepare()
    if args.prepare_only:
        return 0
    return subprocess.call([str(python), str(Path(__file__).resolve()), "--serve", *sys.argv[1:]])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Startup failed. {exc}", file=sys.stderr)
        sys.exit(1)
