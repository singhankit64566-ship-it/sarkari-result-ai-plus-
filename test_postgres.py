"""Disposable loopback PostgreSQL migration test. Never connects to a remote DB."""

if __name__ == "__main__":
    import os
    import pathlib
    import secrets
    import subprocess
    import tempfile

    import pgserver

    bin = pathlib.Path(pgserver.__file__).parent / "pginstall/bin"
    with tempfile.TemporaryDirectory() as tmp:
        secret = secrets.token_hex(20)
        password = pathlib.Path(tmp) / "password"
        password.write_text(secret)
        cluster = tmp + "/pg"
        subprocess.run(
            [
                bin / "initdb",
                "-D",
                cluster,
                "-U",
                "pulse",
                "--pwfile=" + str(password),
                "-A",
                "scram-sha-256",
                "--no-locale",
                "-E",
                "UTF8",
            ],
            check=True,
        )

        def ctl(*args):
            subprocess.run([bin / "pg_ctl", "-D", cluster, "-w", *args], check=True)

        ctl("-o", "-h 127.0.0.1 -k '' -p 55489", "start")
        try:
            os.environ["PULSE_DB_MODE"] = "local"
            os.environ["DATABASE_URL"] = (
                f"postgresql://pulse:{secret}@127.0.0.1:55489/postgres"
            )
            os.environ["DEMO"] = "1"
            os.environ["DATA_DIR"] = tmp + "/archive"
            import demo

            demo.seed()
            import api

            assert len(api.catalog()["items"]) == 7
            assert len(api.queue()["notices"]) == 9
            with api.db() as q:
                assert q("select relrowsecurity from pg_class where relname='events'")[
                    0
                ]["relrowsecurity"]
            api.visibility(
                "sample0", api.Visibility(withdraw=True, reason="Review numbers")
            )
            assert len(api.catalog()["items"]) == 6
            assert api.queue(status="withdrawn", search="graduate")["total"] == 2
            with api.db() as q:
                q("create role reader nologin")
                q("grant select, insert on all tables in schema public to reader")
                q("set local role reader")
                for table in [
                    "notices",
                    "events",
                    "holds",
                    "decision_notes",
                    "audit",
                    "artifacts",
                ]:
                    assert q(f"select * from {table}") == []
            from psycopg.errors import InsufficientPrivilege

            try:
                with api.db() as q:
                    q("set local role reader")
                    q("insert into notices(id,org) values('unauthorized','SSC')")
            except InsufficientPrivilege:
                pass
            else:
                raise AssertionError("RLS permitted a direct write")
            api.visibility(
                "sample0", api.Visibility(withdraw=False, reason="Reviewed numbers")
            )
            assert len(api.catalog()["items"]) == 7
            import psycopg

            with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
                for name in ("anon", "authenticated", "service_role"):
                    conn.execute(f"create role {name} nologin")
                conn.execute(
                    next(
                        pathlib.Path("supabase/migrations").glob("*_private_pulse.sql")
                    ).read_text()
                )
                assert (
                    conn.execute(
                        "select count(*) from pg_tables where schemaname='sarkaripulse' and rowsecurity"
                    ).fetchone()[0]
                    == 12
                )
                for name in ("anon", "authenticated", "service_role"):
                    assert not conn.execute(
                        "select has_schema_privilege(%s,'sarkaripulse','usage')",
                        (name,),
                    ).fetchone()[0]
                conn.execute(
                    "create role app_test login inherit password '" + secret + "'"
                )
                conn.execute("grant sarkaripulse_runtime to app_test")
                from student_db_check import check_students

                check_students(conn)
                from monitor_db_check import check_monitor

                check_monitor(conn)
            os.environ["PULSE_DB_MODE"] = "managed"
            try:
                api.init()
            except RuntimeError as error:
                assert "restricted runtime" in str(error)
            else:
                raise AssertionError("Managed startup accepted the database owner")
            os.environ["DATABASE_URL"] = os.environ["DATABASE_URL"].replace(
                "pulse:", "app_test:"
            )
            api.init()
            assert not api.catalog()["items"]
            from monitor_db_check import exercise_managed_worker

            exercise_managed_worker()
            demo.seed()
            assert len(api.catalog()["items"]) == 7
            api.visibility(
                "sample0", api.Visibility(withdraw=True, reason="Testing private role")
            )
            assert len(api.catalog()["items"]) == 6
            with api.db() as q:
                assert (
                    q("select current_schema() as schema")[0]["schema"]
                    == "sarkaripulse"
                )
                assert not q(
                    "select has_table_privilege(current_user,'events','delete') as ok"
                )[0]["ok"]
                assert not q(
                    "select has_schema_privilege(current_user,'sarkaripulse','create') as ok"
                )[0]["ok"]
            print("Postgres PASS")
        finally:
            ctl("stop")
