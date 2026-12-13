import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--no-sandbox"],
    )
    page = b.new_page()
    page.set_default_timeout(5000)
    base = "http://127.0.0.1:3000"
    page.on("pageerror", lambda e: print("error", e))
    for w in (1366, 768, 390, 320):
        page.set_viewport_size({"width": w, "height": 900})
        page.goto(base, wait_until="networkidle")
        print(w, page.title(), page.locator("body").inner_text()[:120])
        page.screenshot(path=f"/tmp/{w}.png")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.evaluate(
            """[...document.querySelectorAll(".tabs button")].every(el=>el.scrollWidth<=el.clientWidth+1)"""
        )
        expect(page.locator(".row")).to_have_count(7)
    page.get_by_text("Filters", exact=True).click()
    page.get_by_label("All boards").select_option("BPSC")
    expect(page.locator(".row")).to_have_count(3)
    page.get_by_label("All boards").select_option("")
    page.get_by_label("Applications").select_option("Open")
    expect(page.locator(".row")).to_have_count(3)
    page.get_by_text("Clear filters").click()
    page.locator(".row a").first.click()
    expect(page.get_by_text("Deadline changed")).to_be_visible()
    page.goto(base, wait_until="networkidle")
    page.get_by_label("Search notices").fill("xyz")
    expect(page.locator(".empty")).to_be_visible()
    page.get_by_label("Search notices").fill("engineer")
    expect(page.locator(".row")).to_have_count(1)
    page.locator(".mark").first.click()
    page.locator(".saved").click()
    expect(page.locator(".row")).to_have_count(1)
    page.locator(".row a").first.click()
    expect(page.get_by_text("Notice history")).to_be_visible()
    page.goto(base + "/admin", wait_until="networkidle")
    page.get_by_label("Reviewer token").fill(os.environ["ADMIN_TOKEN"])
    page.get_by_text("Sign in").click()
    expect(page.locator(".item")).to_have_count(10)
    for width in (390, 1366):
        page.set_viewport_size({"width": width, "height": 900})
        page.screenshot(path=f"/tmp/admin-{width}.png")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator(".item").filter(has_text="Rejectable sample").click()
    page.get_by_role("button", name="Reject", exact=True).click()
    expect(page.locator(".item").filter(has_text="Rejectable sample")).to_be_disabled()
    page.locator(".item").first.click()
    page.get_by_label("Canonical slug").fill("bpsc-qa-sample")
    page.get_by_role("checkbox").check()
    page.get_by_text("Approve and publish").click()
    expect(page.get_by_text("Notice queue")).to_be_visible()
    page.goto(base + "/exam/bpsc-qa-sample")
    expect(page.get_by_text("Notice history")).to_be_visible()
    page.goto(base + "/admin", wait_until="networkidle")
    page.get_by_label("Reviewer token").fill(os.environ["ADMIN_TOKEN"])
    page.get_by_text("Sign in").click()
    page.get_by_label("Find notices").fill("bpsc-qa-sample")
    page.get_by_role("button", name="Find notices").click()
    expect(page.locator(".item")).to_have_count(1)
    page.on("dialog", lambda d: d.accept())
    for action, reason in [
        ("Withdraw exam", "Checking date"),
        ("Restore exam", "Confirmed date"),
    ]:
        page.locator(".item").first.click()
        page.get_by_label("Decision reason").fill(reason)
        page.get_by_role("button", name=action).click()
        expect(page.get_by_text("Notice queue")).to_be_visible()
        r = page.request.get(base + "/exam/bpsc-qa-sample")
        assert ("Notice history" in r.text()) == (action == "Restore exam")
    print("UI PASS")
    b.close()
