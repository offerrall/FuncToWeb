# FuncToWeb

Expose typed Python functions as forms and HTTP endpoints. One signature defines
the arguments, the result, the generated UI and the machine-readable contract.

Install with `python -m pip install func-to-web`.

```python
from dataclasses import dataclass
from typing import Annotated

from func_to_web import Min, Read, Table, app_of


@dataclass
class Product:
    name: str
    units: Annotated[int, Min(0)]


def inventory(minimum: int = 0) -> Annotated[list[Product], Table()]:
    """List products with at least the requested quantity."""
    products = [Product("birch", 12), Product("cork", 3)]
    return [item for item in products if item.units >= minimum]


def total(units: Annotated[int, Min(0)], price: float) -> float:
    return units * price


app = app_of([Read(inventory, path="/stock"), total])
```

Save as `workshop.py` and run `python -m uvicorn workshop:app`. Open
`http://127.0.0.1:8000/total/` to use the form. `GET /stock?minimum=5` returns
`[{"name":"birch","units":12}]`. Register `inventory` as an ordinary function to
give it a form with a table. `Read` is for side-effect-free operations.

The full documentation is at https://offerrall.github.io/func-to-web/.

## Documentation

- [Overview](https://offerrall.github.io/func-to-web/)
- [Getting started](https://offerrall.github.io/func-to-web/getting-started/)
- [Types and validation](https://offerrall.github.io/func-to-web/types/)
- [Results](https://offerrall.github.io/func-to-web/outputs/)
- [HTTP API](https://offerrall.github.io/func-to-web/http/)
- [Browser SDK](https://offerrall.github.io/func-to-web/sdk/)
- [Files](https://offerrall.github.io/func-to-web/files/)
- [Prefill](https://offerrall.github.io/func-to-web/prefill/)
- [Security and limits](https://offerrall.github.io/func-to-web/security/)
