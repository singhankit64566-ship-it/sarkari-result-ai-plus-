"""Synthetic, offline UI examples in a separate namespace."""

from datetime import datetime, timedelta, timezone

from db import db, dump, init, now, sha
from evidence import Entry, verify


def seed():
    init()
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    with db() as q:
        for i, (org, name, stage, days) in enumerate(
            [
                ("SSC", "Graduate Level Examination", "Jobs", 5),
                ("BPSC", "Combined Competitive Examination", "Admit cards", None),
                ("SSC", "Junior Engineer Examination", "Answer keys", None),
                ("BPSC", "Assistant Section Officer", "Jobs", 9),
                ("SSC", "Stenographer Grade C & D", "Results", None),
                ("SSC", "Higher Secondary Level Examination", "Jobs", 14),
                ("BPSC", "Teacher Recruitment Examination", "Syllabus", None),
                ("SSC", "Graduate Level Examination", "Jobs", 2),
                ("BPSC", "Assistant Engineer Examination", "Update", None),
            ]
        ):
            slug = (
                org.lower()
                + "-"
                + name.lower().replace(" & ", "-").replace(" ", "-")
                + "-sample"
            )
            nid = "sample" + str(i)
            vals = {
                "summary": "Training example only. No actual recruitment information."
            }
            if days:
                vals.update(
                    start=str(today - timedelta(days=14)),
                    deadline=str(today + timedelta(days=days)),
                    qualification="12th pass" if i == 5 else "Graduate",
                    age="18–30 years",
                    cutoff=str(today),
                    relaxation="SC: 5 years, ST: 5 years, OBC: 3 years",
                    state="Bihar" if org == "BPSC" else "All India",
                )
            text = "\n".join(k + " = " + v for k, v in vals.items())
            if i == 8:
                text += (
                    "\nTotal vacancies: 24\nशैक्षणिक योग्यता: स्नातक\nApplication deadline: "
                    + str(today + timedelta(days=10))
                )
            pages = [{"page": 1, "text": text, "method": "sample", "tables": []}]
            facts = {
                k: {"value": v, "quote": k + " = " + v, "page": 1, "doc": 1}
                for k, v in vals.items()
            }
            entry = Entry(slug=slug, name=name, stage=stage, facts=facts)
            verify(entry.facts, [{"pages": pages}])
            d = sha(text.encode())
            u = "https://" + ("ssc.gov.in/" if org == "SSC" else "bpsc.bihar.gov.in/")
            q(
                "insert into artifacts values(?,?,?) on conflict do nothing",
                d,
                dump(pages),
                now(),
            )
            q(
                "insert into notices values(?,?,?,?,?,?,?,1) on conflict do nothing",
                nid,
                org,
                nid,
                "Sample • " + name,
                now(),
                "pending" if i == 8 else "published",
                dump(facts),
            )
            q("insert into attachments values(?,?,?) on conflict do nothing", nid, u, d)
            if i != 8:
                q(
                    "insert into events values(?,?,?,?,?) on conflict do nothing",
                    nid,
                    nid,
                    slug,
                    (now() - 3600 * i) * 1000000,
                    dump(dict(**entry.model_dump(), links=[u])),
                )


if __name__ == "__main__":
    seed()
