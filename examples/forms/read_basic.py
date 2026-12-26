"""Use a GET to load initial values for the client."""


from func_to_web import Read, run

CUSTOMERS: dict[int, dict[str, str]] = {
    1: {"name": "Ana Ruiz", "city": "Valencia"},
    2: {"name": "Beto Lima", "city": "Porto"},
    3: {"name": "Cira Nunez", "city": "Bogota"},
}


def edit_customer(customer_id: int, name: str, city: str) -> str:
    """Save the new details of a customer."""
    if customer_id not in CUSTOMERS:
        raise ValueError(f"unknown customer: {customer_id}")

    CUSTOMERS[customer_id] = {"name": name, "city": city}

    return f"Customer {customer_id} saved as {name} ({city})."


def load_customer(
    customer_id: int = 1,
) -> dict:
    """Load values for the editor."""
    customer = CUSTOMERS.get(customer_id)

    if customer is None:
        raise ValueError(f"unknown customer: {customer_id}")

    return {"customer_id": customer_id, **customer}


if __name__ == "__main__":
    run([Read(load_customer), edit_customer], title="Customers")
