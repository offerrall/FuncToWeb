"""One declared return per function. Presentation is chosen at registration."""

import math
from collections.abc import Callable
from dataclasses import dataclass, fields, is_dataclass
from functools import cached_property
from pathlib import Path
from typing import Annotated, Any, get_args, get_origin, get_type_hints
from urllib.parse import quote

from pytypehint import Value, type_of

from func_to_web.web.references import FILENAME_LIMIT, segment_of
from func_to_web.web.returned_files import store


class ReturnContractError(TypeError):
    """The return declaration or the returned value breaks its contract."""


@dataclass(frozen=True)
class Download:
    """Expose a path or named bytes as a temporary download."""
    filename: str | Callable[[Any, int], str] | None = None

    def __post_init__(self) -> None:
        if isinstance(self.filename, str):
            segment_of(self.filename, FILENAME_LIMIT)
        elif self.filename is not None and not callable(self.filename):
            raise TypeError("Download.filename must be str, callable or None")


@dataclass(frozen=True)
class Image:
    """Preview PNG bytes in the generated page."""


@dataclass(frozen=True)
class Table:
    """Show a sequence of typed rows as a table in the generated page."""


def _json(value: Any, path: str = "result", active: set[int] | None = None) -> None:
    """Check JSON without the implicit key, tuple and numeric conversions of json.dumps."""
    if type(value) in (dict, list):
        if active is None:
            active = set()
        if id(value) in active:
            raise ReturnContractError(f"{path}: circular reference")
        active.add(id(value))
        if type(value) is dict:
            for key, child in value.items():
                if type(key) is not str:
                    raise ReturnContractError(f"{path}: expected string keys")
                key.encode()
                _json(child, f"{path}.{key}", active)
        else:
            for index, item in enumerate(value):
                _json(item, f"{path}[{index}]", active)
        active.remove(id(value))
    elif type(value) is str:
        value.encode()
    elif type(value) is float and not math.isfinite(value):
        raise ReturnContractError(f"{path}: expected a finite number")
    elif type(value) is int and abs(value) >= 2**53:
        raise ReturnContractError(f"{path}: integer outside JavaScript's safe range")
    elif value is not None and type(value) not in (str, bool, int, float):
        raise ReturnContractError(f"{path}: unexpected {type(value).__name__}")


def media_type(filename: str) -> str:
    return "image/png" if filename.lower().endswith(".png") else "application/octet-stream"


def _has_input_marker(value: Any, marker: str) -> bool:
    if isinstance(value, list):
        return any(_has_input_marker(item, marker) for item in value)
    if isinstance(value, dict):
        return ((value.get("type") == "str" and marker in value)
                or any(_has_input_marker(item, marker) for item in value.values()))
    return False


@dataclass(frozen=True)
class ReturnParser:
    view: str
    schema: Value | None = None
    columns: tuple[str, ...] = ()
    download: Download | None = None
    source: type | None = None
    collection: type | None = None

    @cached_property
    def document(self) -> dict[str, Any]:
        if self.schema is not None:
            data = self.schema.to_dict()
            if _has_input_marker(data, "is_password"):
                raise ReturnContractError("IsPassword is input-only")
            if _has_input_marker(data, "file_hint"):
                raise ReturnContractError("FileHint is input-only. Use Download for returned files")
        elif self.download:
            data = {"kind": "file", "fields": ["url", "filename", "reference", "media_type"],
                    "multiple": self.collection is not None}
        else:
            data = {"kind": "object", "multiple": self.collection is not None}
        return {"view": self.view, "data": data, "columns": list(self.columns)}

    def encode(self, value: Any, prefix: str = "") -> Any:
        try:
            if self.schema is not None:
                self.schema.validate(value)
                value = self.schema.encode(value)  # type: ignore[no-untyped-call]
            elif self.download is not None:
                value = self._publish(value, prefix)
            elif self.collection is list:
                if type(value) is not list or any(type(row) is not dict for row in value):
                    raise ReturnContractError("expected list[dict]")
            elif type(value) is not dict:
                raise ReturnContractError("expected dict")
            _json(value)
            return value
        except ReturnContractError:
            raise
        except (ValueError, TypeError, RecursionError) as error:
            raise ReturnContractError(str(error)) from error

    def _publish(self, value: Any, prefix: str) -> Any:
        assert self.download is not None and self.source is not None
        if self.collection is not None and type(value) is not self.collection:
            raise ReturnContractError(f"expected {self.collection.__name__} of files")
        values = [value] if self.collection is None else value
        names = []
        for i, item in enumerate(values):
            if not isinstance(item, self.source):
                raise ReturnContractError(f"expected {self.source.__name__}, got {type(item).__name__}")
            if self.view == "image" and (not isinstance(item, bytes) or not item.startswith(b"\x89PNG\r\n\x1a\n")):
                raise ReturnContractError("expected PNG bytes")
            if isinstance(item, Path) and not item.is_file():
                raise FileNotFoundError(f"File not found: {item.name}")
            name = self.download.filename
            if callable(name):
                name = name(item, i)
            if name is None and isinstance(item, Path) and self.download.filename is None:
                name = item.name
            if not isinstance(name, str):
                raise ReturnContractError("expected a filename")
            names.append(segment_of(name, FILENAME_LIMIT))
        files = []
        for source, filename in zip(values, names):
            reference = store(source, filename)
            files.append({"reference": reference, "filename": filename,
                          "media_type": media_type(filename),
                          "url": f"{prefix}/returns/{quote(reference, safe='')}"})
        return files[0] if self.collection is None else files


def parser_of(fn: Callable[..., Any]) -> ReturnParser:
    name = getattr(fn, "__name__", type(fn).__name__)
    hints = get_type_hints(fn, include_extras=True)
    if "return" not in hints:
        raise ReturnContractError(f"{name}: missing return annotation. Use -> None for no result")
    try:
        parser = _compile(hints["return"])
        _json(parser.document, "contract")
        return parser
    except (TypeError, ValueError) as error:
        raise ReturnContractError(f"{name}: {error}") from error


def _compile(hint: Any) -> ReturnParser:
    view = None
    if get_origin(hint) is Annotated:
        base, *metadata = get_args(hint)
        marks = [m for m in metadata if isinstance(m, (Download, Table, Image))]
        if len(marks) > 1:
            raise TypeError("only one return view is allowed")
        if marks:
            view = marks[0]
            other = [m for m in metadata if m is not view]
            hint = Annotated[tuple([base, *other])] if other else base
    origin, args = get_origin(hint), get_args(hint)
    many = origin is list or (origin is tuple and len(args) == 2 and args[1] is Ellipsis)
    item = args[0] if many and args else hint
    if isinstance(view, Download):
        if item not in (Path, bytes):
            raise TypeError("Download requires Path, bytes or a homogeneous sequence of either")
        if item is bytes and view.filename is None:
            raise TypeError("bytes downloads require a filename")
        if many and isinstance(view.filename, str):
            raise TypeError("multiple files require individual names")
        return ReturnParser("download", download=view, source=item, collection=origin)
    if isinstance(view, Image):
        if hint is not bytes:
            raise TypeError("Image requires PNG bytes")
        return ReturnParser("image", download=Download("image.png"), source=bytes)
    if isinstance(view, Table):
        if not many or not is_dataclass(item):
            raise TypeError("Table requires list[Row] or tuple[Row, ...] with a dataclass row")
        return ReturnParser("table", type_of(hint), tuple(f.name for f in fields(item)))
    if hint is dict or (origin is list and args == (dict,)):
        return ReturnParser("json", collection=origin)
    return ReturnParser("json", type_of(hint))
