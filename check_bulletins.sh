#!/usr/bin/env bash
set -eu
unset DATABASE_URL
export DEMO=0 PULSE_DB_MODE=local ADMIN_TOKEN="$(python -c 'import secrets;print(secrets.token_hex(32))')" DATA_DIR="$(mktemp -d)"
python - <<'PY'
import worker as w
w.init()
w.fetch=lambda _: '<a href="/Download/Notice/sample.pdf">Entrance examination schedule and admit card update</a>'
assert w.poll('NTA')==1
PY
python -m uvicorn api:app &
a=$!
(cd web;exec node node_modules/next/dist/bin/next start -H 127.0.0.1)&
b=$!
trap 'kill "$a" "$b" || true' EXIT
sleep 2
kill -0 "$a" "$b"
python - <<'PY'
from playwright.sync_api import sync_playwright,expect
import os
base="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox"])
    page=b.new_page()
    page.set_default_timeout(6000)
    page.goto(base,wait_until="networkidle")
    expect(page.get_by_text("Auto-published",exact=True)).to_be_visible()
    page.locator(".row a").first.click()
    expect(page.get_by_text("Official PDF 1",exact=False)).to_be_visible()
    url=page.url
    page.goto(base+"/admin",wait_until="networkidle")
    page.get_by_label("Reviewer token").fill(os.environ["ADMIN_TOKEN"])
    page.get_by_text("Sign in",exact=True).click()
    page.get_by_label("Decision status").select_option("automatic")
    page.get_by_role("button",name="Find notices").click()
    for w in [320,1366]:
        page.set_viewport_size({"width":w,"height":860})
        page.locator(".queueListing").screenshot(path=f"/tmp/remove-{w}.png")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.on("dialog",lambda d:d.accept())
    for action,hidden in [("Remove from website",True),("Restore notice",False)]:
        page.get_by_role("button",name=action).click()
        expect(page.locator(".queueListing")).to_have_count(0)
        for path in [base,base+"/feed.xml",base+"/sitemap.xml"]:
            assert (url.split("/")[-1] in page.request.get(path).text())!=hidden
        assert ("Notice history" in page.request.get(url).text())!=hidden
        if hidden:
            page.get_by_label("Decision status").select_option("withdrawn")
            page.get_by_role("button",name="Find notices").click()
    b.close()
    print("Bulletin UI PASS")
PY
