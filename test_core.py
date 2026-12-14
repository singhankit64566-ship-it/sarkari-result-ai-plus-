import os
import tempfile
import pathlib

sandbox = tempfile.TemporaryDirectory()
os.environ["PULSE_DB_MODE"] = "local"
os.environ.pop("DATABASE_URL", None)
os.environ.pop("AI_URL", None)
os.environ["DATA_DIR"] = sandbox.name
os.environ["ADMIN_TOKEN"] = "x" * 36
os.environ["DEMO"] = "0"
import api, worker as w
from fastapi.testclient import TestClient
from evidence import verify, Citation
import pytest
from reportlab.pdfgen.canvas import Canvas

client = TestClient(api.app)
auth = {"Authorization": "Bearer " + "x" * 36}
u = "https://ssc.gov.in/api/attachment/test.pdf"


def test_parsing():
    row = dict(
        id="a", headline="Test", attachments=[dict(path="test.pdf"), dict(path="x.pdf")]
    )
    assert len(w.parse("SSC", w.dump(dict(data=[row])))[0]["links"]) == 2
    link = '<a href="/wp-content/uploads/BPSC_content/Notices/test.pdf">Test</a>'
    assert len(w.parse("BPSC", link * 2)) == 1
    for url in [
        "https://evil.example/x.pdf",
        "http://ssc.gov.in/api/attachment/test.pdf",
        u + "/../x.pdf",
    ]:
        with pytest.raises(ValueError):
            w.safe("SSC", url)


def test_publish(monkeypatch):
    path = pathlib.Path(sandbox.name) / "test.pdf"

    def pdf(n):
        c = Canvas(str(path))
        c.drawString(
            20,
            720,
            "Synthetic demonstration application deadline is 24.11.2028. Version " + n,
        )
        c.save()
        b = path.read_bytes()
        (w.root / w.sha(b)).write_bytes(b)

    pdf("1")
    monkeypatch.setattr(w, "fetch", lambda _: path.read_bytes())
    row = dict(key="1", title="Test", links=[u])
    nid = w.ingest("SSC", row)
    assert nid == w.ingest("SSC", row)
    pdf("2")
    assert nid != w.ingest("SSC", row)
    assert client.get("/api/admin").status_code == 401
    assert len(client.get("/api/admin", headers=auth).json()["notices"]) == 2
    assert not client.get("/api/catalog").json()["items"]
    endpoint = "/api/admin/" + nid + "/publish"
    fact = dict(doc=1, page=1, value="2028-11-25", quote="deadline is 24.11.2028")
    entry = dict(
        slug="ssc-test", name="Example", stage="Jobs", facts=dict(deadline=fact)
    )

    def send():
        return client.post(endpoint, json=entry, headers=auth)

    assert send().status_code == 422
    fact["value"] = "2028-11-24"
    assert send().status_code == 200
    assert send().status_code == 409
    assert (
        client.post(
            endpoint.replace("/publish", "/correct"), headers=auth, json=entry
        ).status_code
        == 200
    )
    assert len(client.get("/api/catalog").json()["items"][0]) == 2


def test_failure(monkeypatch):
    monkeypatch.setattr(w, "fetch", lambda _: b"")
    assert w.poll("BPSC") is None
    with w.db() as q:
        assert q("select * from sources where org='BPSC'")[0]["due"] > w.now()


def test_evidence():
    for val in ["12", "123", "1"]:
        with pytest.raises(ValueError):
            verify(
                dict(vacancies=Citation(doc=1, page=1, quote="total 1234", value=val)),
                [dict(pages=[dict(text="total 1234")])],
            )


def test_ai(monkeypatch):
    import evidence

    for k, v in dict(
        AI_URL="https://example.invalid",
        AI_KEY="test",
        AI_MODEL="test",
        AI_DAY="2",
        AI_MONTH="2",
    ).items():
        monkeypatch.setenv(k, v)
    quote = "Application deadline 02.04.2027"
    pages = [dict(page=1, text=quote)]
    calls = []

    def provider(*a, **kw):
        calls.append(1)
        fact = dict(
            value="2027-04-02" if len(calls) == 1 else "2027-04-03",
            doc=1,
            page=1,
            quote=quote,
        )
        return evidence.httpx.Response(
            200,
            request=evidence.httpx.Request("POST", a[0]),
            json=dict(
                choices=[dict(message=dict(content=w.dump(dict(deadline=fact))))]
            ),
        )

    monkeypatch.setattr(evidence.httpx, "post", provider)
    for key in "abc":
        with w.db() as q:
            q("insert into artifacts values(?,?,?)", key, w.dump(pages), 1)
    assert evidence.suggest("a", pages)["deadline"]["value"] == "2027-04-02"
    assert evidence.suggest("a", pages)
    assert not evidence.suggest("b", pages)
    assert not evidence.suggest("c", pages)
    assert len(calls) == 2


def test_job_retry(monkeypatch):
    with w.db() as q:
        q("update sources set due=?", w.now() + 1000)
        q("insert into jobs(id,org,payload,due) values('retry','SSC','{}',0)")

    def fail(*args):
        raise ValueError("temporary")

    monkeypatch.setattr(w, "ingest", fail)
    w.step()
    with w.db() as q:
        row = q("select * from jobs where id='retry'")[0]
        assert row["attempts"] == 1 and row["due"] > w.now()
        q("update jobs set due=0 where id='retry'")
    monkeypatch.setattr(w, "ingest", lambda *args: None)
    w.step()
    with w.db() as q:
        assert not q("select * from jobs where id='retry'")


def test_reject():
    with w.db() as q:
        q(
            "insert into notices(id,org,title,proposal) values('reject','SSC','sample','{}')"
        )
    path = "/api/admin/reject/reject"
    assert client.post(path).status_code == 401
    assert client.post(path, headers=auth).status_code == 200
    assert client.post(path, headers=auth).status_code == 409
    assert not any(n["notice"] == "reject" for g in api.catalog()["items"] for n in g)


def test_visibility(monkeypatch):
    import demo

    demo.seed()
    monkeypatch.setenv("DEMO", "1")
    path = "/api/admin/visibility/sample0"
    decision = {"withdraw": True, "reason": "Check correction with board"}
    assert client.post(path, json=decision).status_code == 401
    assert (
        client.post(
            path, json={**decision, "reason": " " * 6}, headers=auth
        ).status_code
        == 422
    )
    assert client.post(path, json=decision, headers=auth).status_code == 200
    assert client.post(path, json=decision, headers=auth).status_code == 409
    public = client.get("/api/catalog").json()["items"]
    assert len(public) == 6
    assert all(
        row["notice"] not in ("sample0", "sample7") for group in public for row in group
    )
    queue = client.get("/api/admin?status=withdrawn", headers=auth).json()
    assert queue["total"] == 2
    assert queue["audit"][0]["reason"] == decision["reason"]
    monkeypatch.setenv("DEMO", "0")
    assert (
        client.post(
            path, json={**decision, "withdraw": False}, headers=auth
        ).status_code
        == 404
    )
    monkeypatch.setenv("DEMO", "1")
    assert (
        client.post(
            path,
            json={"withdraw": False, "reason": "Correction verified"},
            headers=auth,
        ).status_code
        == 200
    )
    assert len(api.catalog()["items"][0]) == 2


def test_queue_pages():
    with w.db() as q:
        for i in range(165):
            q(
                "insert into notices(id,org,title,created) values(?,?,?,?)",
                f"fixture{i}",
                "SSC",
                f"Queue entry {i}",
                1,
            )
    pages = [
        client.get(
            f"/api/admin?search=queue%20entry&status=pending&page={p}", headers=auth
        ).json()
        for p in range(1, 8)
    ]
    assert len({n["id"] for page in pages for n in page["notices"]}) == 165
    assert pages[-1]["total"] == 165 and len(pages[-1]["notices"]) == 15
    assert client.get("/api/admin?search=%25", headers=auth).json()["total"] == 0
    assert client.get("/api/admin?page=0", headers=auth).status_code == 422


def test_local_launcher(monkeypatch):
    from preview import local_env

    for key in (
        "ADMIN_TOKEN",
        "DATABASE_URL",
        "AI_URL",
        "AI_KEY",
        "SUPABASE_ACCESS_TOKEN",
        "PGPASSWORD",
    ):
        monkeypatch.setenv(key, "test")
    for live in (False, True):
        env = local_env(live)
        assert env["DEMO"] == str(int(not live))
        assert env["PULSE_DB_MODE"] == "local"
        assert not set(env).intersection(
            {
                "ADMIN_TOKEN",
                "DATABASE_URL",
                "AI_URL",
                "AI_KEY",
                "SUPABASE_ACCESS_TOKEN",
                "PGPASSWORD",
            }
        )
    assert local_env(False)["DATA_DIR"] != local_env(True)["DATA_DIR"]


def test_local_candidates():
    from candidates import candidates
    from evidence import Citation

    docs = [
        {
            "pages": [
                dict(
                    page=1,
                    method="ocr",
                    text="आवेदन करने की अंतिम तिथि: ०२.०४.२०२७\nकुल रिक्त पद: 40\nआवेदन शुल्क: ₹100",
                )
            ]
        },
        {
            "pages": [
                dict(
                    page=1,
                    method="native",
                    text="Advertisement No. 20/27\nTotal vacancies: 40",
                ),
                dict(
                    page=2,
                    method="native",
                    text="Application deadline: 5/4/2027\nQualification: Graduate",
                ),
            ]
        },
    ]
    results = candidates(docs)["fields"]
    assert [x["value"] for x in results["deadline"]] == ["2027-04-02", "2027-04-05"]
    assert results["deadline"][1]["doc"] == 2 and results["deadline"][1]["page"] == 2
    assert results["deadline"][0]["method"] == "ocr"
    assert len(results["vacancies"]) == 1 and results["fee"][0]["value"] == "₹100"
    for k, rows in results.items():
        for item in rows:
            verify(
                {k: Citation(**{key: v for key, v in item.items() if key != "method"})},
                docs,
            )


def test_ambiguous_lines_are_withheld():
    from candidates import extract_line, iso_dates

    for line in [
        "Exam date: 31/02/2027",
        "Total vacancies: 45 to 50",
        "Last date for payment: 12-10-2027",
        "Application deadline: 12-10-2027 to 13-10-2027",
        "Fee payment deadline: 01-04-2027",
        "Application deadline: cancelled",
        "Total vacancies: 8,000",
    ]:
        assert extract_line(line) is None
    assert list(iso_dates("deadline: 101.02.2027")) == []


def test_private_excerpts(monkeypatch):
    import demo

    monkeypatch.setenv("DEMO", "1")
    demo.seed()
    url = "/api/admin/sample8"
    assert client.get(url).status_code == 401
    info = client.get(url, headers=auth).json()
    assert info["candidates"]["fields"]["vacancies"][0]["value"] == "24"
    assert "vacancies" not in info["entry"]["facts"]
    assert "candidates" not in client.get("/api/catalog").text


def test_wrapped_subject_and_uncertain_scan():
    from candidates import candidates

    text = "Subject: - Tentative answer keys\nfor exam A.\nMore details.\nआवेदन करने की अंतिम तिथि -23-t22026"
    result = candidates([dict(pages=[dict(page=1, text=text, method="ocr")])])
    c = result["fields"]["summary"][0]
    assert c["value"] == "Tentative answer keys\nfor exam A." and c["quote"] in text
    assert "deadline" not in result["fields"]
    assert len(result["uncertain"]) == 1 and not result["uncertain"][0]["value"]


def test_nta_window_and_daily_recheck(monkeypatch):
    html = (
        '<a href="https://elsewhere.invalid/Download/Notice/other.pdf">Other</a>'
        + "".join(
            f'<a href="/Download/Notice/{i}.pdf"><b>Exam {i}</b></a>' for i in range(35)
        )
    )
    assert len(w.parse("NTA", html)) == 20
    with pytest.raises(ValueError):
        w.safe("NTA", "https://nta.ac.in/Download/Notice/%2e%2e/a.pdf")
    clock = 1800000000
    monkeypatch.setattr(w, "now", lambda: clock)
    monkeypatch.setattr(
        w, "fetch", lambda _: '<a href="/Download/Notice/test.pdf">Test 1</a>'
    )
    calls = []
    monkeypatch.setattr(w, "ingest", lambda org, row, jid: calls.append(row))
    with w.db() as q:
        q("update sources set due=?", clock + 200000)
        q("update jobs set due=?", clock + 200000)
    assert w.poll("NTA") == 1
    w.step()
    assert len(calls) == 1
    w.poll("NTA")
    w.step()
    assert len(calls) == 1
    clock += 86401
    w.step()
    assert len(calls) == 2


def test_managed_config(monkeypatch):
    import preview

    host = "db." + "a" * 20 + ".supabase.co"
    uri = f"postgresql://pulse_worker:fixture@{host}:5432/postgres?sslmode=verify-full"
    env = preview.local_env(True)
    assert preview.managed_env(env, uri)["PULSE_DB_MODE"] == "managed"
    assert "DATABASE_URL" not in env
    for bad in [
        uri.replace("pulse_worker", "postgres"),
        uri.replace("verify-full", "disable"),
        uri + "&hostaddr=127.0.0.1",
        uri.replace(host, "other.invalid"),
    ]:
        with pytest.raises(SystemExit):
            preview.managed_env(env, bad)
    with w.db() as q:
        q("update sources set due=0")
        q("update jobs set due=?", w.now() + 500)

    def never_poll(org):
        raise AssertionError(org)

    monkeypatch.setattr(w, "poll", never_poll)
    import contextlib

    @contextlib.contextmanager
    def fixture_db():
        with monkeypatch.context() as m:
            m.setenv("PULSE_DB_MODE", "local")
            from db import db

            with db() as q:
                yield q

    monkeypatch.setattr(w, "db", fixture_db)
    monkeypatch.setenv("PULSE_DB_MODE", "managed")
    w.step()


def test_auto_publish_and_sticky_withdrawal(monkeypatch):
    title = "Admit card release for sample test"
    url = "https://nta.ac.in/Download/Notice/fixture.pdf"

    def listing(title):
        return f'<content>{title} &nbsp;</content><a href="{url}">Read More&nbsp;</a>'

    with pytest.raises(ValueError):
        w.parse("NTA", f'<a href="{url}">Read More&nbsp;</a>')
    monkeypatch.setattr(w, "fetch", lambda _: listing(title))
    assert w.poll("NTA") == 1
    assert w.poll("NTA") == 1

    def visible():
        return [g for g in api.catalog()["items"] if url in g[0]["links"]]

    assert len(visible()) == 1 and len(visible()[0]) == 1
    n = visible()[0][0]
    assert n["automatic"] and not n["facts"] and n["title"] == title
    path = "/api/admin/visibility/" + n["notice"]
    action = {"withdraw": True, "reason": "Mistaken announcement"}
    assert client.post(path, json=action).status_code == 401
    assert client.post(path, json=action, headers=auth).status_code == 200
    monkeypatch.setattr(w, "fetch", lambda _: listing(title + " corrected"))
    assert w.poll("NTA") == 1 and not visible()
    assert api.queue(status="withdrawn", search=title)["total"] == 1
    assert (
        client.post(path, json={**action, "withdraw": False}, headers=auth).status_code
        == 200
    )
    assert visible()[0][0]["title"] == title
    assert api.queue(status="automatic", search=title)["total"] == 1
