# FuncToWeb

Expose typed Python functions as forms and HTTP endpoints. One signature defines
the arguments, the result, the generated UI and the machine-readable contract.

```bash
python -m pip install func-to-web
```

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

- `GET /doc` lists the available operations. `GET /doc/inventory` provides the
  full contract including the row type and presentation.
- `POST /total/invoke` with `{"units":3,"price":2.5}` returns `7.5`.
- `POST /total/invoke-stream` emits progress and a terminal `result` or `error`.
- Missing or unsupported return types fail at registration. Use `-> None`
  for a function that completes without a value.

**Upgrading from 2.x** requires client changes. Read the
[migration guide](docs/overview.md) before updating a deployed application.
Secure the host application before exposing any endpoint.

[Getting started](docs/getting-started.md) · [Types](docs/types.md) ·
[Outputs](docs/outputs.md) · [HTTP](docs/http.md) · [Browser SDK](docs/sdk.md) ·
[Files](docs/files.md) · [Prefill](docs/prefill.md) · [Limits](docs/security.md) ·
[Examples](examples/) · [Changelog](CHANGELOG.md)
