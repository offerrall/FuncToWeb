from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any

import pytest

from func_to_web import Download, FileHint, Image, Min, ReturnContractError, Table, WebFunction
from pytypehint import type_of


@dataclass
class Row:
    count: Annotated[int, Min(0)]
    stamp: datetime


def parser(hint):
    def operation() -> hint:
        raise AssertionError("registration must never execute user code")

    return WebFunction(operation).return_parser


def test_registration_requires_an_explicit_return():
    def missing():
        pass

    with pytest.raises(ReturnContractError, match="missing return annotation"):
        WebFunction(missing)


@pytest.mark.parametrize("hint", [
    Any, object, list, tuple, Path, bytes, dict[str, int],
    Annotated[str, "mystery"], Annotated[bytes, Download()],
    Annotated[str, Download("x")], Annotated[Path, Image()],
    Annotated[bytes, Download("x"), Image()], Annotated[list[bytes], Download("x")],
    Annotated[list[dict], Table()], Annotated[list[int], Table()],
    list[Annotated[Row, Table()]], list[Annotated[bytes, Download("x")]],
    Annotated[Row, Table()], Annotated[str, FileHint()],
])
def test_bad_declarations_fail_before_serving(hint):
    with pytest.raises(TypeError):
        parser(hint)


@pytest.mark.parametrize("hint,value", [
    (None, 0), (str, b"a"), (int, True), (bool, 1), (int, 2**53),
    (float, float("inf")), (dict, {1: "not a string"}),
    (dict, {"inner": [object()]}), (dict, {"bad": "\ud800"}),
    (dict, {"not": (1,)}), (dict, {"number": float("nan")}),
    (dict, {"when": datetime.now()}), (list[dict], [1]),
    (list[str], ["x", 1]), (tuple[int, ...], [1]), (tuple[int, str], (1,)),
    (Annotated[int, Min(1)], 0), (list[Row], [Row(-1, datetime.now())]),
    (Annotated[bytes, Image()], b"not png"),
    (Annotated[Path, Download()], "file.txt"),
])
def test_wrong_values_cannot_be_published(hint, value):
    with pytest.raises(ReturnContractError):
        parser(hint).encode(value)


@pytest.mark.parametrize("hint,value", [
    (None, None), (bool, False), (int, 0), (str, ""), (dict, {}),
    (list[dict], []), (list[dict], [{"type": "form", "error": 1}]),
    (list[list[str]], [["foo"], [], ["bar"]]),
])
def test_ordinary_results_keep_their_shape(hint, value):
    assert parser(hint).encode(value) == value


def test_explicit_table_uses_the_same_schema_and_data_even_when_empty():
    p = parser(Annotated[tuple[Row, ...], Table()])
    assert p.document["columns"] == ["count", "stamp"]
    assert p.document["data"] == type_of(tuple[Row, ...]).to_dict()
    assert p.encode(()) == []
    when = datetime(2026, 12, 1, 10, 5, 6, 77, tzinfo=timezone.utc)
    assert p.encode((Row(7, when),)) == [{"count": 7, "stamp": when.isoformat()}]


def test_ambiguous_numbers_follow_the_core():
    for value in (1, 1.0):
        wire = parser(int | float).encode(value)
        assert wire == type_of(int | float).encode(value)
        assert type(type_of(int | float).decode(wire)) is type(value)


@pytest.mark.parametrize("filename", ["", ".", "..", "a/b", "a\\b", "\0", "CON", "a" * 256])
def test_invalid_static_names_fail_before_serving(filename):
    with pytest.raises(ValueError):
        Download(filename)


def test_validate_all_file_names_before_storing_any(returns_dir):
    mark = Download(lambda _, i: "ok.txt" if i == 0 else "../bad")
    with pytest.raises(ReturnContractError):
        parser(Annotated[list[bytes], mark]).encode([b"one", b"two"])
    assert not list(returns_dir.iterdir())


def test_each_file_keeps_its_name_and_bytes(tmp_path, returns_dir):
    source = tmp_path / "report #1.txt"
    source.write_bytes(b"report")
    files = parser(Annotated[list[Path], Download()]).encode([source], "/tools")
    assert len(files) == 1
    assert files[0]["filename"] == source.name
    assert files[0]["url"].startswith("/tools/returns/")
    assert "%23" in files[0]["url"]
    assert (returns_dir / files[0]["reference"]).read_bytes() == b"report"


def test_shared_children_are_valid_but_cycles_identify_their_path():
    value = {"items": []}
    p = parser(list[dict])
    assert p.encode([value, value]) == [{"items": []}, {"items": []}]
    value["items"].append(value)
    with pytest.raises(ReturnContractError, match=r"result\[0\]\.items\[0\]: circular reference"):
        p.encode([value])
