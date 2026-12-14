from pathlib import Path


def check_monitor(conn):
    conn.execute("""create schema pulse_http;
        create type pulse_http.http_response as (status int,content text);
        create function pulse_http.http_get(address text) returns pulse_http.http_response
        language sql as $$ select 200,current_setting('test.feed') $$""")
    conn.execute(
        next(Path("supabase/migrations").glob("*monitor_queue*.sql")).read_text()
    )
    conn.execute(
        next(Path("supabase/migrations").glob("*auto_bulletins.sql")).read_text()
    )
    conn.execute(
        next(Path("supabase/migrations").glob("*normalize_headlines.sql")).read_text()
    )
    feeds = {
        "SSC": r'{"data":[{"id":"1","headline":"Sample\r\nnotice","attachments":[{"path":"uploads\\a.pdf"}]}]}',
        "BPSC": '<a href="https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Notices/a.pdf" target="_blank"><span>Test</span></a>',
        "NTA": '<content>Exam update &nbsp;</content> <a href="/Download/Notice/a.pdf">Read More&nbsp;</a>',
    }
    for name, body in feeds.items():
        conn.execute("select set_config('test.feed',%s,true)", (body,))

        def run():
            return conn.execute(
                "select sarkaripulse.check_board(%s)", (name,)
            ).fetchone()[0]

        assert (msg := run()) == "1 listed, 1 queued", msg
        assert run() == "Not due"
        conn.execute("update sarkaripulse.sources set due=0 where org=%s", (name,))
        assert run() == "1 listed, 0 queued"
        conn.execute("update sarkaripulse.sources set due=0 where org=%s", (name,))
        conn.execute("select set_config('test.feed','{}',true)")
        assert run() == "No supported announcements"
    assert conn.execute("select count(*) from sarkaripulse.jobs").fetchone()[0] == 3
    assert not conn.execute(
        "select has_function_privilege('anon','sarkaripulse.check_board(text)','execute')"
    ).fetchone()[0]


def exercise_managed_worker():
    """Consume actual SQL-produced jobs using only a disposable role and synthetic PDF."""
    import os
    from unittest.mock import patch
    from io import BytesIO
    from reportlab.pdfgen.canvas import Canvas
    import api
    import worker

    stream = BytesIO()
    pdf = Canvas(stream)
    pdf.drawString(
        40, 700, "Synthetic test notice. The application deadline is 15.01.2030."
    )
    pdf.save()
    content = stream.getvalue()
    (worker.root / worker.sha(content)).write_bytes(content)
    with (
        patch.dict(os.environ, {"DEMO": "0", "AI_URL": ""}),
        patch.object(worker, "fetch", return_value=content),
        patch.object(
            worker, "poll", side_effect=AssertionError("Unexpected second poll")
        ),
    ):
        with worker.db() as q:
            q("update jobs set due=0")
        for _ in range(3):
            worker.step()
        with worker.db() as q:
            assert not q("select * from jobs")
            assert len(q("select * from processed_jobs")) == 3
        assert {n["org"] for n in api.queue(status="published")["notices"]} == {
            "SSC",
            "BPSC",
            "NTA",
        }
        items = api.catalog()["items"]
        assert len(items) == 3 and all(
            i[0]["automatic"] and not i[0]["facts"] for i in items
        )
        nta = next(i[0] for i in items if i[0]["org"] == "NTA")
        assert nta["title"] == "Exam update"
        api.visibility(
            nta["notice"], api.Visibility(withdraw=True, reason="Wrong notice")
        )
        assert len(api.catalog()["items"]) == 2
        api.visibility(
            nta["notice"], api.Visibility(withdraw=False, reason="Checked with NTA")
        )
        assert len(api.catalog()["items"]) == 3
