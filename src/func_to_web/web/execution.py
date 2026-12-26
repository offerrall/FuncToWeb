import asyncio
from collections.abc import Callable
from inspect import iscoroutinefunction
from typing import Any

from pytypehintweb import decode

from func_to_web.models.function import WebFunction
from func_to_web.web.messages import without_storage_paths
from func_to_web.web.print_capture import PrintCapture
from func_to_web.web.upload import checked_size, stored_file


async def execute(
    web_function: WebFunction,
    data: dict[str, Any],
    *,
    capture: PrintCapture | None = None,
    prefix: str = "",
) -> tuple[Any, int]:
    phase = "input"
    try:
        values = decode(web_function.schema, data, file_resolver=stored_file, file_check=checked_size)
        kwargs = web_function.schema.build(values)
        phase = "execution"
        value = await _call(web_function.fn, kwargs, capture)
        phase = "output"
        return web_function.return_parser.encode(value, prefix), 200
    except Exception as error:
        status = 422 if phase == "input" else 500
        message = without_storage_paths(f"{type(error).__name__}: {error}")
        message = message.encode(errors="backslashreplace").decode()
        return {"error": message, "phase": phase, "status": status}, status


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
