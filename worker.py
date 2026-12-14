import json, os, sys, random, time, subprocess, urllib.parse as url
from bs4 import BeautifulSoup
import httpx
from db import root, db, now, uid, sha, dump, init
from evidence import suggest

feeds = {
    "SSC": "https://ssc.gov.in/api/general-website/portal/notice-boards?page=1&limit=20&contentType=notice-boards&key=createdAt&order=DESC&isAttachment=true&language=english&attributes=id,headline,examId,contentType,startDate,endDate,language,createdAt",
    "BPSC": "https://bpsc.bihar.gov.in/",
    "NTA": "https://nta.ac.in/",
}


def safe(org, u):
    p = url.urlsplit(u)
    prefix = {
        "SSC": "/api/attachment/",
        "BPSC": "/wp-content/uploads/BPSC_content/Notices/",
        "NTA": "/Download/Notice/",
    }[org]
    if (
        p.scheme != "https"
        or p.netloc != url.urlsplit(feeds[org]).netloc
        or not p.path.startswith(prefix)
        or p.query
        or p.fragment
        or ".." in url.unquote(p.path)
        or chr(92) in url.unquote(p.path)
        or any(ch in p.path.lower() for ch in ("%25", "%2f", "%00", "%0a", "%0d"))
        or not p.path.lower().endswith(".pdf")
    ):
        raise ValueError("Unexpected document URL")
    return u


def parse(org, b):
    items = {}
    if org == "SSC":
        for row in json.loads(b)["data"]:
            links = [
                safe(
                    org,
                    url.urljoin(
                        "https://ssc.gov.in/api/attachment/",
                        a["path"].replace(chr(92), "/"),
                    ),
                )
                for a in row.get("attachments", [])
                if a["path"].lower().endswith(".pdf")
            ]
            if links:
                items[row["id"]] = dict(
                    key=row["id"],
                    title=row["headline"],
                    links=sorted(set(links)),
                    published=row.get("createdAt"),
                )
    else:
        for a in BeautifulSoup(b, "html.parser").select("a[href]"):
            u = url.urljoin(feeds[org], a["href"])
            try:
                safe(org, u)
            except ValueError:
                continue
            title = a.get_text(" ", strip=True) or u.rsplit("/", 1)[-1]
            if org == "NTA" and title.strip().lower() in {
                "read more",
                "download",
                "click here",
            }:
                heading = a.find_previous_sibling()
                if not heading or heading.name != "content":
                    continue
                title = heading.get_text(" ", strip=True)
            items.setdefault(u, dict(key=u, title=title[:2000], links=[u]))
            if len(items) >= 20:
                break
    if not items:
        raise ValueError("No supported announcements")
    return list(items.values())


def fetch(u):
    with db() as q:
        old = q("select * from cache where url=?", u)
    h = {"User-Agent": "SarkariPulse/0.1 public notice monitor"}
    if old and (root / old[0]["digest"]).exists():
        for key, name in [("etag", "If-None-Match"), ("modified", "If-Modified-Since")]:
            if old[0][key]:
                h[name] = old[0][key]
    with httpx.stream("GET", u, headers=h, timeout=25, follow_redirects=False) as r:
        if r.status_code == 304:
            return (root / old[0]["digest"]).read_bytes()
        r.raise_for_status()
        b = bytearray()
        for chunk in r.iter_bytes(65536):
            b.extend(chunk)
            if len(b) > 16000000:
                raise ValueError("Size limit")
        d = sha(b)
        (root / d).write_bytes(b)
        with db() as q:
            q(
                "insert into cache values(?,?,?,?) on conflict(url) do update set etag=excluded.etag, modified=excluded.modified,digest=excluded.digest",
                u,
                r.headers.get("etag"),
                r.headers.get("last-modified"),
                d,
            )
        return bytes(b)


def publish_listing(q, org, row, jid, stamp):
    """Local counterpart of the managed queue trigger. No extracted claims."""
    if os.getenv("DEMO") == "1" or os.getenv("PULSE_DB_MODE") == "managed":
        return
    key = str(row["key"])
    name = " ".join(row["title"].split())
    links = row["links"]
    if (
        not 3 <= len(name) <= 2000
        or not 1 <= len(key) <= 1600
        or name.lower() in {"read more", "download", "click here"}
        or any(c in "<>" or ord(c) < 32 for c in name)
        or not 1 <= len(links) <= 20
    ):
        return
    for link in links:
        try:
            safe(org, link)
        except ValueError:
            return
        if len(link) > 2048 or any(c in "<>" or ord(c) < 32 for c in link):
            return
    nid = "auto-" + jid
    slug = org.lower() + "-notice-" + sha(key.encode())[:32]
    if q("select 1 from notices where id=?", nid):
        return
    if q(
        "select 1 from notices where demo=0 and org=? and source_id=? and (status='rejected' or (status='published' and substr(id,1,5)<>'auto-'))",
        org,
        key,
    ):
        return
    for event in q(
        "select e.slug,e.content from events e join holds h on h.slug=e.slug and h.demo=0"
    ):
        if event["slug"] == slug or set(links).intersection(
            json.loads(event["content"])["links"]
        ):
            return
    if any(
        not json.loads(e["content"]).get("automatic")
        for e in q("select content from events where slug=?", slug)
    ):
        return
    if not q(
        "insert into notices(id,org,source_id,title,created,status,proposal,demo) values(?,?,?,?,?,'published','{}',0) on conflict do nothing returning id",
        nid,
        org,
        key,
        name,
        now(),
    ):
        return
    content = dict(
        name=name[:250],
        slug=slug,
        stage="Update",
        facts={},
        links=links,
        automatic=True,
    )
    q("insert into events values(?,?,?,?,?)", nid, nid, slug, stamp, dump(content))
    q("insert into audit values(?,?,?,?,?)", nid, nid, now(), "auto_publish", "monitor")


def poll(org):
    try:
        rows = parse(org, fetch(feeds[org]))
        with db() as q:
            stamp = time.time_ns() // 1000
            for i, row in enumerate(rows):
                q(
                    "insert into jobs(id,org,payload,due) select ?,?,?,? where not exists "
                    "(select 1 from processed_jobs where id=? and processed>?) on conflict do nothing",
                    (jid := sha(dump([org, row]).encode())),
                    org,
                    dump(row),
                    now() + i * 8,
                    jid,
                    now() - 86400,
                )
                publish_listing(q, org, row, jid, stamp - i)
            q(
                "update sources set checked=?,success=?,failures=0,error=NULL,due=? where org=?",
                now(),
                now(),
                now() + (900 if org == "SSC" else 1800),
                org,
            )
            q(
                "insert into polls values(?,?,?,?)",
                uid(),
                org,
                now(),
                str(len(rows)) + " listed",
            )
        return len(rows)
    except Exception as e:
        with db() as q:
            n = q("select failures from sources where org=?", org)[0]["failures"]
            q(
                "update sources set checked=?,failures=failures+1,error=?,due=? where org=?",
                now(),
                str(e)[:250],
                now() + min(21600, 300 * 2 ** min(n, 7)) + random.randrange(60),
                org,
            )
            q("insert into polls values(?,?,?,?)", uid(), org, now(), type(e).__name__)
        print(org, str(e)[:250])


def ingest(org, row, job_id=None):
    docs = []
    for u in row["links"]:
        b = fetch(safe(org, u))
        if not b.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF")
        d = sha(b)
        with db() as q:
            old = q("select pages from artifacts where digest=?", d)
        if old:
            pages = json.loads(old[0]["pages"])
        else:
            env = {
                k: v
                for k, v in os.environ.items()
                if k in ["PATH", "OCR_LANG", "TESSDATA_PREFIX", "SYSTEMROOT", "LANG"]
            }
            pages = json.loads(
                subprocess.check_output(
                    [sys.executable, "extract.py", str(root / d)], timeout=160, env=env
                )
            )
            with db() as q:
                q(
                    "insert into artifacts values(?,?,?) on conflict do nothing",
                    d,
                    dump(pages),
                    now(),
                )
        docs.append((u, d, pages))
    nid = sha(dump([org, row, [(u, d) for u, d, _ in docs]]).encode())
    proposals = {}
    for i, (_, d, pages) in enumerate(docs, 1):
        for k, v in suggest(d, pages).items():
            if k in proposals:
                proposals[k] = None
            else:
                proposals[k] = dict(v, doc=i)
    with db() as q:
        auto_id = "auto-" + (job_id or "")
        if job_id and q(
            "select 1 from notices where id=? and org=? and demo=0", auto_id, org
        ):
            existing = q("select url,digest from attachments where notice=?", auto_id)
            if not existing or {(d["url"], d["digest"]) for d in existing} == {
                (u, d) for u, d, _ in docs
            }:
                nid = auto_id
                q(
                    "update notices set proposal=? where id=?",
                    dump({k: v for k, v in proposals.items() if v}),
                    nid,
                )
        q(
            "insert into notices(id,org,source_id,title,created,proposal) values(?,?,?,?,?,?) on conflict do nothing",
            nid,
            org,
            row["key"],
            row["title"],
            now(),
            dump({k: v for k, v in proposals.items() if v}),
        )
        for u, d, _ in docs:
            q("insert into attachments values(?,?,?) on conflict do nothing", nid, u, d)
    return nid


def step():
    # Managed databases already schedule their own feed checks.
    if os.getenv("PULSE_DB_MODE") != "managed":
        with db() as q:
            due = q("select org from sources where due<=?", now())
        for s in due:
            poll(s["org"])
    with db() as q:
        jobs = q(
            "select * from jobs where due<=? and attempts<5 order by due limit 1", now()
        )
    if jobs:
        j = jobs[0]
        try:
            row = json.loads(j["payload"])
            # The old NTA parser queued generic button labels. Process the
            # corrected job for that PDF instead of creating a second draft.
            if j["org"] != "NTA" or row.get("title", "").strip().lower() not in {
                "read more",
                "download",
                "click here",
            }:
                ingest(j["org"], row, j["id"])
            with db() as q:
                q(
                    "insert into processed_jobs(id,processed) values(?,?) on conflict(id) do update set processed=excluded.processed",
                    j["id"],
                    now(),
                )
                q("delete from jobs where id=?", j["id"])
        except Exception as e:
            with db() as q:
                q(
                    "update jobs set attempts=attempts+1,due=?,error=? where id=?",
                    now() + 120 * 2 ** j["attempts"] + random.randrange(60),
                    str(e)[:220],
                    j["id"],
                )


if __name__ == "__main__":
    if os.getenv("DEMO") == "1":
        sys.exit("Monitoring is disabled in practice mode")
    init()
    while True:
        step()
        if "--once" in sys.argv:
            break
        time.sleep(8)
