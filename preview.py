"""Local practice mode, no external feeds, no secrets required."""

import os, sys, shutil, subprocess, secrets, time
from pathlib import Path

os.chdir(Path(__file__).parent)
env = dict(
    os.environ,
    DEMO="1",
    PULSE_DB_MODE="local",
    DATA_DIR="data/practice",
    ADMIN_TOKEN=secrets.token_urlsafe(36),
    NEXT_TELEMETRY_DISABLED="1",
    API_ORIGIN="http://127.0.0.1:8000",
)
for key in ["DATABASE_URL", "AI_KEY", "AI_URL"]:
    env.pop(key, None)
npm = shutil.which("npm")
if not npm:
    sys.exit("Install Node.js 24 with npm first.")


def run(*args):
    subprocess.run([npm, *args], cwd="web", env=env, check=True)


if not Path("web/node_modules/next").exists():
    run("ci")
run("run", "build")
subprocess.run([sys.executable, "demo.py"], env=env, check=True)
api = subprocess.Popen([sys.executable, "-m", "uvicorn", "api:app"], env=env)
try:
    time.sleep(2)
    if api.poll() is not None:
        sys.exit("API did not start")
    print(
        "Practice site http://127.0.0.1:3000\nLocal /admin token",
        env["ADMIN_TOKEN"],
        flush=True,
    )
    run("start", "--", "-H", "127.0.0.1")
finally:
    api.terminate()
