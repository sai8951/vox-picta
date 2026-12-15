"""Keep the optional developer build out of GitHub Pages, even on a rebuild."""

import sys
from zipfile import ZipFile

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
    assert (public / "assets/Happy_Birthday_Vox-Picta.png").is_file()
    assert len(list(public.rglob("*.png"))) == 1
    for path in public.iterdir():
        if path.suffix in {".js", ".css", ".html"}:
            text = path.read_text()
            assert all(word not in text for word in ("debug", "inspector", "trace.json"))
    with ZipFile(public / "runtime/vox-picta.zip") as bundle:
        assert "vox_picta/diagnostics.py" not in bundle.namelist()

    preview = tmp_path / "build/preview"
    assert (preview / "debug.js").exists()
    with ZipFile(preview / "runtime/vox-picta.zip") as bundle:
        assert "vox_picta/diagnostics.py" in bundle.namelist()
