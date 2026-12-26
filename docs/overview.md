# Overview

- `GET /doc` lists the available operations. `GET /doc/inventory` provides the
  full contract including the row type and presentation.
- `POST /total/invoke` with `{"units":3,"price":2.5}` returns `7.5`.
- `POST /total/invoke-stream` emits progress and a terminal `result` or `error`.
- Missing or unsupported return types fail at registration. Use `-> None`
  for a function that completes without a value.

Secure the host application before exposing any endpoint.

## Migrating to 3.0

Upgrade the Python server and its clients together. Keep deployments that
expect the previous wire format on `func-to-web<3` until ready. Refresh cached
JS modules on rollout, including modules imported by a host page.

| 2.x behavior | 3.0 migration |
| --- | --- |
| Undeclared or inferred output | Add a return type to every operation, including `-> None`. |
| Read `body.result.value` as text | Check HTTP status, then use the decoded body directly. |
| Empty list and `None` displayed as Done | Expect `[]` and `null` respectively. |
| Lists flattened to multiple outputs | Preserve list order and nesting as one value. |
| Manually serialize a record to JSON text | Return a typed record, or `dict` for open JSON. Remove the second parse in the client. |
| Tables and images inferred from external classes | Convert to dataclass rows or PNG bytes and [declare the view](outputs.md). |
| Server directs navigation with `OpenForm` | Return data. Choose the next page in the client with `pageUrl` or `openModal` and `prefill`. |
| SDK `outputsOf` and `formUrl` | Use the result of `call` directly. A file descriptor includes its URL. |
| Modal `results` array | Read `completed` and `result`. A completed call can return null. |
| Streaming errors inside `result` | Listen for terminal `error` as well as `result`. |
| Long text contract | Discover operations at `/doc`, then request `/doc/{slug}`. |

PyTypeHint owns typed validation and portable encoding. PyTypeHintWeb prepares
forms and resolves input file references. FuncToWeb handles HTTP, presentations
and temporary files. Open objects (`dict` and `list[dict]`) are a deliberate
escape hatch at the HTTP output boundary. They provide no field-level schema.

Before rollout, exercise each registered function in a test environment.
A valid return annotation does not prove that every branch returns that type.
An output failure happens after execution. Check state before retrying writes.
