"""Local launcher. Never uses the hosted database or calls an AI provider."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:3000"
API = "http://127.0.0.1:8000"


def local_env(live):
    env = dict(
        os.environ,
        DEMO="0" if live else "1",
        PULSE_DB_MODE="local",
        DATA_DIR="data/monitor" if live else "data/practice",
        NEXT_TELEMETRY_DISABLED="1",
        API_ORIGIN=API,
        SITE_URL=BASE,
    )
    for key in list(env):
        if key.startswith(("AI_", "SUPABASE_", "PGPASSWORD")) or key in (
            "DATABASE_URL",
            "ADMIN_TOKEN",
        ):
            del env[key]
    return env


def check_ports():
    for port in (3000, 8000):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                sys.exit(f"Port {port} is busy. Close the other server and try again.")


def build(env):
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm or not shutil.which("node"):
        sys.exit("Install Node.js 24 including npm first.")
    web = Path("web")
    lock = hashlib.sha256((web / "package-lock.json").read_bytes()).hexdigest()
    stamp = web / "node_modules" / ".pulse-lock"
    if (
        not stamp.exists()
        or stamp.read_text() != lock
        or not (web / "node_modules/next/dist/bin/next").is_file()
    ):
        subprocess.run(
            [npm, "ci", "--no-audit", "--no-fund"], cwd=web, env=env, check=True
        )
        stamp.write_text(lock)
    subprocess.run([npm, "run", "build"], cwd=web, env=env, check=True)


def wait_for_site(children, live):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(80):
        if any(p.poll() is not None for p in children):
            sys.exit("One of the servers stopped. Check the messages above.")
        try:
            with opener.open(BASE + "/api/catalog", timeout=2) as r:
                if json.load(r)["demo"] != (not live):
                    sys.exit("Unexpected data mode. Close any other local server.")
            return
        except (OSError, ValueError, KeyError):
            time.sleep(0.5)
    sys.exit("Server startup timed out.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        action="store_true",
        help="Poll official notice boards into local SQLite",
    )
    parser.add_argument(
        "--open", action="store_true", help="Open the local site in your browser"
    )
    args = parser.parse_args()
    os.chdir(ROOT)
    check_ports()
    env = local_env(args.live)
    build(env)
    subprocess.run(
        [sys.executable, "db.py" if args.live else "demo.py"], env=env, check=True
    )
    token = secrets.token_urlsafe(36)
    children = []
    try:
        children.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "api:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                env=dict(env, ADMIN_TOKEN=token),
            )
        )
        children.append(
            subprocess.Popen(
                [
                    shutil.which("node"),
                    "node_modules/next/dist/bin/next",
                    "start",
                    "-H",
                    "127.0.0.1",
                    "-p",
                    "3000",
                ],
                cwd="web",
                env=env,
            )
        )
        wait_for_site(children, args.live)
        if args.live:
            if not all(shutil.which(b) for b in ("pdftoppm", "tesseract")):
                print(
                    "OCR tools missing. Text PDFs still work. Scans will need Poppler and Tesseract before retry."
                )
            children.append(
                subprocess.Popen([sys.executable, "-u", "worker.py"], env=env)
            )
        print(
            "Local monitoring - check the review queue before publishing."
            if args.live
            else "Practice mode - sample notices only.",
            flush=True,
        )
        print(
            f"Home {BASE}\nReview desk {BASE}/admin\nTemporary reviewer token {token}\nKeep this window open. Press Ctrl+C to stop.",
            flush=True,
        )
        if args.open:
            webbrowser.open(BASE + ("/admin" if args.live else ""))
        while all(p.poll() is None for p in children):
            time.sleep(1)
        sys.exit("A service exited. Restart the launcher.")
    except KeyboardInterrupt:
        print("Stopping local services.")
    finally:
        for p in reversed(children):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()


if __name__ == "__main__":
    main()
