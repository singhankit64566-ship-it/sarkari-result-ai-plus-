import worker as w

w.init()
for org in w.feeds:
    print(org, w.poll(org))
    with w.db() as q:
        rows = q("select payload from jobs where org=? order by due", org)
    if rows:
        r = w.json.loads(rows[0]["payload"])
        print(r)
        print(w.ingest(org, r))
