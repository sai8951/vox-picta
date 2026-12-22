# Vox Picta after Sonivestigia publication

> **Historical plan.** Vox Picta adopted Sonivestigia 0.1.0 in commit `9d06747`.

Plan only. Based on Vox Picta `dev/sonivestigia_pkg` at `222f02a`.
Start after the 0.1.0 wheel is available and its SHA-256 matches the approved
release manifest. Until then use the locally verified wheel for experiments.
Keep the production site unchanged throughout validation.

## Files and dependency policy

| Vox Picta file | Planned change |
| --- | --- |
| README.md | Link to the clean CLI and browser instructions. Explain local processing, the exact Mono dependency and which build is deployed. |
| TECHNICAL.md | Replace the sibling checkout, dev wheel and PYTHONPATH trial with the steps below. Keep optional Spleeter isolated. |
| pyproject.toml | Replace the dev pin with `sonivestigia==0.1.0`. Keep Python 3.13, NumPy 2.x, Pillow, PyYAML and SoundFile constraints. |
| environment.yml | Keep conda-forge Python, NumPy, Pillow, PyYAML, pysoundfile, FFmpeg, pytest, setuptools and pip. Install the pinned wheel explicitly after activation. A bare `--no-deps` install currently misses it. |
| scripts/build_pages.py | Replace the dev version guard. Read the exact requirement from pyproject.toml with tomllib. Require a matching installed wheel, all packaged Python files and the MIT license. |
| .github/workflows/pages.yml | Add a build-only check for pull requests and a dependency installation step before building. Watch metadata, lock and environment files too. Restrict production deployment to approved main builds. |
| web/art-worker.js, web/libraries.html, tests | Keep local archive loading, update attribution and test the bundled version, license and network behavior. |

## Proposed post-publication installation

Add a reviewed `requirements/mono.txt` containing the exact pin and the
published wheel hash in pip hash syntax. Check in CI that it agrees with
pyproject.toml. Update the pin and hash together on intentional upgrades.
Use a fresh checkout without the sibling library or any local wheel paths.
Run these commands only after publishing and applying the above changes.

```sh
unset PYTHONPATH
conda env create -n vox-clean -f environment.yml
conda activate vox-clean
python -m pip install --only-binary=:all: --no-deps --require-hashes -r requirements/mono.txt
python -m pip install --no-build-isolation --no-deps .
python -m pip check
python -I -c "from importlib.metadata import version; assert version('sonivestigia') == '0.1.0'"
python -m pytest -q tests
vox-picta --whisper web/assets/Happy_Birthday_Vox-Picta.m4a build-birthday.png
```

Use `-e .` only for local app development. Keep optional microphone and
separation packages out of the basic installation. Check that the console
entry point works from outside the checkout too.

## Browser and Pages

1. In a second empty Python 3.13 environment install only the pinned wheel
   with the same hash-checked pip command. The static builder uses package
   metadata and does not execute native NumPy. Keep the Pyodide-specific
   NumPy and Pillow wheels in the site's existing runtime bundle.
2. Build with `python scripts/build_pages.py` and again with `--preview`.
   Use the wheel as the build input. As in the trial, copy its Python tree
   into `runtime/vox-picta.zip` with the app modules and include the exact
   MIT text both inside the ZIP and as `runtime/sonivestigia-LICENSE.txt`.
   Record the resolved version and wheel hash in a build manifest. Reject
   missing files, editable installs, mismatches and duplicate module paths.
3. The worker fetches the same-origin archive and unpacks it into /artwork.
   No second wheel copy, runtime pip, micropip, PyPI or package CDN lookup
   is needed for Sonivestigia. Serve Pyodide and its scientific packages
   locally too. Audit media codecs separately before claiming full offline use.
4. Start with empty build and browser caches. Run the Chrome/Playwright
   suite with Node and FFmpeg available. Fail on attempted package-index
   requests, including files.pythonhosted.org. Check the cold start,
   microphone and sample, all four styles, chunk invariance, deterministic
   repeats, silence and the absence of audio or artwork uploads. Compare
   decoded pixels in a fixed environment. Retest on iPhone over HTTPS.
5. Deploy only the tested public dist, excluding the inspector, private
   media and local test material. Keep the previous artifact for rollback.
   If deployment fails restore it and revert the dependency update together.
