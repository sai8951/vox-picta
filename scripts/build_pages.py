"""Build the static Vox Picta site with pinned browser dependencies."""

import argparse
import gzip
import hashlib
import json
from importlib.metadata import distribution
import shutil
import tarfile
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_FILES = (
    "index.html", "libraries.html", "style.css", "app.js", "engine.js", "art-worker.js",
    "i18n.js", "audio.js", "capture.js", "microphone.js", "silence.js", "share.js",
    "assets/Happy_Birthday_Vox-Picta.m4a", "assets/Happy_Birthday_Vox-Picta.webp",
    "assets/vox-picta-favicon.ico", "assets/vox-picta-favicon.svg",
)
CACHE = ROOT / "build" / "pages-runtime"
PYODIDE_VERSION = "0.28.3"
PYODIDE_URL = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
PYODIDE_LICENSE = f"https://raw.githubusercontent.com/pyodide/pyodide/{PYODIDE_VERSION}/LICENSE"
PYODIDE_FILES = (
    "pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json",
)
FFMPEG_VERSION = "0.12.15"
FFMPEG_URL = f"https://registry.npmjs.org/@ffmpeg/ffmpeg/-/ffmpeg-{FFMPEG_VERSION}.tgz"
FFMPEG_LICENSE = "https://raw.githubusercontent.com/ffmpegwasm/ffmpeg.wasm/v12.15/LICENSE"
BROWSER_MODULES = ("__init__", "mapping",
                   "style", "composition", "pipeline", "render")


def download(url: str) -> bytes:
    with urlopen(url, timeout=90) as response:
        return response.read()


def cached_download(url: str, destination: Path) -> Path:
    if not destination.is_file():
        destination.write_bytes(download(url))
    return destination


def fetch_pyodide(directory: Path, name: str, checksum: str | None = None) -> None:
    destination = directory / name
    if destination.is_file():
        if checksum is None or hashlib.sha256(destination.read_bytes()).hexdigest() == checksum:
            return
    data = download(PYODIDE_URL + name)
    if checksum is not None and hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"Checksum mismatch for {name}")
    destination.write_bytes(data)


def build_pyodide(output: Path) -> None:
    cache = CACHE / f"pyodide-{PYODIDE_VERSION}"
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as workers:
        list(workers.map(lambda name: fetch_pyodide(cache, name), PYODIDE_FILES))
        packages = json.loads((cache / "pyodide-lock.json").read_text())["packages"]
        selected = set()
        pending = ["numpy", "pillow"]
        while pending:
            name = pending.pop()
            if name not in selected:
                selected.add(name)
                pending.extend(packages[name]["depends"])
        wheels = [(packages[name]["file_name"], packages[name]["sha256"]) for name in selected]
        list(workers.map(lambda wheel: fetch_pyodide(cache, *wheel), wheels))
    cached_download(PYODIDE_LICENSE, cache / "LICENSE")
    # Include a compressed payload for static hosts that serve WebAssembly as-is.
    compressed_wasm = cache / "pyodide.asm.wasm.gz"
    if not compressed_wasm.is_file():
        wasm = (cache / "pyodide.asm.wasm").read_bytes()
        compressed_wasm.write_bytes(gzip.compress(wasm, compresslevel=6, mtime=0))
    destination = output / "runtime" / "pyodide"
    destination.mkdir(parents=True)
    for name in (*PYODIDE_FILES, "LICENSE", compressed_wasm.name, *(wheel for wheel, _ in wheels)):
        shutil.copyfile(cache / name, destination / name)


def build_ffmpeg_wrapper(output: Path) -> None:
    cache = cached_download(FFMPEG_URL, CACHE / f"ffmpeg-{FFMPEG_VERSION}.tgz")
    destination = output / "runtime" / "ffmpeg"
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=BytesIO(cache.read_bytes()), mode="r:gz") as archive:
        for member in archive.getmembers():
            path = Path(member.name)
            if member.isfile() and path.parent == Path("package/dist/esm") and path.suffix == ".js":
                with archive.extractfile(member) as source:
                    (destination / path.name).write_bytes(source.read())
    notice = cached_download(FFMPEG_LICENSE, CACHE / f"ffmpeg-{FFMPEG_VERSION}-LICENSE")
    shutil.copyfile(notice, destination / "LICENSE")


def bundle_site(output: Path, preview: bool) -> None:
    web = ROOT / "web"
    (output / "assets").mkdir()
    for name in PUBLIC_FILES:
        shutil.copyfile(web / name, output / name)
    modules = BROWSER_MODULES
    if preview:
        shutil.copyfile(web / "preview" / "edition.js", output / "edition.js")
        shutil.copyfile(web / "preview" / "debug.js", output / "debug.js")
        with (output / "style.css").open("ab") as css:
            css.write((web / "preview" / "debug.css").read_bytes())
        modules += ("diagnostics",)
    else:
        shutil.copyfile(web / "edition.js", output / "edition.js")
    build_pyodide(output)
    build_ffmpeg_wrapper(output)
    mono = distribution("sonivestigia")
    if mono.version != "0.1.0.dev0":
        raise RuntimeError(f"Expected Sonivestigia 0.1.0.dev0, got {mono.version}")
    files = {str(f): f for f in mono.files or ()}
    if "sonivestigia/mono/stream.py" not in files:
        raise RuntimeError("Install the Sonivestigia wheel (not editable) before building")
    license_file = next(f for name, f in files.items() if name.endswith(".dist-info/licenses/LICENSE"))
    shutil.copyfile(license_file.locate(), output / "runtime" / "sonivestigia-LICENSE.txt")
    with ZipFile(output / "runtime" / "vox-picta.zip", "w", ZIP_DEFLATED) as bundle:
        for name, file in files.items():
            if name.startswith("sonivestigia/") and name.endswith(".py"):
                bundle.write(file.locate(), arcname=name)
        bundle.write(license_file.locate(), arcname="sonivestigia/LICENSE")
        for module in modules:
            name = f"vox_picta/{module}.py"
            bundle.write(ROOT / "src" / name, arcname=name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true",
                        help="Include the local inspector in build/preview only")
    parser.add_argument("--local", action="store_true", help="Build in build/mono without touching dist")
    args = parser.parse_args()
    target = ROOT / "build" / "preview" if args.preview else ROOT / "dist"
    if args.local:
        target = ROOT / "build" / "mono" / ("preview" if args.preview else "site")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Never merge a public build with older files or a developer preview.
    with TemporaryDirectory(dir=target.parent) as temp:
        site = Path(temp) / "site"
        site.mkdir()
        bundle_site(site, args.preview)
        if target.exists():
            target.rename(Path(temp) / "previous")
        site.rename(target)
    print(f"Built {target}")


if __name__ == "__main__":
    main()
