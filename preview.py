"""Practice, local monitoring or explicitly selected managed review."""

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


def managed_env(env, uri):
    from psycopg.conninfo import conninfo_to_dict
    import re

    try:
        opts = conninfo_to_dict(uri)
        host = opts.get("host", "")
        user = opts.get("user", "")
        if (
            not re.fullmatch(
                r"(db\.[a-z0-9]{20}\.supabase\.co|[a-z0-9-]+\.pooler\.supabase\.com)",
                host,
            )
            or not re.fullmatch(r"pulse_worker(\.[a-z0-9]{20})?", user)
            or opts.get("port", "5432") != "5432"
            or not opts.get("password")
            or opts.get("dbname") != "postgres"
            or opts.get("sslmode") != "verify-full"
            or set(opts)
            - {"user", "password", "host", "port", "dbname", "sslmode", "sslrootcert"}
        ):
            raise ValueError()
    except Exception:
        raise SystemExit(
            "Use the restricted pulse_worker session URL with verified TLS. See DEPLOYMENT.md."
        ) from None
    return dict(
        env,
        PULSE_DB_MODE="managed",
        DATABASE_URL=uri,
        DATA_DIR="data/managed",
        DEMO="0",
        PGCONNECT_TIMEOUT="12",
    )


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
    parser.add_argument(
        "--managed",
        action="store_true",
        help="Process the private Supabase queue with a restricted runtime login",
    )
    parser.add_argument(
        "--local-model", help="Optional model already running at 127.0.0.1:11434"
    )
    args = parser.parse_args()
    if args.managed and args.live:
        parser.error("Choose one monitoring mode")
    if args.managed:
        args.live = True
    if args.local_model and not args.live:
        parser.error("Practice mode does not use a model")
    os.chdir(ROOT)
    check_ports()
    env = local_env(args.live)
    build(env)
    backend = env
    if args.managed:
        import getpass

        backend = managed_env(
            env, getpass.getpass("Private pulse_worker session URL (hidden): ").strip()
        )
    worker_env = backend
    if args.local_model:
        worker_env = dict(
            backend,
            AI_URL="http://127.0.0.1:11434/v1/chat/completions",
            AI_KEY="local",
            AI_MODEL=args.local_model,
            AI_DAY="40",
            AI_MONTH="500",
        )
    subprocess.run(
        [sys.executable, "db.py" if args.live else "demo.py"], env=backend, check=True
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
                env=dict(backend, ADMIN_TOKEN=token),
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
                subprocess.Popen([sys.executable, "-u", "worker.py"], env=worker_env)
            )
        print(
            "Processing cloud jobs locally."
            if args.managed
            else "Local monitoring - check the review queue before publishing."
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
