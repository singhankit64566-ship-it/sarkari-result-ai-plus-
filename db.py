import os, time, sqlite3, hashlib, json, uuid
from contextlib import contextmanager
from pathlib import Path

root = Path(os.getenv("DATA_DIR", "data"))
root.mkdir(exist_ok=True, parents=True)


def now():
    return int(time.time())


def uid():
    return uuid.uuid4().hex


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dump(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


def managed():
    setting = os.getenv("PULSE_DB_MODE", "local")
    if setting not in ("local", "managed"):
        raise RuntimeError("PULSE_DB_MODE must be local or managed")
    if setting == "managed" and not os.getenv("DATABASE_URL"):
        raise RuntimeError("Managed mode requires DATABASE_URL")
    return setting == "managed"


@contextmanager
def db():
    private = managed()
    url = os.getenv("DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row

        c = psycopg.connect(url, row_factory=dict_row, prepare_threshold=None)
    else:
        c = sqlite3.connect(root / "pulse.db", timeout=10)
        c.row_factory = sqlite3.Row
        c.execute("pragma foreign_keys=on")
    try:
        if private:
            c.execute("SET LOCAL search_path = sarkaripulse")

        def run(sql, *args):
            r = c.execute(sql.replace("?", "%s") if url else sql, args)
            return [dict(x) for x in r.fetchall()] if r.description else []

        yield run
        c.commit()
    finally:
        c.close()


def init():
    with db() as q:
        if managed():
            # A missing migration or incomplete privileges must not trigger DDL.
            if q("select current_schema() as name")[0]["name"] != "sarkaripulse":
                raise RuntimeError("Private schema unavailable")
            permissions = q("""
                select pg_has_role(current_user,'sarkaripulse_runtime','USAGE') as member,
                       has_schema_privilege(current_user,'sarkaripulse','CREATE') as ddl,
                       has_table_privilege(current_user,'events','DELETE') as can_delete,
                       has_table_privilege(current_user,'jobs','INSERT') as can_queue,
                       (select count(*) from pg_tables where schemaname='sarkaripulse' and rowsecurity) as protected,
                       (select rolsuper or rolbypassrls from pg_roles where rolname=current_user) as bypass
            """)[0]
            if (
                not permissions["member"]
                or not permissions["can_queue"]
                or permissions["ddl"]
                or permissions["can_delete"]
                or permissions["bypass"]
                or permissions["protected"] < 12
            ):
                raise RuntimeError(
                    "Use the restricted runtime login and verify the private migration"
                )
            q("select org from sources limit 1")
            q("select decision from decision_notes limit 1")
            return
        for migration in sorted(Path("migrations").glob("*.sql")):
            for stmt in migration.read_text().split(";"):
                if stmt.strip():
                    q(stmt)
        for org in ["SSC", "BPSC", "NTA"]:
            q("insert into sources(org) values(?) on conflict do nothing", org)
        if os.getenv("DATABASE_URL"):
            for name in "sources polls cache artifacts jobs notices attachments events audit inference holds decision_notes processed_jobs".split():
                q(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
                q(f"REVOKE ALL ON TABLE {name} FROM PUBLIC")


if __name__ == "__main__":
    init()
