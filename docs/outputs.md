# Results

Every function returns one value. The response to a successful call is that
value in portable JSON. The generated page selects a renderer from the return
annotation at registration. Keys in the response cannot select a renderer.

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from func_to_web import Download, Min, Table, app_of


@dataclass
class Lot:
    units: Annotated[int, Min(0)]
    made: datetime


def lots(include_empty: bool = False) -> Annotated[list[Lot], Table()]:
    return [Lot(0, datetime(2026, 1, 1, 8, 30))] if include_empty else []


def report() -> Annotated[bytes, Download("report.csv")]:
    return b"units,made\n"


app = app_of([lots, report])
```

| Declaration | JSON and presentation |
| --- | --- |
| `str`, `bool`, `int`, `float`, `None` | Scalar or null. Strings are displayed as text. |
| Records, lists and tuples | Objects and arrays. Nested values retain their structure. |
| `dict` or `list[dict]` | Open JSON. Use plain dictionaries with string keys, lists, finite numbers, booleans, strings and null. |
| `Annotated[list[Lot], Table()]` | Array of records. The dataclass defines columns even when there are no rows. Variadic tuples also work. |
| `Annotated[bytes, Image()]` | A temporary file descriptor with a PNG preview. Supply actual PNG bytes. Only the signature is checked. |
| `Annotated[Path, Download()]` | A temporary copy with the original basename. |
| `Annotated[bytes, Download("name.txt")]` | A temporary file with the declared name. |

A descriptor contains `url`, `filename`, `media_type` and `reference`.
Use `url` as returned, including the mount prefix. PNG names are served as
`image/png` and other files as `application/octet-stream`. Files expire after
`returns_ttl`, one hour by default. A homogeneous list or variadic tuple of
paths or bytes can use a single outer `Download` marker. For multiple byte
files provide `Download(lambda data, i: f"part-{i}.bin")`. The index starts at
zero. An empty list represents zero downloads.

PyTypeHint validates typed returns recursively before encoding. Enums use member
names. Dates, times and datetimes use ISO strings. Ambiguous unions can carry
`{"$type":"int","$value":1}`. See the exact shape and definitions in
`/doc/{slug}`. Keep integers within ±(2⁵³−1) or expose identifiers as strings.
Use explicit conversion for external arrays, dataframes and images.
[Conversion examples](../examples/outputs_optional/) keep those dependencies
in the applications that use them.

A missing annotation, `Any`, bare `list`, unmarked `Path` or `bytes`, nested
view or incompatible mark prevents registration. Wrong returned values produce
an output error. A function may have changed state before that error.
