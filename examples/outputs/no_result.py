"""None is null. An empty array stays empty."""

from func_to_web import run


def archive_order(reference: str) -> None:
    """Do the work and return nothing."""
    print(f"Archiving order {reference}")


def clear_queue(name: str) -> list[str]:
    """Return an empty collection."""
    print(f"Clearing queue {name}")

    return []


if __name__ == "__main__":
    run([archive_order, clear_queue], title="No result")
