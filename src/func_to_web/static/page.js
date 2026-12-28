import { emit, observeHeight } from "./emit.js";
import { compileForm } from "./form.js";
import {
    renderDownload, renderError, renderImage, renderRunning,
    renderStdout, renderTable, renderText,
} from "./output.js";
import { callStream } from "./sdk.js";
import { runUploads } from "./upload.js";

const { output, ...plan } = JSON.parse(
    document.getElementById("functoweb-plan").textContent);
const hidden = JSON.parse(
    document.getElementById("functoweb-hidden").textContent);
const form = compileForm(plan, { hidden });

const labels = new Map(plan.fields.map((field) => [field.name, field.label]));

const autorun = JSON.parse(
    document.getElementById("functoweb-autorun").textContent);

const fields = document.getElementById("fields");
for (const field of form.fields) {
    fields.append(field.widget.el);
}

const result = document.getElementById("result");

function show(...elements) {
    result.replaceChildren(...elements);
    result.scrollIntoView({ behavior: "smooth", block: "start" });
}

function fail(message) {
    show(renderError(message));
}

function listed(candidates) {
    return candidates
        .map((field) => labels.get(field.name) ?? field.name)
        .join(", ");
}

function isRunError(envelope) {
    return envelope !== null && typeof envelope === "object"
        && Object.hasOwn(envelope, "error")
        && !Object.hasOwn(envelope, "result");
}

function showFailure(error, kept) {
    show(...kept, renderError(error.message));

    if (isRunError(error.envelope)) emit("error", { message: error.message });
}

function display(value) {
    return typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

function showResult(value, kept) {
    if (output.view === "table") {
        const headers = output.columns;
        const rows = value.map((row) => headers.map((key) => display(row[key])));
        show(...kept, renderTable({ headers, rows }));
    } else if (output.view === "image") {
        show(...kept, renderImage(value));
    } else if (output.view === "download") {
        const files = output.data.multiple ? value : [value];
        show(...kept, ...files.map(renderDownload));
    } else {
        show(...kept, renderText({ value: display(value) }));
    }
    emit("result", { result: value });
}

async function run(body) {
    const running = renderRunning();
    const stdout = renderStdout();

    let printed = false;
    let value = null;
    let failure = null;

    try {
        value = await callStream(".", body, {
            onStart() {
                show(running);
            },
            onPrint(text) {
                if (!printed) {
                    printed = true;
                    show(stdout.element, running);
                }

                stdout.append(text);
            },
        });
    } catch (error) {
        failure = error;
    }

    const kept = printed ? [stdout.element] : [];

    if (failure === null) showResult(value, kept);
    else showFailure(failure, kept);

    if (printed) stdout.follow();
}

function clearPasswords() {
    for (const input of fields.querySelectorAll("[data-pth-password]")) {
        input.value = "";
        input.dispatchEvent(new Event("input", { bubbles: true }));
    }
}

globalThis.addEventListener("pagehide", clearPasswords);

const submit = document.getElementById("submit");

submit.addEventListener("click", async () => {
    if (!form.isReady()) {
        form.showErrors();

        const broken = form.fields.filter((field) => field.widget.hasError());
        const missing = form.fields.filter(
            (field) => !field.widget.isReady() && !field.widget.hasError());

        const parts = [];
        if (broken.length) parts.push(`Fix: ${listed(broken)}`);
        if (missing.length) parts.push(`Complete: ${listed(missing)}`);

        fail(parts.join(" · "));
        return;
    }

    // busy brackets everything the click starts, uploads included, and its
    // false goes out whatever the outcome, so a host is never left waiting.
    emit("busy", { busy: true });

    try {
        const uploads = form.uploads();

        if (uploads.length > 0) {
            submit.disabled = true;

            const uploaded = await runUploads(uploads);

            submit.disabled = false;

            if (!uploaded) return;
        }

        submit.disabled = true;

        try {
            const args = form.read();
            clearPasswords();
            await run(args);
        } finally {
            submit.disabled = false;
        }
    } finally {
        emit("busy", { busy: false });
    }
});

emit("ready");
observeHeight();

if (autorun && form.isReady()) submit.click();
