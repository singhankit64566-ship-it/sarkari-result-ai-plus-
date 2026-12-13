"""Exercise the actual student migration under two identities in test_postgres.py."""

from pathlib import Path
from uuid import uuid4

from psycopg.errors import InsufficientPrivilege


def check_students(conn):
    alice, bob = str(uuid4()), str(uuid4())
    conn.execute("create schema auth")
    conn.execute("create table auth.users(id uuid primary key)")
    conn.execute("insert into auth.users values (%s),(%s)", (alice, bob))
    conn.execute("""create function auth.uid() returns uuid language sql stable as $$
        select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$""")
    conn.execute("grant usage on schema auth to authenticated")
    conn.execute(
        next(Path("supabase/migrations").glob("*_student_progress.sql")).read_text()
    )

    def login(uid):
        conn.execute("set local role authenticated")
        conn.execute("select set_config('request.jwt.claim.sub',%s,true)", (uid,))

    def denied(query):
        try:
            with conn.transaction():
                conn.execute(query)
        except InsufficientPrivilege:
            return
        raise AssertionError("Access should be denied")

    conn.execute("set local role anon")
    denied("select * from public.pulse_applications")
    login(alice)
    rev = conn.execute(
        "insert into public.pulse_applications(slug,status) values ('ssc-one','Preparing') returning revision"
    ).fetchone()[0]
    login(bob)
    assert not conn.execute("select * from public.pulse_applications").fetchall()
    assert (
        conn.execute("update public.pulse_applications set status='Applied'").rowcount
        == 0
    )
    assert conn.execute("delete from public.pulse_applications").rowcount == 0
    denied(
        "insert into public.pulse_applications(student_id,slug,status) values ('"
        + alice
        + "','ssc-two','Applied')"
    )
    conn.execute(
        "insert into public.pulse_applications(slug,status) values ('ssc-one','Interested')"
    )
    login(alice)
    sql = "update public.pulse_applications set status='Applied',revision=gen_random_uuid() where revision=%s"
    assert conn.execute(sql, (rev,)).rowcount == 1
    assert conn.execute(sql, (rev,)).rowcount == 0
    assert conn.execute("delete from public.pulse_applications").rowcount == 1
    conn.execute("reset role")
    conn.execute("delete from auth.users where id=%s", (bob,))
    assert not conn.execute("select * from public.pulse_applications").fetchall()
