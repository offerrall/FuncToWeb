"""Small, explicit GET grammar. URL components arrive as strings."""

import json
import re
from typing import Any

from pytypehint import Bool, Date, DateTime, EnumShape, Float, Int, NoneShape, Signature, Str, Time

PARAMETER = re.compile(r"{([A-Za-z_][A-Za-z0-9_]*)}")
SEGMENT = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")


def check_read(path: str, schema: Signature) -> None:
    if type(path) is not str:
        raise TypeError("expected a string GET path")
    parts = path.split("/")
    if parts[0] or len(parts) < 2 or not SEGMENT.fullmatch(parts[1]):
        raise ValueError(f"expected a GET path starting with a literal segment: {path!r}")
    if parts[1] in {"doc", "upload", "returns", "static"}:
        raise ValueError(f"reserved GET prefix: {parts[1]}")
    for part in parts[2:]:
        if not (PARAMETER.fullmatch(part) or SEGMENT.fullmatch(part)):
            raise ValueError(f"invalid GET path segment: {part!r}")
    names = PARAMETER.findall(path)
    if len(set(names)) != len(names) or set(names) - {p.name for p in schema.params}:
        raise ValueError(f"duplicate or unknown path parameter in {path}")
    for p in schema.params:
        choices = [s for s in p.shape if type(s) is not NoneShape]
        if len(choices) != 1 or type(choices[0]) not in (Int, Float, Bool, Str, Date, DateTime, Time, EnumShape):
            raise TypeError(f"{p.name}: GET requires a scalar or optional scalar")
        if isinstance(choices[0], Str) and (choices[0].file_hint or choices[0].is_password):
            raise TypeError(f"{p.name}: files and passwords cannot travel in a GET")


def arguments(schema: Signature, path: dict[str, str], query: list[tuple[str, str]]) -> dict[str, Any]:
    values: dict[str, Any] = dict(path)
    for name, value in query:
        if name in values:
            raise ValueError(f"duplicate parameter: {name}")
        values[name] = value
    for p in schema.params:
        if p.name not in values:
            continue
        shape = next(s for s in p.shape if type(s) is not NoneShape)
        if isinstance(shape, (Bool, Float, Int)):
            try:
                value = json.loads(values[p.name])
            except (ValueError, RecursionError) as error:
                raise ValueError(f"{p.name}: expected {shape.pytype.__name__}") from error
            if type(value) not in (bool, float, int):
                raise ValueError(f"{p.name}: expected {shape.pytype.__name__}")
            values[p.name] = value
    return values
