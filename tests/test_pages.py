"""Keep the optional developer build out of GitHub Pages, even on a rebuild."""

import sys
import tomllib
from zipfile import ZipFile

import yaml

from scripts import build_pages


def test_pages_excludes_preview_and_stale_files(tmp_path, monkeypatch):
    # Use the actual web and Python sources, with no runtime downloads.
    source = build_pages.ROOT
    monkeypatch.setattr(build_pages, "ROOT", tmp_path)
    for name in ("web", "src"):
        (tmp_path / name).symlink_to(source / name, target_is_directory=True)
    monkeypatch.setattr(build_pages, "build_pyodide", lambda out: (out / "runtime").mkdir())
    monkeypatch.setattr(build_pages, "build_ffmpeg_wrapper", lambda out: None)

    public = tmp_path / "dist"
    public.mkdir()
    (public / "debug.js").write_text("stale")
    monkeypatch.setattr(sys, "argv", ["build_pages.py"])
    build_pages.main()
    monkeypatch.setattr(sys, "argv", ["build_pages.py", "--preview"])
    build_pages.main()

    assert not (public / "debug.js").exists()
    assert not (public / "preview").exists()
    assert (public / "assets/Happy_Birthday_Vox-Picta.webp").is_file()
    assert not list(public.rglob("*.png"))
    for path in public.iterdir():
        if path.suffix in {".js", ".css", ".html"}:
            text = path.read_text()
            assert all(word not in text for word in ("debug", "inspector", "trace.json"))
    with ZipFile(public / "runtime/vox-picta.zip") as bundle:
        assert "vox_picta/diagnostics.py" not in bundle.namelist()
        assert "sonivestigia/mono/stream.py" in bundle.namelist()
        assert bundle.read("sonivestigia/LICENSE") == (public / "runtime/sonivestigia-LICENSE.txt").read_bytes()

    preview = tmp_path / "build/preview"
    assert (preview / "debug.js").exists()
    with ZipFile(preview / "runtime/vox-picta.zip") as bundle:
        assert "vox_picta/diagnostics.py" in bundle.namelist()


def test_sonivestigia_pin_matches_cli_and_pages():
    root = build_pages.ROOT
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    pin, = [dep for dep in project["dependencies"] if dep.startswith("sonivestigia==")]
    environment = yaml.safe_load((root / "environment.yml").read_text())
    assert any(isinstance(dep, dict) and pin in dep.get("pip", [])
               for dep in environment["dependencies"])
    workflow = yaml.safe_load((root / ".github/workflows/pages.yml").read_text())
    steps = workflow["jobs"]["build"]["steps"]
    assert any(pin in step.get("run", "").split() for step in steps)
    assert f"Sonivestigia Mono {pin.split('==')[1]} " in (root / "web/libraries.html").read_text()
