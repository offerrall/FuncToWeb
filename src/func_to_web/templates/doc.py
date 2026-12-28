from collections.abc import Iterable
from typing import Any

from func_to_web.models.function import WebFunction


def contract(fn: WebFunction) -> dict[str, Any]:
    """Expose the portable signature, with file defaults expressed as references."""
    locations = {p.name: ("path" if "{" + p.name + "}" in fn.read_path else "query")
                 if fn.read_path else "body" for p in fn.schema.params}
    return {"name": fn.name, "description": fn.description,
            "method": "GET" if fn.read_path else "POST",
            "path": fn.read_path or f"/{fn.slug}/invoke",
            "input": fn.inputs, "locations": locations,
            "output": fn.return_parser.document}


def doc_of(functions: Iterable[WebFunction], *, title: str, uploads: bool, returns: bool) -> str:
    lines = [f"=== {title} ===", "Paths are relative to <base_url>.",
             "GET <base_url>/doc/{slug} returns the full input and output contract.",
             "GET uses path and scalar query parameters. Omit optional values to use defaults.",
             "POST <base_url>/<slug>/invoke with Content-Type: application/json and an object of arguments.",
             "POST <base_url>/<slug>/invoke-stream emits start, print and a terminal result or error.",
             "HTTP 200 returns the JSON value directly. Arrays are single values. None is null.",
             "Input errors (415/422) precede execution. Functions may raise HTTP errors (400-599).",
             "Errors include error, phase and status. Check state before retrying.", ""]
    if uploads:
        lines += ["POST <base_url>/upload with raw bytes and X-File-Reference. Pass the reference as the file argument."]
    if returns:
        lines += ["Download temporary files using the returned url. GET <base_url>/returns/<reference>."]
    for fn in functions:
        route = f"GET {fn.read_path}" if fn.read_path else f"POST /{fn.slug}/invoke"
        summary = fn.description.splitlines()[0] if fn.description else ""
        lines.append(f"{fn.slug}  {route}  {summary}".rstrip())
        if fn.private_fields:
            private = ", ".join(sorted(fn.private_fields))
            lines.append(f"  Private inputs ({private}) belong only in the POST body. Never log or prefill them.")
    return "\n".join(lines) + "\n"
