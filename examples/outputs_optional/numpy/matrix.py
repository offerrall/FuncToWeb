"""Convert the external result to the declared transport type."""

from typing import Annotated

import numpy as np

from func_to_web import Choices, Max, Min, run

Size = Annotated[int, Min(2), Max(12)]


def multiplication_table(
    rows: Size = 6,
    columns: Size = 6,
    operation: Annotated[
        str, Choices(values=("multiply", "add", "power"))
    ] = "multiply",
) -> list[list[int]]:
    """Build a matrix and return regular Python numbers."""
    left = np.arange(1, rows + 1).reshape(rows, 1)
    right = np.arange(1, columns + 1).reshape(1, columns)

    if operation == "add":
        return (left + right).tolist()

    if operation == "power":
        return (left**right).tolist()

    return (left * right).tolist()


if __name__ == "__main__":
    run(multiplication_table, title="Numpy matrix")
