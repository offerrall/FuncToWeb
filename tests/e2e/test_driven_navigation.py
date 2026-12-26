from typing import Annotated
import json

import pytest

from func_to_web import Download

pytestmark = [pytest.mark.browser, pytest.mark.slow]

TEXT = "#result .ftw-output-text .ftw-output-value"




def edit_product(product_id: int, name: str = "x", note: str = "") -> str:
    """Edits a product."""
    return f"{product_id}:{name}:{note}"


def select_product(product_id: int = 7) -> dict:
    """Selects a product."""
    return {"product_id": product_id, "type": "form", "href": "../edit_product/"}


def pack(seed: int = 3) -> Annotated[bytes, Download("out.txt")]:
    """Packs a file."""
    return b"z" * seed


SPACE = [select_product, edit_product, pack]


def field_input(page, label):
    return page.locator(f".pth-field:has(label:text-is('{label}')) input")


@pytest.mark.parametrize("prefix", ["", "/tools"])
def test_business_data_cannot_trigger_navigation(open_page, prefix):
    page = open_page(SPACE, "select_product", prefix=prefix)
    url = page.url
    page.click("#submit")
    page.wait_for_selector(TEXT)
    assert json.loads(page.text_content(TEXT)) == select_product()
    assert page.url == url


def test_a_download_output_is_a_working_link(open_page):
    page = open_page(SPACE, "pack")

    page.click("#submit")
    page.wait_for_selector("#result .ftw-output-download a")

    link = page.locator("#result .ftw-output-download a")

    assert link.get_attribute("download") == "out.txt"

    with page.expect_download() as caught:
        link.click()

    download = caught.value

    assert download.suggested_filename == "out.txt"

    stored = download.path()

    assert stored.read_bytes() == b"zzz"


def test_the_download_link_survives_a_second_run(open_page):
    page = open_page(SPACE, "pack")

    for expected in (b"zzz", b"zzzzz"):
        field_input(page, "Seed").fill(str(len(expected)))
        page.click("#submit")
        page.wait_for_selector("#result .ftw-output-download a")

        with page.expect_download() as caught:
            page.click("#result .ftw-output-download a")

        assert caught.value.path().read_bytes() == expected
