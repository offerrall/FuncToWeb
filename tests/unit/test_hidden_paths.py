"""Visibility paths resolve against the same plan served to the browser."""
import json
from dataclasses import dataclass


@dataclass
class Config:
    token: str
    name: str = "Demo"


def test_nested_prefill_and_hidden_survive_http_opening(client_factory, plan_of_page):
    def save(config: Config) -> str:
        return config.token + ":" + config.name

    client = client_factory([save])
    values = {"config": {"token": "abc", "name": "Demo"}}
    response = client.get("/save/", params={
        "prefill": json.dumps(values), "hidden": json.dumps(["config.token"]),
    })
    assert response.status_code == 200
    assert plan_of_page(response.text)["fields"][0]["default"] == values["config"]
    assert '["config.token"]' in response.text
    invoked = client.post("/save/invoke", json=values)
    assert invoked.status_code == 200
    assert "abc:Demo" in invoked.text
