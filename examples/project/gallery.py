"""Use Pillow for previews and typed rows for statistics."""

from itertools import count
from pathlib import Path
from tempfile import mkdtemp
from typing import Annotated

from dataclasses import dataclass
from io import BytesIO
import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from PIL import Image

from func_to_web import Image as Preview, Table, FileHint, Label, Max, Min, Slider, app_of

Photo = Annotated[str, FileHint(extensions=(".png", ".jpg", ".jpeg", ".webp"))]

PHOTOS: dict[int, str] = {}
_ids = count(1)


def add_photo(photo: Annotated[Photo, Label("Photo")]) -> str:
    """Add a photo to the gallery."""
    photo_id = next(_ids)
    PHOTOS[photo_id] = photo

    return f"Photo {photo_id} added"


def resize_photo(
    photo: Annotated[Photo, Label("Photo")],
    width: Annotated[int, Min(16), Max(2000), Label("Width")] = 320,
    height: Annotated[int, Min(16), Max(2000), Label("Height")] = 320,
) -> Annotated[bytes, Preview()]:
    """Return a resized PNG with a preview and a download button."""
    with Image.open(photo) as picture:
        resized = picture.convert("RGB").resize((width, height))

    buffer = BytesIO()
    resized.save(buffer, "PNG")
    return buffer.getvalue()


@dataclass
class Summary:
    extension: str
    photos: int
    megapixels: float


def stats() -> Annotated[list[Summary], Table()]:
    """Summarize the gallery by file extension."""
    counted: dict[str, list[int]] = {}

    for path in PHOTOS.values():
        with Image.open(path) as picture:
            width, height = picture.size

        entry = counted.setdefault(Path(path).suffix.lower(), [0, 0])
        entry[0] += 1
        entry[1] += width * height

    return [Summary(ext, photos, round(pixels / 1_000_000, 2))
            for ext, (photos, pixels) in sorted(counted.items())]


def bulk_thumbnails(
    photos: Annotated[list[Photo], Min(1), Max(8), Label("Photos")],
    size: Annotated[int, Min(32), Max(512), Slider(), Label("Side in pixels")] = 128,
) -> str:
    """Write one thumbnail per photo, reporting each one as it lands.

    The lines appear in the modal while the function runs, because the page it
    embeds is already talking to /invoke-stream. Streaming asks nothing of the
    host: print() is the whole API.
    """
    folder = Path(mkdtemp())

    for index, path in enumerate(photos, start=1):
        with Image.open(path) as picture:
            picture.thumbnail((size, size))
            picture.convert("RGB").save(folder / f"thumb-{index}.png")

        print(f"[{index}/{len(photos)}] {Path(path).name} at {size}px")

    return f"{len(photos)} thumbnail(s) written"


PAGE = """<!doctype html>
<meta charset="utf-8">
<title>Gallery</title>
<style>
body { font: 16px system-ui; max-width: 44rem; margin: 3rem auto; }
ul { display: flex; flex-wrap: wrap; gap: 1rem; list-style: none; padding: 0; }
li { display: flex; flex-direction: column; gap: .4rem; align-items: center; }
li img { width: 140px; height: 140px; border-radius: .4rem; object-fit: cover; }
</style>

<h1>Gallery</h1>
<p>Adding closes the modal on its result; reading one keeps it open.</p>

<button id="new" type="button">Add photo</button>
<button id="stats" type="button">Stats</button>
<button id="thumbs" type="button">Thumbnails</button>
<ul id="photos"></ul>

<script type="module">
import { openModal } from "/tools/static/sdk.js";

const grid = document.getElementById("photos");

async function photos() {
    const response = await fetch("/api/photos");

    return response.json();
}

async function run(url, prefill, hidden) {
    const modal = openModal(url, { prefill, hidden, closeOnResult: true });
    const { completed } = await modal.closed;

    if (completed) await refresh();
}

function show(url, prefill) {
    openModal(url, { prefill });
}

function cell(photo) {
    const item = document.createElement("li");
    const picture = document.createElement("img");

    picture.src = `/api/photo/${photo.photo_id}`;
    picture.alt = "";

    const resize = document.createElement("button");
    resize.type = "button";
    resize.textContent = "Resize";
    resize.addEventListener("click", () => show(
        "/tools/resize_photo", { photo: photo.reference }));

    item.append(picture, resize);

    return item;
}

async function refresh() {
    grid.replaceChildren(...(await photos()).map(cell));
}

document.getElementById("new").addEventListener(
    "click", () => run("/tools/add_photo"));
document.getElementById("stats").addEventListener(
    "click", () => show("/tools/stats"));
document.getElementById("thumbs").addEventListener(
    "click", () => show("/tools/bulk_thumbnails"));

await refresh();
</script>
"""

app = FastAPI()
app.mount("/tools", app_of([add_photo, resize_photo, stats, bulk_thumbnails]))


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    """Serve the host page that opens each function in a modal."""
    return PAGE


@app.get("/api/photos")
def list_photos() -> list[dict]:
    return [
        {"photo_id": i, "reference": Path(path).name}
        for i, path in sorted(PHOTOS.items())
    ]


@app.get("/api/photo/{photo_id}")
def photo(photo_id: int) -> FileResponse:
    """Serve a photo from the path the application kept."""
    return FileResponse(PHOTOS[photo_id])


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
