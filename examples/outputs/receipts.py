"""A list of zero or one downloads."""

from typing import Annotated

from func_to_web import Download, Min, run


def receipt_name(data: bytes, index: int) -> str:
    return "receipt.txt"


def receipts(units: Annotated[int, Min(0)]) -> Annotated[list[bytes], Download(receipt_name)]:
    """Issue a receipt when at least one unit was sold."""
    return [f"{units} units\n".encode()] if units else []


if __name__ == "__main__":
    run(receipts)
