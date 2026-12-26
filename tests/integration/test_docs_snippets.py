"""Run the public examples exactly as shown in the 3.0 docs."""

import re
from pathlib import Path

import pytest
from starlette.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("document,path,expected", [
    ("README.md", "/stock?minimum=5", [{"name": "birch", "units": 12}]),
    ("docs/http.md", "/programs/shop/history?since=2026-01-02",
     {"name": "shop", "since": "2026-01-02"}),
    ("docs/outputs.md", "/lots/invoke", []),
])
def test_documented_contract(document, path, expected):
    text = (ROOT / document).read_text(encoding="utf-8")
    code = re.search(r"```python\n(.*?)```", text, re.S).group(1)
    namespace = {"__name__": __name__}
    exec(compile(code, document, "exec"), namespace)
    with TestClient(namespace["app"]) as client:
        response = client.post(path, json={}) if path.endswith("/invoke") else client.get(path)
        assert response.status_code == 200
        assert response.json() == expected
        if document == "README.md":
            assert client.post("/total/invoke", json={"units": 3, "price": 2.5}).json() == 7.5
        if document == "docs/outputs.md":
            file = client.post("/report/invoke", json={}).json()
            assert client.get(file["url"]).content == b"units,made\n"
