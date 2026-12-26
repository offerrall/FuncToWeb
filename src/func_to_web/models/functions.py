from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, TypeAlias

from func_to_web.models.function import WebFunction
from func_to_web.models.read import PARAMETER
from func_to_web.templates.doc import doc_of

DEFAULT_TITLE: str = "FuncToWeb"


@dataclass(frozen=True)
class WebFunctions:
    """A prepared space of actions and reads with unique names and unambiguous routes."""

    functions: tuple[WebFunction, ...]
    title: str = DEFAULT_TITLE
    document: str = field(init=False)
    uploads: bool = field(init=False)
    returns: bool = field(init=False)

    def __post_init__(self) -> None:
        if type(self.functions) is not tuple:
            raise TypeError("functions must be tuple")

        if not self.functions:
            raise ValueError("at least one function is required")

        if type(self.title) is not str:
            raise TypeError("title must be str")

        title = self.title.strip()

        if not title:
            raise ValueError("title cannot be empty")

        slugs: set[str] = set()

        for web_function in self.functions:
            if type(web_function) is not WebFunction:
                raise TypeError(
                    "functions must contain only WebFunction instances"
                )

            if web_function.slug in slugs:
                raise ValueError(
                    f"two functions share the slug {web_function.slug!r}"
                )

            slugs.add(web_function.slug)

        uploads = any(has_file(entry.plan.get("fields")) for entry in self.functions)
        returns = any(entry.return_parser.download is not None for entry in self.functions)
        paths: list[list[str]] = []
        for fn in self.functions:
            if fn.read_path is None:
                continue
            parts = fn.read_path.split("/")
            for other in paths:
                if len(parts) == len(other) and all(
                    a == b or PARAMETER.fullmatch(a) or PARAMETER.fullmatch(b)
                    for a, b in zip(parts, other)
                ):
                    raise ValueError(f"overlapping GET paths: {fn.read_path} and {'/'.join(other)}")
            paths.append(parts)

        object.__setattr__(self, "title", title)
        object.__setattr__(self, "uploads", uploads)
        object.__setattr__(self, "returns", returns)
        object.__setattr__(
            self,
            "document",
            doc_of(self.functions, title=title, uploads=uploads,
                   returns=returns),
        )


def has_file(value: Any) -> bool:
    if type(value) is dict:
        if value.get("kind") == "file":
            return True

        return any(has_file(item) for item in value.values())

    if type(value) is list:
        return any(has_file(item) for item in value)

    return False


FunctionEntry: TypeAlias = Callable[..., Any] | WebFunction
FunctionInput: TypeAlias = (
    WebFunctions | FunctionEntry | Iterable[FunctionEntry]
)


def functions_of(
    values: Iterable[FunctionEntry],
    *,
    title: str = DEFAULT_TITLE,
) -> WebFunctions:
    prepared: list[WebFunction] = []

    for value in values:
        if type(value) is WebFunction:
            prepared.append(value)
        elif callable(value):
            prepared.append(WebFunction(value))
        else:
            raise TypeError(
                "entries must be callables or WebFunction instances"
            )

    return WebFunctions(tuple(prepared), title=title)


def space_of(
    value: FunctionInput,
    title: str | None,
) -> WebFunctions:
    if type(value) is WebFunctions:
        if title is not None:
            raise TypeError(
                "the prepared space already carries its title; "
                "set the title when creating WebFunctions"
            )

        return value

    resolved_title = DEFAULT_TITLE if title is None else title

    if type(value) is WebFunction or callable(value):
        return functions_of([value], title=resolved_title)

    if isinstance(value, Iterable):
        return functions_of(value, title=resolved_title)

    raise TypeError("entries must be callables or WebFunction instances")
