"""Nested collections keep their shape."""

from func_to_web import run


def multiplication_table(number: int, rows: int) -> list[list[str]]:
    """Return nested lists as one JSON value."""
    header = f"Table of {number}"

    body = [
        [f"{number} x {row} = {number * row}"]
        for row in range(1, rows + 1)
    ]

    return [[header], *body, ["end of table"]]


if __name__ == "__main__":
    run(multiplication_table, title="Nested outputs")
