"""Save complete PNG files while protecting existing output paths."""

from contextlib import contextmanager
from itertools import count
from os import link
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL.Image import Image


def _numbered(path: Path, index: int) -> Path:
    return path if not index else path.with_name(f"{path.stem}_{index:03d}{path.suffix}")


@contextmanager
def save_painting(image: Image, path: Path, debug_json: Path | None = None):
    """Publish a PNG and yield its path and optional matching trace stream."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if debug_json:
        debug_json.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".png") as temporary:
        image.save(temporary, format="PNG")
        temporary.flush()
        for index in count():
            target = _numbered(path, index)
            if target.exists() or target.is_symlink():
                continue
            # Claim the trace first. Only remove our own empty reservation
            # if another writer wins the PNG name in the meantime.
            trace = None
            if debug_json:
                candidate = _numbered(debug_json, index)
                try:
                    trace = candidate.open("x", encoding="utf-8")
                except FileExistsError:
                    continue
            try:
                link(temporary.name, target)
            except OSError as error:
                if trace:
                    trace.close()
                    candidate.unlink()
                if isinstance(error, FileExistsError):
                    continue
                raise
            break
    try:
        yield target, trace
    finally:
        if trace:
            trace.close()


def save_png(image: Image, path: Path) -> Path:
    with save_painting(image, path) as (saved, _):
        return saved
