"""A list or tuple is one JSON array."""

from func_to_web import run


def split_tags(tags: str) -> list[str]:
    """Split a string into a list of tags."""
    return [tag.strip() for tag in tags.split(",") if tag.strip()]


def order_summary(units: int, price: float) -> tuple[str, float, bool]:
    """Return a tuple containing a label, the total and whether it is large."""
    total = units * price

    return f"{units} units at {price:.2f}", total, total > 100


if __name__ == "__main__":
    run([split_tags, order_summary], title="Collections")
