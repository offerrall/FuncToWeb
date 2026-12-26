import pytest

pytestmark = [pytest.mark.browser, pytest.mark.slow]

TABLE = "#result .ftw-output-table table"

IMAGE = "#result .ftw-output-image img"

TEXT = "#result .ftw-output-text .ftw-output-value"

from dataclasses import dataclass
from io import BytesIO
from typing import Annotated
from func_to_web import Table, Image
from PIL import Image as PNG


@dataclass
class Row:
    a: int
    b: str


def as_table(rows: int = 2) -> Annotated[list[Row], Table()]:
    return [Row(n, "x") for n in range(rows)]


def as_image(size: int = 4) -> Annotated[bytes, Image()]:
    buffer = BytesIO()
    PNG.new("RGB", (size, size), (10, 20, 30)).save(buffer, "PNG")
    return buffer.getvalue()


def as_several(size: int = 3) -> list[int]:
    return list(range(size))


SPACE = [as_table, as_image, as_several]


def test_a_table_is_drawn_with_headers_and_rows(open_page):
    page = open_page(SPACE, "as_table")

    page.click("#submit")
    page.wait_for_selector(TABLE)

    assert page.locator(f"{TABLE} thead th").all_text_contents() == ["a", "b"]
    assert page.locator(f"{TABLE} tbody tr").count() == 2
    assert page.locator(f"{TABLE} tbody tr").first.text_content() == "0x"


def test_the_table_csv_button_downloads_the_same_data(open_page):
    page = open_page(SPACE, "as_table")

    page.click("#submit")
    page.wait_for_selector(TABLE)

    with page.expect_download() as caught:
        page.click("#result .ftw-output-table .ftw-action:last-child")

    download = caught.value

    assert download.suggested_filename == "table.csv"
    assert download.path().read_text(encoding="utf-8").splitlines() == [
        "a,b", "0,x", "1,x",
    ]


def test_an_image_is_drawn_from_the_return_url(open_page):
    page = open_page(SPACE, "as_image")

    page.click("#submit")
    page.wait_for_selector(IMAGE)

    assert "/returns/" in page.get_attribute(IMAGE, "src")
    page.wait_for_function("() => document.querySelector('img.ftw-output-img').naturalWidth === 4")
    assert page.evaluate(
        "() => { const img = document.querySelector("
        "'#result .ftw-output-image img'); "
        "return img.complete && img.naturalWidth; }") == 4


def test_a_list_is_one_value(open_page):
    page = open_page(SPACE, "as_several")
    page.click("#submit")
    page.wait_for_selector(TEXT)
    assert page.locator("#result > .ftw-output").count() == 1
    assert page.text_content(TEXT) == "[\n  0,\n  1,\n  2\n]"


def test_a_second_run_replaces_every_output(open_page):
    page = open_page(SPACE, "as_table")

    page.click("#submit")
    page.wait_for_selector(TABLE)

    page.locator(".pth-field:has(label:text-is('Rows')) input").fill("4")
    page.click("#submit")
    page.wait_for_function(
        "() => document.querySelectorAll("
        "'#result .ftw-output-table tbody tr').length === 4")

    assert page.locator("#result > .ftw-output").count() == 1
