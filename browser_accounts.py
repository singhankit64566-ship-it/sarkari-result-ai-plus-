"""Exercise real Next and Supabase client against disposable local fixtures."""

import json
import os
import subprocess
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

origin = "https://aaaaaaaaaaaaaaaaaaaa.supabase.co"
base = "http://127.0.0.1:3000"
user = {"id": str(uuid.uuid4()), "email": "student@example.invalid", "identities": []}
rows = {}
errors = []


class Catalog(BaseHTTPRequestHandler):
    def do_GET(self):
        notice = {
            "id": "1",
            "slug": "test-only",
            "name": "Test exam",
            "title": "Test exam",
            "org": "SSC",
            "stage": "Jobs",
            "facts": {},
            "links": [],
            "ts": int(time.time()),
            "success": None,
        }
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"demo": False, "items": [[notice]]}).encode())


def mock(route):
    req = route.request
    url = urlparse(req.url)
    if req.url.startswith(base + "/"):
        return route.continue_()
    if not req.url.startswith(origin + "/"):
        return route.abort()
    method = req.method
    if url.path.endswith("/token"):
        return route.fulfill(
            json={
                "user": user,
                "access_token": "fixture",
                "refresh_token": "mock",
                "token_type": "bearer",
                "expires_in": 3600,
            }
        )
    if url.path.endswith(("/signup", "/user")):
        return route.fulfill(json=user)
    if url.path.endswith("/logout"):
        return route.fulfill(status=204)
    assert url.path == "/rest/v1/pulse_applications"
    if method == "GET":
        return route.fulfill(json=list(rows.values()))
    if method == "POST":
        row = dict(req.post_data_json, revision=str(uuid.uuid4()))
        rows[row["slug"]] = row
    else:
        filters = parse_qs(url.query)
        assert filters["student_id"] == ["eq." + user["id"]]
        slug = filters["slug"][0][3:]
        row = rows[slug]
        if filters["revision"] != ["eq." + row["revision"]]:
            return route.fulfill(status=406, json={"message": "No matching revision"})
        if method == "PATCH":
            row.update(req.post_data_json)
        else:
            assert method == "DELETE"
            del rows[slug]
    return route.fulfill(json=row)


def check(p):
    browser = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"]
    )
    page = browser.new_page(viewport={"width": 320, "height": 900})
    page.route("**/*", mock)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.set_default_timeout(6000)
    page.goto(base, wait_until="networkidle")
    page.locator(".mark").first.click()
    page.locator(".saved").click()
    page.locator(".account summary").click()
    page.get_by_text("Register", exact=True).click()
    for action in ["Create account", "Sign in"]:
        page.get_by_label("Email", exact=True).fill(user["email"])
        page.get_by_label("Password", exact=True).fill(str(uuid.uuid4()))
        page.get_by_role("button", name=action, exact=True).click()
        if action == "Create account":
            expect(page.get_by_text("Check your inbox", exact=False)).to_be_visible()
    expect(page.get_by_text("Account bookmarks", exact=False)).to_be_visible()
    expect(page.locator(".row")).to_have_count(0)
    page.goto(base, wait_until="networkidle")
    page.locator(".mark").first.click()
    expect(page.locator(".mark").first).to_have_attribute("aria-pressed", "true")
    page.locator(".saved").click()
    select = page.get_by_label("My status for Test exam")
    select.select_option("Applied")
    expect(select).to_be_enabled()
    page.reload(wait_until="networkidle")
    expect(select).to_have_value("Applied")
    for width in (320, 1366):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator(".account").screenshot(path=f"/tmp/account-{width}.png")
    rows["test-only"].update(status="Preparing", revision=str(uuid.uuid4()))
    select.select_option("Interested")
    expect(page.get_by_text("Change not confirmed", exact=False)).to_be_visible()
    page.get_by_text("Refresh saved").click()
    expect(select).to_have_value("Preparing")
    page.locator(".mark").first.click()
    expect(page.locator(".row")).to_have_count(0)
    page.get_by_text("Sign out", exact=True).click()
    expect(select).to_have_value("Interested")
    assert not rows and not errors, errors
    browser.close()
    print("Student account browser checks passed")


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8000), Catalog) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with subprocess.Popen(
            ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1"],
            cwd="web",
            env=dict(
                os.environ,
                STUDENT_SUPABASE_URL=origin,
                STUDENT_PUBLISHABLE_KEY="sb_publishable_fixtureonly",
                API_ORIGIN="http://127.0.0.1:8000",
            ),
        ) as proc:
            try:
                time.sleep(2)
                assert proc.poll() is None
                with sync_playwright() as p:
                    check(p)
            finally:
                proc.terminate()
                server.shutdown()
