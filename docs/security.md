# Security and limits

Mount FuncToWeb behind your application's authentication and permissions.
Protect every route, including reads, uploads and downloads. Use an encrypted
connection and keep credentials out of request logs.

## Private inputs

Mark every secret explicitly. Parameter names carry no security policy.

```python
from typing import Annotated
from func_to_web import IsPassword, Rows

Password = Annotated[str, IsPassword()]
PrivateKey = Annotated[str, IsPassword(), Rows(5)]
```

- A password uses a native password input. A multiline key uses a masked
  textarea. Browsers without the required CSS masking cannot open that control.
  The form clears secret controls on submission and page exit.
- Passwords are input-only. GET arguments, nonempty secret defaults and
  password annotations on return types are rejected.
- A form containing a password requires manual submission. Only public
  parameters can be prefilled. A whole parameter is private if it contains
  a password anywhere, including in a list or record. Never put a secret in
  a URL. Even rejected URLs can appear in history and access logs.
- For both invocation endpoints, private calls discard ordinary Python
  stdout during execution and return generic errors with the phase and status.
  Exception details and custom exception headers are omitted.
- **Successful results are public.** Return a confirmation such as a boolean.
  Keep secrets out of results, files, descriptions, explicit logs and stderr.
  Application code receives the actual values and controls their storage.

## Browser and API

- The index and forms require a same-origin parent. The SDK checks the
  sending window and origin. A same-origin parent can read the form.
  Serve only trusted scripts on this origin.
- Invocation endpoints require JSON and validate arguments recursively.
  Private calls reject foreign browser origins. Command-line clients can
  omit browser headers, so the host must authorize each request.
- Dynamic responses use `no-store`. Static assets require revalidation.
  Text results are rendered as text.
- Hidden fields can be changed by callers. Validate permissions on the server.
  Reserve GET reads for operations with no side effects. Opening an ordinary
  form with `autorun` can invoke it.

## Files and operational limits

- Uploads use storage references. A duplicate upload returns 409. Application
  code receives real paths. Keep them out of results and errors.
- Uploads, first use and returned files are synced before acknowledgement.
  Set `max_upload_bytes` to limit uploads in transit. `FileHint` sizes are
  checked after arrival. Used files require application-managed cleanup.
- Storage settings apply to the process. Use separate processes for separate
  storage directories. The host controls time, memory and concurrency limits.
- A disconnected stream can keep running. Check state before retrying.
  The page renders all table rows at once. Images use temporary file URLs.
  Each space shares a theme.
