# HTTP API

All paths are relative to the application mount. `GET /doc` returns a compact
text index. `GET /doc/{slug}` returns JSON with `method`, `path`, `name`,
`description`, `locations`, `input` and `output`. The input signature contains
`params` and `defs`. Each parameter has a name, shape and any default. The
output contains `view`, `data` and `columns`. File defaults use public references.

## Queries

```python
from datetime import date
from func_to_web import Read, app_of


def history(name: str, since: date | None = None) -> dict:
    return {"name": name, "since": since.isoformat() if since else None}


app = app_of(Read(history, path="/programs/{name}/history"))
```

`GET /programs/shop/history?since=2026-01-02` answers with
`{"name":"shop","since":"2026-01-02"}`. A `Read` has no form or POST routes.
Its default path is `/{slug}`. Reserve it for operations safe to repeat and to
prefetch. The framework cannot detect side effects.

Start with a literal path segment. A parameter fills a whole segment. Remaining
arguments are query parameters. Use one scalar per key, ISO dates and times,
enum names, JSON numbers and lowercase `true` or `false`. Encode an offset's
plus sign as `%2B`. Omit a key to select its declared default. Files, passwords,
records, lists and multi-type choices are excluded. Duplicate parameters,
including keys already supplied by the path, are errors.

## Actions

`POST /{slug}/invoke` takes `Content-Type: application/json` and a JSON object,
including `{}` for a function without arguments. The success body is the raw
JSON result, even if it is null or an object containing an `error` property.
Use the HTTP status to distinguish data from failure.

| HTTP status | Phase | Meaning |
| --- | --- | --- |
| 200 | Success | One [result](outputs.md) |
| 415 or 422 | input | Media type, arguments or decoding failed before invocation |
| 400–599 | execution | The function raised a Starlette `HTTPException` with this status |
| 500 | execution | Any other exception during invocation |
| 500 | output | The result failed validation, encoding or publication |

Errors carry `error`, `phase` and `status`. For example, raising
`starlette.exceptions.HTTPException(404, "Program not found")` in a read or
action returns HTTP 404 with `{"error":"Program not found","phase":"execution","status":404}`.
Ordinary GET and POST responses also include any headers supplied on the exception.
[Private inputs](security.md#private-inputs) change this behavior. Private calls
keep the failure phase and status with a generic message, omit exception headers
and suppress print events. A foreign browser origin on a private POST returns 403.
Dynamic responses use `Cache-Control: no-store`.
An open stream reports the error in its terminal event and keeps its original headers.
Inspect state before retrying after execution, output failure or a disconnect. For file inputs see [Files](files.md).

## Streaming

`POST /{slug}/invoke-stream` accepts the same body. HTTP request errors may
occur before a stream opens. Once open, the HTTP status stays 200. Each server
sent event carries JSON in its data field.

```text
event: start
data: {}

event: print
data: {"text":"Working\n"}

event: result
data: [1,2]
```

After `start` there can be zero or more `print` events. The final event is
either `result` or `error`. Error data has the same fields as an HTTP error.
A stream ending without a terminal event has an unknown outcome.
Set `capture_prints=False` on the space or a `WebFunction` to silence progress.
