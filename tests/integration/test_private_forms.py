from dataclasses import dataclass
import json
from typing import Annotated

import pytest
from starlette.exceptions import HTTPException

from func_to_web import IsPassword, Min, Read, Rows, WebFunction, page_of


Key = Annotated[str, IsPassword(), Rows(4), Min(3)]
EXAMPLE = "sample-value-only"


@dataclass
class Credentials:
    key: Key


def save(name: str, keys: list[Credentials]) -> bool:
    print(keys)
    return bool(keys)


async def reject(value: Key) -> bool:
    print(value)
    raise HTTPException(409, value, headers={"X-Reason": value})


def test_private_parameters_are_input_only():
    def output() -> list[Credentials]:
        return []

    def default(value: Key = EXAMPLE) -> bool:
        return True

    with pytest.raises(TypeError, match="input-only"):
        WebFunction(output)
    with pytest.raises(TypeError, match="non-empty default"):
        WebFunction(default)
    with pytest.raises(TypeError, match="passwords"):
        Read(reject)
    with pytest.raises(ValueError, match="prefill"):
        page_of(WebFunction(save), prefill={"keys": [Credentials(EXAMPLE)]})
    with pytest.raises(ValueError, match="manual"):
        page_of(WebFunction(save), autorun=True)


@pytest.mark.parametrize("endpoint", ["invoke", "invoke-stream"])
def test_secrets_are_not_diagnostics(client_factory, capsys, endpoint):
    client = client_factory([save, reject], capture_prints=True)
    data = {"name": "sample", "keys": [{"key": EXAMPLE}]}
    ok = client.post(f"/save/{endpoint}", json=data)
    failure = client.post(f"/reject/{endpoint}", json={"value": EXAMPLE})
    invalid = client.post(f"/reject/{endpoint}", json={"value": [EXAMPLE]})
    for response in (ok, failure, invalid):
        assert response.headers["cache-control"] == "no-store"
        assert EXAMPLE not in str(response.headers)
        assert EXAMPLE not in response.text
        assert "event: print" not in response.text
    assert "true" in ok.text
    assert "409" in failure.text and "Private request failed" in failure.text
    assert "422" in invalid.text and "Private request failed" in invalid.text
    assert EXAMPLE not in capsys.readouterr().out
    for headers in ({"Origin": "https://example.org"}, {"Origin": "null"},
                    {"Sec-Fetch-Site": "cross-site"}):
        assert client.post(f"/save/{endpoint}", json=data, headers=headers).status_code == 403


def test_private_form_openings(client_factory):
    client = client_factory(save)
    for url in ("/", "/save/"):
        headers = client.get(url).headers
        assert headers["content-security-policy"] == "frame-ancestors 'self'"
        assert headers["referrer-policy"] == "no-referrer"
    assert client.get("/save/", params={"prefill": '{"name":"example"}'}).status_code == 200
    assert client.get("/save/", params={"autorun": "1"}).status_code == 400
    result = client.get("/save/", params={"prefill": json.dumps({"keys": [{"key": EXAMPLE}]})})
    assert result.status_code == 400 and EXAMPLE not in result.text
    assert EXAMPLE not in client.get("/doc/save").text
    assert "Private inputs (keys)" in client.get("/doc").text


@pytest.mark.parametrize("capture", [False, True])
def test_private_output_validation_does_not_expose_values(client_factory, capsys, capture):
    def invalid_result(token: Key | None = None) -> int:
        print(token)
        return token

    client = client_factory(invalid_result, capture_prints=capture)
    response = client.post("/invalid_result/invoke", json={"token": EXAMPLE})
    assert response.status_code == 500
    assert response.json() == {"error": "Private request failed", "phase": "output", "status": 500}
    assert EXAMPLE not in capsys.readouterr().out
