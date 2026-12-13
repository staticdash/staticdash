"""Exercise the generated navigation in real browsers, without CDN access."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from staticdash import Dashboard, Page


def export_fixture(out):
    dash = Dashboard("Sidebar regression")
    overview = Page("overview", "Overview")
    overview.add_text("Dashboard overview")
    dash.add_page(overview)
    group = Page("group", "Group landing page")
    group.add_text("Parent content remains a real page.")
    nested = Page("nested", "Nested section")
    nested.add_subpage(Page("child", "Deep child page"))
    group.add_subpage(nested)
    dash.add_page(group)
    for i in range(28):
        dash.add_page(Page(f"appendix-{i}", f"Appendix {i}"))
    dash.publish(out)


def check_sidebar(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 620})
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url + "index.html")
    first = page.locator('details[data-page-slug="group"]')
    second = page.locator('details[data-page-slug="nested"]')
    group_arrow = first.locator(":scope > summary")
    nested_arrow = second.locator(":scope > summary")
    child = page.get_by_role("link", name="Deep child page")
    expect(child).to_be_hidden()
    before_url = page.url
    group_arrow.get_by_text("Group landing page", exact=True).click()
    assert page.url == before_url, "tapping a group title navigated away"
    nested_arrow.click()
    expect(child).to_be_visible()
    # Repeated nested and parent expansion should not strand the current group.
    for _ in range(3):
        group_arrow.click()
        expect(child).to_be_hidden()
        group_arrow.click()
        expect(child).to_be_visible()
    nested_arrow.click()
    expect(child).to_be_hidden()
    nested_arrow.click()
    expect(child).to_be_visible()
    child.click()
    expect(page.get_by_role("link", name="Deep child page")).to_have_attribute("aria-current", "page")
    expect(first).to_have_attribute("open", "")
    expect(second).to_have_attribute("open", "")
    group_arrow.click()
    expect(child).to_be_hidden()
    page.reload()
    expect(child).to_be_hidden()
    group_arrow.click()
    expect(child).to_be_visible()
    page.get_by_role("link", name="Open Group landing page").click()
    expect(page.locator("#content")).to_contain_text("Parent content remains a real page.")
    nav = page.locator("#sidebar-scroll")
    footer = nav.locator("#sidebar-attribution")
    before = footer.bounding_box()
    nav.evaluate("(el) => { el.scrollTop = el.scrollHeight; }")
    end = page.get_by_role("link", name="Appendix 27").bounding_box()
    after = footer.bounding_box()
    assert end["y"] + end["height"] <= after["y"], "last link overlaps the attribution"
    assert after["y"] < before["y"], "attribution should scroll with the list"
    assert after["y"] + after["height"] <= nav.bounding_box()["y"] + nav.bounding_box()["height"]
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert not errors, errors
    page.close()


def main():
    with TemporaryDirectory() as out:
        export_fixture(Path(out))
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=out)) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as playwright:
                    for browser_type in (playwright.chromium, playwright.webkit):
                        browser = browser_type.launch()
                        for width in (390, 1280):
                            check_sidebar(browser, f"http://127.0.0.1:{server.server_port}/", width)
                        # The native disclosure still works if the consumer disables JS.
                        offline = browser.new_page(java_script_enabled=False)
                        offline.goto(Path(out, "index.html").as_uri())
                        offline.locator('details[data-page-slug="group"] > summary').click()
                        expect(offline.get_by_text("Nested section", exact=True)).to_be_visible()
                        browser.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
