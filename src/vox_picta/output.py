"""Save complete PNG files while protecting existing output paths."""

from os import link
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL.Image import Image


def save_png(image: Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".png") as temporary:
        image.save(temporary, format="PNG")
        temporary.flush()
        # Publish the completed file atomically. link fails if the destination exists.
        link(temporary.name, path)
