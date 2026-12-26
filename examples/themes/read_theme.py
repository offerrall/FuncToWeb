"""Use a GET to load initial values for the client."""

from typing import Annotated

from func_to_web import Choices, Min, Read, run

LOANS: dict[str, int] = {"L-100": 7, "L-200": 14, "L-300": 3}

Reference = Annotated[str, Choices(values=tuple(LOANS))]


def extend_loan(reference: str, days: Annotated[int, Min(1)]) -> str:
    """Extend a loan to a new number of days."""
    if reference not in LOANS:
        raise ValueError(f"unknown loan: {reference}")

    LOANS[reference] = days

    return f"Loan {reference} now runs for {days} days."


def open_loan(
    reference: Reference = "L-100",
) -> dict:
    """Load values for the editor."""
    return {"reference": reference, "days": LOANS[reference]}


if __name__ == "__main__":
    run([Read(open_loan), extend_loan], title="Library", theme="dark")
