from typing import Annotated

import pytest

from func_to_web import IsPassword, Rows


pytestmark = [pytest.mark.browser, pytest.mark.slow]


def test_password_submission_and_clear(open_page):
    received = []

    def save(password: Annotated[str, IsPassword()],
             key: Annotated[str, IsPassword(), Rows(4)]) -> bool:
        received.append((password, key))
        print(key)
        return True

    page = open_page(save, "save")
    single = page.locator("input[type=password]")
    multi = page.locator("textarea")
    assert multi.evaluate("el => getComputedStyle(el).webkitTextSecurity") == "disc"
    single.fill("single-example")
    multi.fill("sample-key\nline two\n")
    with page.expect_request("**/invoke-stream") as sent:
        page.locator("#submit").click()
    assert sent.value.method == "POST"
    assert "sample-key" not in sent.value.url
    page.locator("#result").get_by_text("true").wait_for()
    assert received == [("single-example", "sample-key\nline two\n")]
    assert single.input_value() == multi.input_value() == ""
    assert "sample-key" not in page.locator("body").inner_text()


def test_private_modal_returns_only_the_result(page, app_factory, live_server):
    from starlette.responses import HTMLResponse

    def save(key: Annotated[str, IsPassword(), Rows(4)]) -> bool:
        print(key)
        return key == "line one\nline two"

    app = app_factory(save)
    app.add_route("/host", lambda request: HTMLResponse("<div></div>"))
    page.goto(f"{live_server(app)}/host")
    page.evaluate("""async () => {
        window.messages = [];
        addEventListener("message", e => messages.push(e.data));
        const sdk = await import("/static/sdk.js");
        window.modal = sdk.openModal("/save", { closeOnResult: true });
    }""")
    child = page.frame_locator("iframe")
    child.locator("textarea").fill("line one\nline two")
    child.locator("#submit").click()
    page.wait_for_function("() => messages.some(m => m.kind === 'result')")
    assert page.evaluate("modal.closed") == {"completed": True, "result": True}
    assert "line one" not in page.evaluate("JSON.stringify(messages)")
