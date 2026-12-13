"""Bundle the actual student UI against disposable fixtures."""

import os, subprocess, tempfile, json
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    os.environ["PULSE_DB_MODE"] = "local"
    os.environ.pop("DATABASE_URL", None)
    os.environ.update(DEMO="1", DATA_DIR=tmp)
    import demo, api

    demo.seed()
    subprocess.run(
        ["node", "offline.mjs"],
        input=json.dumps(api.catalog()).encode(),
        cwd="web",
        check=True,
    )
