# Browser SDK

Import the module served by the mounted application. These calls assume
the space lives at `/tools`. Serve the host and iframe from the same origin
(scheme, hostname and port) and use the same SDK version. Modal and iframe
messages are limited to that origin. Invocation requests reject redirects.
Use only public data in `prefill`, which is serialized into the URL.

```js
import { call, callStream, openModal } from "/tools/static/sdk.js";

const total = await call("/tools/total", { units: 3, price: 2.5 });
const rows = await callStream("/tools/lots", {}, {
    onStart: () => console.log("started"),
    onPrint: text => console.log(text),
});

const response = await fetch("/tools/stock?minimum=5");
if (!response.ok) throw new Error((await response.json()).error);
const stock = await response.json();

const modal = openModal("/tools/total", {
    prefill: { units: 3, price: 2.5 },
    closeOnResult: true,
    onResult: value => console.log(value),
});
const { completed, result } = await modal.closed;
```

`call` and `callStream` resolve to one value. They reject with `FuncToWebError`
on failure. Inspect `status`, `url` and `envelope?.phase`. The `events` async
iterator yields `{name, data}` for each event including terminal errors. Pass
an abort signal through `{signal}` to stop listening. Server execution may continue.

- `doc(spaceUrl)` fetches the text index. Use `fetch` for a JSON contract or a GET.
- `upload(spaceUrl, file)` returns the reference to pass as a file argument.
  `fileReference(filename)` creates a reference. `downloadUrl(spaceUrl, reference)`
  resolves a stored return when you have only its reference.
- `pageUrl(url, options)` constructs a [prefilled page](prefill.md).
  `embed(target, url, options)` inserts the frame.
- `listen(iframe, handlers)` observes `onReady`, `onBusy`, `onResize`, `onResult`
  and `onError`. Its handle exposes `cache` and `stop()`. A result message carries
  a single `result` property, including for null.
- `openModal` accepts the same page options plus `width`, `height`, `autoHeight`,
  `closeOnResult` and callbacks. Its handle exposes `element`, `iframe`, `close()`
  and `closed`. A modal closed without a successful run reports `completed: false`.
