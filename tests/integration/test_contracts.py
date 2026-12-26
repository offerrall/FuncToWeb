from datetime import date, datetime
from typing import Annotated

import pytest
from starlette.exceptions import HTTPException

from func_to_web import Download, FileHint, Min, Read, app_of, page_of


def history(name: str, count: Annotated[int, Min(1)] = 2,
            live: bool = True, since: date | None = None) -> dict:
    return {"name": name, "count": count, "live": live,
            "since": since.isoformat() if since else None}


def stamp(value: datetime) -> datetime:
    return value


def test_reads_and_forms_share_discovery_and_contracts(client_factory):
    read = Read(history, path="/programs/{name}/history")
    client = client_factory([read, stamp], prefix="/tools")
    assert "/programs/{name}/history" in client.get("/tools/doc").text
    doc = client.get("/tools/doc/history").json()
    assert doc["method"] == "GET"
    assert doc["locations"] == {"name": "path", "count": "query", "since": "query", "live": "query"}
    assert doc["input"]["params"][1]["default"] == 2
    assert doc["output"]["data"]["kind"] == "object"
    post = client.get("/tools/doc/stamp").json()
    assert post["method"] == "POST"
    assert post["input"]["kind"] == "signature"
    assert post["output"]["data"]["shape"] == [{"type": "datetime"}]
    assert client.get("/tools/doc/not_here").status_code == 404
    assert client.post("/tools/history/invoke", json={}).status_code == 404
    assert client.get("/tools/history/").status_code == 404
    with pytest.raises(ValueError, match="no form"):
        page_of(read)
    path = "/tools/programs/hello%20world/history"
    assert client.get(path).json() == history("hello world")
    assert client.get(path + "?count=7&live=false&since=2026-02-04").json() == history(
        "hello world", 7, False, date(2026, 2, 4)
    )


@pytest.mark.parametrize("query", [
    "count=false", "count=1.5", "count=0", "count=abc", "count=1&count=2",
    "name=another", "extra=1", "live=0", "live=True", "since=invalid",
])
def test_invalid_reads_fail_before_execution(client_factory, query):
    client = client_factory(Read(history, path="/programs/{name}"))
    response = client.get("/programs/foo?" + query)
    assert response.status_code == 422
    assert response.json()["phase"] == "input"


@pytest.mark.parametrize("path", [
    "/", "/doc/foo", "/static/x", "/upload", "/returns/{name}", "/what/{a}",
    "/x/{name}/{name}", "/../x", "/x//y", "/x/{name:int}", "x", "/{name}",
])
def test_invalid_read_paths_are_refused(path):
    with pytest.raises(ValueError):
        Read(history, path=path)


def test_overlapping_reads_are_rejected():
    with pytest.raises(ValueError, match="overlapping"):
        app_of([Read(history, path="/items/{name}"), Read(stamp, path="/items/all")])


def test_complex_and_file_get_parameters_refused():
    def accept_file(doc: Annotated[str, FileHint()]) -> None:
        pass

    def batch(names: list[str]) -> None:
        pass

    for fn in (accept_file, batch):
        with pytest.raises(TypeError):
            Read(fn)


def test_post_get_stream_and_contract_use_the_same_datetime(client_factory, sse):
    client = client_factory([stamp, Read(stamp, slug="read")])
    body = {"value": "2026-03-15T12:31:10.123456+05:30"}
    assert client.get("/read", params=body).json() == body["value"]
    assert client.post("/stamp/invoke", json=body).json() == body["value"]
    assert sse(client.post("/stamp/invoke-stream", json=body).text)[-1] == ("result", body["value"])


def test_http_errors_from_reads_actions_and_streams(client_factory, sse):
    def lookup() -> str:
        raise HTTPException(404, "Program not found")

    async def save() -> None:
        raise HTTPException(503, "Busy", headers={"Retry-After": "30"})

    client = client_factory([Read(lookup), save])
    get = client.get("/lookup")
    assert get.status_code == 404
    assert get.json() == {"error": "Program not found", "phase": "execution", "status": 404}
    post = client.post("/save/invoke", json={})
    assert post.status_code == 503
    assert post.headers["retry-after"] == "30"
    assert post.json() == {"error": "Busy", "phase": "execution", "status": 503}
    stream = client.post("/save/invoke-stream", json={})
    assert stream.status_code == 200
    assert sse(stream.text)[-1] == ("error", post.json())


@pytest.mark.parametrize("status", [200, 307, 600])
def test_raised_exceptions_cannot_signal_success_or_redirect(client_factory, status):
    def fail() -> None:
        raise HTTPException(status, "Invalid")

    response = client_factory(fail).post("/fail/invoke", json={})
    assert response.status_code == 500
    assert response.json()["status"] == 500


def test_an_error_shaped_object_is_ordinary_data(client_factory, sse):
    def data() -> dict:
        return {"error": "value", "status": 500, "result": [], "type": "form", "href": "/next"}

    client = client_factory(data)
    assert client.post("/data/invoke", json={}).json() == data()
    assert sse(client.post("/data/invoke-stream", json={}).text)[-1] == ("result", data())


def test_stored_defaults_are_references_in_the_machine_contract(client_factory, stored_file, uploads_dir):
    path = uploads_dir / stored_file(name="demo.txt", data=b"foo")

    def read(file: Annotated[str, FileHint()] = str(path)) -> str:
        return "ok"

    doc = client_factory(read).get("/doc/read")
    assert str(path) not in doc.text
    assert doc.json()["input"]["params"][0]["default"] == "demo.txt"


def test_file_outputs_do_not_enable_uploads(client_factory):
    def report() -> Annotated[bytes, Download("report.txt")]:
        return b"ok"

    client = client_factory(report, prefix="/space")
    assert client.post("/space/upload", content=b"test").status_code == 404
    data = client.post("/space/report/invoke", json={}).json()
    assert client.get(data["url"]).content == b"ok"
