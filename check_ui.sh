#!/usr/bin/env bash
set -eu
unset DATABASE_URL
export PULSE_DB_MODE=local DEMO=1 ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(40))')" DATA_DIR="$(mktemp -d)"
python demo.py
python - <<'END'
from db import db
with db() as q:
    q("insert into notices(id,org,title,created,proposal,demo) values('test-rejection','SSC','Rejectable sample',0,'{}',1)")
END
python -m uvicorn api:app &
api=$!
(cd web && exec node node_modules/next/dist/bin/next start -H 127.0.0.1) &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true' EXIT
sleep 2
kill -0 "$api" "$web"
python browser_check.py
