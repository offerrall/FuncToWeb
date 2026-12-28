# Prefill

A form can open with values already filled in, some fields hidden, or running
by itself. These options belong to one opening of the page; the function does
not change.

**Use only public values.** The URL already contains the prefill when the
server receives it. A form with [private inputs](security.md#private-inputs)
rejects `autorun` and any prefill of a parameter containing a password, even
if the password is nested and omitted from that parameter.

```text
GET /edit_user/?prefill={"name": "Ana", "age": 32}&hidden=["age"]
```

| Option | What it does |
| --- | --- |
| `prefill` | a JSON object with initial values, by parameter name |
| `hidden` | a JSON list of fields not to show; `"config.token"` and `"items.*.token"` reach nested fields |
| `autorun` | submits the form once it is ready, if nothing is missing |
| `hide_title`, `hide_description` | hide the function's heading and description |
| `hide_submit` | hides the Submit button |

The flags take `1`, `true`, `on` or `yes` (and `0`, `false`, `off`, `no`);
anything else is a `422`.

The prefill uses the same JSON as `/invoke` (dates as ISO text, an enum by its
name, a file by its reference) and it can leave out parameters, which keep
their defaults. It is validated against the signature before the page is
served, so a wrong value is a `400`, never a half-filled form:

```text
prefill={"age": "two"}   → 400 age: expected int, got str
prefill={"nope": 1}      → 400 unknown prefill field: 'nope'
```

`autorun` is for a page opened to see a result, such as a report: the page
presses its own button once. With `hide_submit` too, it shows only the result.

**`hidden` hides, it does not lock.** A hidden field still travels in the
request, and anyone can call `/invoke` with another value. The prefill travels
in the URL, so it ends up in the browser history and the server logs: it is not
a place for secrets.

## Client-controlled navigation

```js
import { openModal } from "/tools/static/sdk.js";

const response = await fetch("/tools/load_customer?customer_id=1");
if (!response.ok) throw new Error((await response.json()).error);
const prefill = await response.json();
openModal("/tools/edit_customer", { prefill, hidden: ["customer_id"] });
```

## From Python: `page_of()`

`page_of()` builds the HTML of one opening, for a host that serves pages of its
own:

```python
page_of(
    web_function: WebFunction,
    *,
    prefill: Mapping[str, Any] | None = None,
    hidden: Iterable[str] | None = None,
    autorun: bool = False,
    hide_title: bool = False,
    hide_description: bool = False,
    hide_submit: bool = False,
    theme: Theme = "system",
) -> str
```

```python
from func_to_web import WebFunction, page_of

html = page_of(WebFunction(edit_user), prefill={"name": "Ana", "age": 32})
```

Here the prefill holds real Python values (`date`, enum members, dataclasses).
The page loads its assets from `../static/`, so it needs a space mounted beside
it.
