import asyncio
from collections.abc import Callable, Mapping
from inspect import iscoroutinefunction
from typing import Any

from pytypehintweb import decode
from starlette.exceptions import HTTPException

from func_to_web.models.function import WebFunction
from func_to_web.web.messages import without_storage_paths
from func_to_web.web.print_capture import PrintCapture
from func_to_web.web.upload import checked_size, stored_file


Execution = tuple[Any, int, Mapping[str, str] | None]


async def execute(
    web_function: WebFunction,
    data: dict[str, Any],
    *,
    capture: PrintCapture | None = None,
    prefix: str = "",
) -> Execution:
    if web_function.private_fields:
        # The context follows asyncio.to_thread and covers validation and encoding too.
        with PrintCapture(discard=True).capture_async():
            return await _execute(web_function, data, None, prefix)
    return await _execute(web_function, data, capture, prefix)


async def _execute(
    web_function: WebFunction, data: dict[str, Any],
    capture: PrintCapture | None, prefix: str,
) -> Execution:
    phase = "input"
    try:
        values = decode(web_function.schema, data, file_resolver=stored_file, file_check=checked_size)
        kwargs = web_function.schema.build(values)
        phase = "execution"
        value = await _call(web_function.fn, kwargs, capture)
        phase = "output"
        return web_function.return_parser.encode(value, prefix), 200, None
    except Exception as error:
        if web_function.private_fields:
            status = 422 if phase == "input" else 500
            if phase == "execution" and isinstance(error, HTTPException) and 400 <= error.status_code < 600:
                status = error.status_code
            return {"error": "Private request failed", "phase": phase, "status": status}, status, None
        headers = None
        if phase == "execution" and isinstance(error, HTTPException) and 400 <= error.status_code < 600:
            status = error.status_code
            headers = error.headers
            message = str(error.detail)
        else:
            status = 422 if phase == "input" else 500
            message = f"{type(error).__name__}: {error}"
        message = without_storage_paths(message).encode(errors="backslashreplace").decode()
        return {"error": message, "phase": phase, "status": status}, status, headers


async def _call(
    fn: Callable[..., Any],
    kwargs: dict[str, Any],
    capture: PrintCapture | None,
) -> Any:
    if iscoroutinefunction(fn):
        if capture is None:
            return await fn(**kwargs)

        with capture.capture_async():
            return await fn(**kwargs)

    return await asyncio.to_thread(_run_sync, fn, kwargs, capture)


def _run_sync(
    fn: Callable[..., Any],
    kwargs: dict[str, Any],
    capture: PrintCapture | None,
) -> Any:
    if capture is None:
        return fn(**kwargs)

    with capture.capture_sync():
        return fn(**kwargs)
