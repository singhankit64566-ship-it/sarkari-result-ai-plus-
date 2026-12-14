import os, json, secrets, time
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse
from db import db, init, now, uid, dump, root
from candidates import candidates
from evidence import Entry, verify, fields

init()
app = FastAPI(title="SarkariPulse")


def demo():
    return int(os.getenv("DEMO") == "1")


attempts = {}


def admin(request: Request, authorization: str = Header(default="")):
    key = os.getenv("ADMIN_TOKEN", "")
    ip = request.client.host
    recent = [t for t in attempts.get(ip, []) if t > time.time() - 60]
    if len(recent) >= 20:
        raise HTTPException(429, "Try again in a minute")
    if len(key) < 32 or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + key).encode()
    ):
        attempts[ip] = recent + [time.time()]
        raise HTTPException(401, "Reviewer access required")


@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers.update(
        {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    )
    return response


def documents(q, nid):
    return [
        dict(url=r["url"], digest=r["digest"], pages=json.loads(r["pages"]))
        for r in q(
            "select * from attachments join artifacts using(digest) where notice=? order by url",
            nid,
        )
    ]


@app.get("/api/catalog")
def catalog():
    items = {}
    with db() as q:
        for row in q(
            "select e.*,n.org,n.title,s.success from events e join notices n on n.id=e.notice join sources s on s.org=n.org where n.demo=? and not exists(select 1 from holds h where h.demo=n.demo and h.slug=e.slug) order by ts desc,id desc",
            demo(),
        ):
            data = json.loads(row.pop("content"))
            row.update(data)
            items.setdefault(row["slug"], []).append(row)
    return dict(demo=bool(demo()), items=list(items.values()))


@app.get("/api/admin", dependencies=[Depends(admin)])
def queue(page: int = 1, status: str = "", search: str = ""):
    if (
        not 1 <= page <= 100000
        or len(search) > 120
        or status
        not in ("", "pending", "published", "rejected", "withdrawn", "automatic")
    ):
        raise HTTPException(422, "Invalid queue filters")
    size = 25
    criteria = " from notices n left join (select notice,slug,min(case when id=notice then 1 else 0 end) as automatic from events group by notice,slug) e on n.id=e.notice left join holds h on h.slug=e.slug and h.demo=n.demo where n.demo=?"
    args = [demo()]
    if status == "withdrawn":
        criteria += " and h.slug is not null"
    elif status == "automatic":
        criteria += " and n.id=e.notice and e.automatic=1 and h.slug is null"
    elif status:
        criteria += " and n.status=? and h.slug is null"
        args.append(status)
    if search.strip():
        phrase = (
            search.strip()
            .lower()
            .replace("!", "!!")
            .replace("%", "!%")
            .replace("_", "!_")
        )
        criteria += " and lower(n.org || ' ' || n.title || ' ' || coalesce(e.slug,'')) like ? escape '!'"
        args.append("%" + phrase + "%")
    with db() as q:
        total = q("select count(*) as n" + criteria, *args)[0]["n"]
        page = min(page, max(1, (total + size - 1) // size))
        return dict(
            fields=fields,
            page=page,
            total=total,
            size=size,
            sources=[]
            if demo()
            else q(
                "select s.*,(select count(*) from jobs j where j.org=s.org and j.attempts<5) as queued,(select count(*) from jobs j where j.org=s.org and j.attempts>=5) as failed from sources s order by s.org"
            ),
            jobs=[]
            if demo()
            else q(
                "select id,org,attempts,error from jobs where error is not null limit 40"
            ),
            audit=q(
                "select a.*,d.reason from audit a join notices n on n.id=a.notice left join decision_notes d on a.id=d.decision where n.demo=? order by a.ts desc,a.id desc limit 25",
                demo(),
            ),
            notices=q(
                "select n.id,n.org,n.title,n.status,e.slug,e.automatic,h.reason"
                + criteria
                + " order by case when n.status='pending' then 0 else 1 end,n.created desc,n.id limit ? offset ?",
                *args,
                size,
                (page - 1) * size,
            ),
        )


class Visibility(BaseModel):
    reason: str = Field(min_length=5, max_length=500)
    withdraw: bool = Field(strict=True)


@app.post("/api/admin/visibility/{nid}", dependencies=[Depends(admin)])
def visibility(nid: str, change: Visibility):
    note = change.reason.strip()
    if len(note) < 5:
        raise HTTPException(422, "Explain the decision")
    with db() as q:
        records = q(
            "select e.slug from events e join notices n on n.id=e.notice where e.notice=? and n.demo=? and n.status='published' limit 1",
            nid,
            demo(),
        )
        if not records:
            raise HTTPException(404, "Published exam missing")
        slug = records[0]["slug"]
        if change.withdraw:
            rows = q(
                "insert into holds values(?,?,?,?,?) on conflict do nothing returning slug",
                demo(),
                slug,
                nid,
                note,
                now(),
            )
        else:
            rows = q(
                "delete from holds where demo=? and slug=? returning slug", demo(), slug
            )
        if not rows:
            raise HTTPException(409, "Visibility already changed. Refresh the queue.")
        decision = uid()
        q(
            "insert into audit values(?,?,?,?,?)",
            decision,
            nid,
            now(),
            "withdraw" if change.withdraw else "restore",
            "reviewer",
        )
        q("insert into decision_notes values(?,?)", decision, note)
    return {"slug": slug, "withdrawn": change.withdraw}


@app.get("/api/admin/{nid}", dependencies=[Depends(admin)])
def inspect(nid: str):
    with db() as q:
        rows = q("select * from notices where id=? and demo=?", nid, demo())
        if not rows:
            raise HTTPException(404)
        n = rows[0]
        old = q(
            "select content from events where notice=? order by ts desc limit 1", nid
        )
        docs = documents(q, nid)
        return dict(
            candidates=candidates(docs),
            notice=n,
            hold=q(
                "select h.reason from holds h join events e on e.slug=h.slug where e.notice=? and h.demo=? limit 1",
                nid,
                demo(),
            ),
            docs=docs,
            entry=json.loads(old[0]["content"])
            if old
            else dict(
                name=n["title"],
                slug="",
                stage="Update",
                facts=json.loads(n["proposal"]),
            ),
        )


@app.get("/api/admin/file/{digest}", dependencies=[Depends(admin)])
def file(digest: str):
    with db() as q:
        if (
            not q(
                "select a.digest from attachments a join notices n on n.id=a.notice where a.digest=? and n.demo=?",
                digest,
                demo(),
            )
            or not (root / digest).is_file()
        ):
            raise HTTPException(404)
    return FileResponse(
        root / digest, media_type="application/pdf", filename="source.pdf"
    )


@app.post("/api/admin/retry/{jid}", dependencies=[Depends(admin)])
def retry(jid: str):
    if demo():
        raise HTTPException(403)
    with db() as q:
        q("update jobs set attempts=0,due=?,error=NULL where id=?", now(), jid)
    return {"ok": True}


@app.post("/api/admin/{nid}/{action}", dependencies=[Depends(admin)])
def decide(nid: str, action: str, entry: Entry | None = None):
    if action not in ("publish", "reject", "correct"):
        raise HTTPException(400)
    with db() as q:
        status = "published" if action == "correct" else "pending"
        rows = q(
            "update notices set status=? where id=? and status=? and demo=? returning org",
            "rejected" if action == "reject" else "published",
            nid,
            status,
            demo(),
        )
        if not rows:
            raise HTTPException(409, "Already decided or missing")
        if action != "reject":
            docs = documents(q, nid)
            if not entry or not docs:
                raise HTTPException(422, "Document and review required")
            try:
                verify(entry.facts, docs)
            except ValueError as e:
                raise HTTPException(422, str(e))
            if not entry.slug.startswith(rows[0]["org"].lower() + "-"):
                raise HTTPException(422, "Start slug with organization and hyphen")
            if q("select id from events where notice=? and slug<>?", nid, entry.slug):
                raise HTTPException(409, "Existing slug differs")
            content = dict(**entry.model_dump(), links=[d["url"] for d in docs])
            q(
                "insert into events values(?,?,?,?,?)",
                uid(),
                nid,
                entry.slug,
                time.time_ns() // 1000,
                dump(content),
            )
        q("insert into audit values(?,?,?,?,?)", uid(), nid, now(), action, "reviewer")
    return {"ok": True}
