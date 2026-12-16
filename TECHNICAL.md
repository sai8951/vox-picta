# 🛠️ Vox Picta — Technical Documentation

[← Back to Vox Picta](README.md)

- [Technical Overview](#technical-overview)
- [Run Locally](#run-locally)
  - [Set up the Python environment](#set-up-the-python-environment)
  - [Supported input file extensions](#supported-input-file-extensions)
  - [Run from a YAML file](#run-from-a-yaml-file)
  - [Run with command-line arguments](#run-with-command-line-arguments)
- [Optional Vocal Source Separation](#optional-vocal-source-separation)
- [Technical References](#technical-references)

---

<a name="technical-overview"></a>

## 🛠️ Technical Overview

The **browser and local CLI share the same Python analysis, brush mapping, composition, and rendering code**. Each performance passes through a series of steps that keep the sound, the movement of the brush, and the final image distinct.

1. **Listen.** The CLI reads audio in blocks with SoundFile and uses FFmpeg to extract audio from media containers. The browser runs Python in a Web Worker with Pyodide. With AudioWorklet, analysis begins while you sing. The MediaRecorder fallback waits for the recording to finish.
2. **Measure.** A streaming resampler feeds a common 22.05 kHz timeline. NumPy-based YIN estimates fundamental frequency (F0) and confidence in centered 1,024-sample windows, 256 samples apart. The engine also tracks RMS level, harmonic content, spectral centroid, flatness, and changes in the spectrum.
3. **Find gestures.** Pitch continuity, attacks, level changes, and spectral changes help distinguish a new note from movement within a note. In whisper mode, the engine estimates the first two formants (F1 and F2) from broad peaks in the spectral envelope. Stable resonances can bridge a brief pitch dropout. Moving resonances and a changing amplitude envelope can support detection of an articulated whisper even when F0 is absent. The engine leaves F0 undefined for unpitched whispers and paints them in white.
4. **Move the brush.** Each event becomes a sequence of timed brush positions, widths, pressures, colors, and pigment densities. The pitch trend drives hue and vertical motion. Measured vibrato displaces the brush perpendicular to its path. Smoothed signal level in dBFS controls width on a fixed scale, so microphone gain and distance matter. The timbre setting uses periodicity, harmonic content, spectral flatness, and attacks to vary opacity within a stroke.
5. **Compose and paint.** Once the performance ends, the `field` layout uses register, dynamics, phrase lengths, pauses, and vocal density to place the gestures. The composition expands with voiced time, then increasingly builds up in layers. In the browser’s timbre mode, local pigment buildup affects how a wash settles and where a thick stroke catches on earlier layers. Pillow produces the final PNG.

### Memory and reproducibility

The engine releases processed audio blocks and converts completed phrases into brush commands as it goes. Normal rendering discards their detailed frame histories. For dense paintings, the renderer can work at a reduced internal resolution while keeping the output at 1600 × 900. Long uninterrupted phrases, accumulated brush commands, and optional debug traces still use memory.

Decoding has its own costs. The CLI may use a temporary WAV for media files. The browser streams supported WAV files, can decode short clips in full, and can load the ffmpeg.wasm decoder from a CDN to process longer or unsupported formats locally.

Composition and pigment textures are deterministic for the same decoded samples, settings, and software environment. Keep the source recording, options, and dependency versions for repeat experiments. Different decoders or platforms can change samples or PNG bytes. A quiet voice can be missed, and an instrument can be mistaken for a voice.

---

<a name="run-locally"></a>

## 💻 Run Locally

Set up the environment once, then **choose one way to run the CLI**.

- [Run from a YAML file](#run-from-a-yaml-file) to reuse your settings across recordings. This is the recommended starting point.
- [Run with command-line arguments](#run-with-command-line-arguments) to specify the input, output, and options for a single run.

### Set up the Python environment

The standard setup works without Spleeter. For [optional vocal separation](#optional-vocal-source-separation), add the separate Spleeter environment after completing these steps.

Install [Conda](https://docs.conda.io/projects/conda/en/stable/user-guide/install/index.html). The examples use a macOS or Linux shell. Replace `path/to/vox-picta` with the path to your checkout. The main environment includes Python 3.13, NumPy, Pillow, PyYAML, SoundFile, and FFmpeg.

```bash
cd path/to/vox-picta
conda env create --file environment.yml
conda activate voxpicta
python -m pip install --no-index --no-deps --no-build-isolation -e .
```

If you already have a `voxpicta` environment without PyYAML, run `conda install -n voxpicta -c conda-forge pyyaml`.

#### Microphone setup

For microphone input with either method, install the recording dependency once. Skip this step for audio and video files.

```bash
conda install -n voxpicta --override-channels -c conda-forge 'python-sounddevice>=0.5,<0.6'
```

Grant microphone access if prompted. The CLI normally analyzes audio as you record.

### Supported input file extensions

Both CLI methods accept the same audio and video files.

- **Audio** — `.m4a`, `.wav`, `.mp3`, `.flac`, `.ogg`, `.opus`, `.aif`, `.aiff`, `.caf`, `.au`, `.w64`
- **Video** — `.mp4`, `.mov`, `.m4v`, `.webm`, `.mkv`, `.avi`, `.3gp`, `.ogv`

FFmpeg reads the first audio track from M4A and the video formats above. Video frames have no effect on the painting. SoundFile reads other audio files. The codecs available in your installation determine which files can be decoded.

### Run from a YAML file

#### Prepare your local settings once

After [setting up the Python environment](#set-up-the-python-environment), copy [cli_config_example.yaml](config/cli_config_example.yaml) from the repository root. Git ignores your local `cli_config.yaml`, and `cp -n` preserves any settings you already have.

```bash
cp -n config/cli_config_example.yaml config/cli_config.yaml
```

#### Choose your input

**Try the included recording.** In `config/cli_config.yaml`, change `mode: mic` to `mode: file`. These are the settings for *Happy Birthday, Vox Picta*. You can leave the other settings in place.

```yaml
mode: file
input: web/assets/Happy_Birthday_Vox-Picta.m4a
output: outputs/birthday.png
```

To paint your own audio or video, keep `mode: file` and change `input`. For example, use `input: recordings/take.mov` for a video. Paths can be absolute or relative to the directory where you run the command.

**Sing into the microphone.** The example defaults to `mode: mic`. Complete the [microphone setup](#microphone-setup) once. You can keep the file path in `input` when you switch modes.

```yaml
mode: mic
record: null  # No time limit. Press Enter to finish and save.
```

Set `record: 30` to stop after 30 seconds or when you press Enter, whichever comes first. Ctrl+C cancels the run.

#### Start the CLI

In a new terminal, run these commands. If you are already in the repository root with `voxpicta` active, just run the last line.

```bash
cd path/to/vox-picta
conda activate voxpicta
python src/vox_picta/cli.py --config config/cli_config.yaml
```

The installed command also accepts `vox-picta --config config/cli_config.yaml`. Use `--config` on its own.

In microphone mode, **press Enter in the terminal when you finish singing**. In file mode, rendering starts automatically after analysis.

```text
🎨 Rendering...
🎊 Successfully Saved outputs/birthday.png 🥳🎉
```

Vox Picta creates missing output directories and prints the saved path. Repeated runs keep each painting as `birthday.png`, `birthday_001.png`, `birthday_002.png`, and so on.

Set `debug_json: true` to save a matching trace such as `birthday_001.json` beside the PNG. You can also specify a separate JSON path. If either name is taken, both files advance to the next available number.

### Run with command-line arguments

This method needs no YAML file. In a new terminal, open the repository and activate the environment.

```bash
cd path/to/vox-picta
conda activate voxpicta
```

Choose one of the examples below. Run `vox-picta --help` to see all available options.

#### Paint the included recording

```bash
vox-picta --whisper web/assets/Happy_Birthday_Vox-Picta.m4a outputs/birthday.png
```

Use `--whisper` to match the browser and example YAML settings, including timbre-sensitive layering and cool-edged white whispers. With no style flags, the CLI uses `glaze` layering with whisper detection off. Use `--layers timbre` on its own for voice-sensitive layering without unpitched whispers.

#### Generate a painting from a video

```bash
vox-picta recordings/take.mov outputs/take-from-video.png
```

Only the audio track contributes to the painting.

#### Record directly from a microphone

After [microphone setup](#microphone-setup), use `--until-enter` to sing without a time limit. Press Enter to finish and save, or use `--record 10` instead to set a ten-second limit.

```bash
vox-picta --until-enter outputs/live.png
```

<a name="optional-vocal-source-separation"></a>

### Optional Vocal Source Separation

**Local CLI only · Experimental · Off by default.** The `--split` option uses [Deezer’s Spleeter](https://github.com/deezer/spleeter) to estimate a vocal track before painting. Separation is unavailable in both the hosted app and locally served browser builds.

#### Happy Birthday, three ways

[🎙️ Listen to the original solo vocal (M4A)](web/assets/Happy_Birthday_Vox-Picta.m4a)  
[🎧 Listen with accompaniment (WAV, 23 s)](docs/audio/happy-birthday-mix.wav)

We mixed the creator’s *Happy Birthday* vocal with chords and percussion synthesized locally from sine waves and noise. The backing track was about 6 dB louder than the voice. All three paintings use the same mix and `--whisper` settings. Select a painting to open the full-size PNG.

| Full mix | Vocals only | Vocals over accompaniment |
| :---: | :---: | :---: |
| [![Red arcs and blue splashes spread across the paper.](docs/images/happy-birthday-mix.png)](docs/images/happy-birthday-mix.png) | [![Gold, green and blue strokes cross the warm paper.](docs/images/happy-birthday-vocals.png)](docs/images/happy-birthday-vocals.png) | [![The same strokes float over pale ochre, green and indigo washes.](docs/images/happy-birthday-underpainting.png)](docs/images/happy-birthday-underpainting.png) |
| *Voice and instruments together produce 47 marks.* | *Spleeter isolates the voice, leaving 28 marks.* | *The same 28 marks sit over a wash painted by the backing track.* |

The original solo recording produced 23 marks. Separation can also take away breath, rasp, or the fragile end of a note. In a separate test, a soft, breathy synthetic voice left 11 marks before separation and none afterward.

#### Set up the separation worker

<details>
<summary>Create the isolated Spleeter environment</summary>

Complete the main setup first. Spleeter runs in a separate process with its own Python interpreter. These commands target the legacy versions used for the experiment. Keep them isolated from the Python 3.13 environment. Availability of older packages depends on your platform.

```sh
conda create -n vox-spleeter --override-channels -c conda-forge python=3.8.20 pip
conda run -n vox-spleeter python -m pip install \
  "spleeter==2.3.2" "tensorflow==2.13.0" "librosa==0.8.1" \
  "numpy==1.22.4" "numba==0.55.2" "protobuf==3.20.3"
```

Run these exports in each new terminal from the repository root. `VOX_SPLEETER_PYTHON` must be the absolute path to a trusted interpreter. `VOX_SPLEETER_MODELS` points to the **parent** of `2stems/`. The last command checks that the required Spleeter API is available.

```sh
export VOX_SPLEETER_PYTHON="$(conda run -n vox-spleeter python -c 'import sys; print(sys.executable)')"
export VOX_SPLEETER_MODELS="$PWD/pretrained_models"
"$VOX_SPLEETER_PYTHON" -I -c 'from spleeter.audio import STFTBackend; from spleeter.separator import Separator; print(STFTBackend.LIBROSA)'
```

</details>

#### Install the model once

**The pretrained weights are not bundled with Vox Picta.** The CLI checks for local files and stops if they are missing. If you already have the `2stems` model, set `VOX_SPLEETER_MODELS` to its parent directory and skip this step.

<details>
<summary>First installation — download, verify, and unpack the model</summary>

Run this from the same terminal. It downloads the two-stem archive from [Spleeter’s official model release](https://github.com/deezer/spleeter/releases/tag/v1.4.0), checks its SHA-256 against the release manifest, and unpacks it locally.

```sh
conda run --no-capture-output -n voxpicta python - <<'PY'
import hashlib, json, os, shutil, tarfile, tempfile
from pathlib import Path
from urllib.request import urlopen

release = "https://github.com/deezer/spleeter/releases/download/v1.4.0/"
target = Path(os.environ["VOX_SPLEETER_MODELS"]) / "2stems"
with urlopen(release + "checksum.json") as manifest:
    expected = json.load(manifest)["2stems"]
with tempfile.TemporaryFile() as archive:
    with urlopen(release + "2stems.tar.gz") as source:
        shutil.copyfileobj(source, archive)
    archive.seek(0)
    if hashlib.file_digest(archive, "sha256").hexdigest() != expected:
        raise SystemExit("Spleeter model checksum mismatch")
    archive.seek(0)
    with tarfile.open(fileobj=archive, mode="r:gz") as model:
        target.mkdir(parents=True, exist_ok=False)
        model.extractall(target, filter="data")
PY
```

</details>

Check that `2stems/` directly contains `checkpoint`, `model.index`, and `model.data-00000-of-00001`. Once installed, separation runs locally without uploading your recording or saving separate audio tracks.

Spleeter is released under the [MIT License](https://github.com/deezer/spleeter/blob/master/LICENSE). The authors describe the code and pretrained weights as MIT-licensed in the [Distribution section of their paper](https://joss.theoj.org/papers/10.21105/joss.02154.pdf#page=3). Rights to the music and recordings remain separate.

#### Reproduce the three paintings

After [setting up Spleeter](#set-up-the-separation-worker), choose either method below. Both use the [same recording with accompaniment](docs/audio/happy-birthday-mix.wav).

##### Using YAML

Start with the [example settings](config/cli_config_example.yaml). Edit these fields in `config/cli_config.yaml` and keep the painting settings unchanged.

```yaml
mode: file
input: docs/audio/happy-birthday-mix.wav
output: outputs/mix.png
split:
  vocal_split: false
  underpaint: false
```

[Run the YAML command](#start-the-cli) once per row, changing the two settings under `split`. The CLI numbers the output files automatically.

| Painting | `vocal_split` | `underpaint` |
| --- | --- | --- |
| Full mix | `false` | `false` |
| Vocals only | `true` | `false` |
| Vocals over accompaniment | `true` | `true` |

Setting `underpaint: true` automatically enables separation even if `vocal_split` is false.

##### Using command-line arguments

From the repository root with the `voxpicta` environment active, run these three commands.

```bash
take="docs/audio/happy-birthday-mix.wav"
vox-picta --whisper "$take" outputs/mix.png
vox-picta --whisper --split "$take" outputs/vocals.png
vox-picta --whisper --split-underpaint "$take" outputs/underpainting.png
```

The switches are independent. `--split` changes the signal that enters analysis. `--whisper` changes how the engine listens and paints. It cannot restore breath that separation has already removed.

#### Paint the accompaniment beneath the voice

The worker processes overlapping 44.1 kHz stereo windows and crossfades their vocal estimates before feeding mono blocks to the shared analyzer. When recording with either separation mode, the CLI stores the recording in a temporary file and starts separation after capture ends. Allow disk space for the recording.

The worker returns both stems from one pass and crossfades them on the same clock. Each 1.5-second interval of accompaniment contributes a translucent wash near the average position of the vocal brush during that interval. Bass adds indigo, mids add celadon, and treble adds ochre. Louder passages spread more pigment. During instrumental breaks, the wash moves across the paper. Very quiet stretches can leave the paper untouched.

A thin outer wash spreads from each pigment pool into the surrounding paper. Where a vocal stroke and the ground share a similar hue, the ground becomes less saturated and more transparent near the stroke. The pigment centers and vocal brush commands stay in place.

Only the vocal stem drives the brush. A recording with no detected voice can still produce a wash. Separation artifacts can tint the ground, even in an unaccompanied performance. The CLI saves no separate audio tracks.

#### Measured cost of a five-minute painting

<details>
<summary>View desktop benchmark and measurement conditions</summary>

The benchmark ran on an Apple Silicon Mac (macOS, arm64) with Python 3.13 for Vox Picta, the Spleeter environment described above and the model already on disk. All trials used `--whisper`, a five-minute 48 kHz mono WAV (16-bit PCM, two performances joined), and 1600 × 900 PNG output. TensorFlow used four intra-op threads and one inter-op thread.

| Input to analysis | Trials | Elapsed time | CLI peak RSS | Spleeter worker peak RSS |
| --- | ---: | ---: | ---: | ---: |
| Original recording | 1 | 3.03 s | 166 MB | — |
| Extracted vocals | 2 | 13.52–13.80 s | 202–212 MB | 1,286–1,287 MB |

Timing starts at CLI entry after the main Python imports and ends after saving the PNG. It includes worker startup and model loading when enabled. Peak resident memory is reported in decimal MB per process using `getrusage`. The peaks may occur at different times. Read each column separately. Both separation trials produced PNGs with identical SHA-256 hashes. These figures describe this desktop experiment only.

</details>

### Run tests

<details>
<summary>Run the test suite</summary>

```sh
conda run -n voxpicta python -m pytest -q
```

</details>

### Build and preview the browser edition

<details>
<summary>Build the app and open the developer inspector</summary>

Build the site before serving it. The first build downloads runtime dependencies and bundles them with the app in `dist/`.

```sh
conda run -n voxpicta python scripts/build_pages.py

conda run --no-capture-output -n voxpicta python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [the local browser edition](http://127.0.0.1:8000/). The public build excludes the developer inspector and Spleeter.

For a local inspection of the vocal events and their brush commands, build the separate preview and serve it on another port.

```sh
conda run -n voxpicta python scripts/build_pages.py --preview
conda run --no-capture-output -n voxpicta python -m http.server 8001 --bind 127.0.0.1 --directory build/preview
```

Open [the inspector with browser painting settings](http://127.0.0.1:8001/?debug&whisper=1). In the CLI, add `--debug-json outputs/trace.json` to write a new trace file alongside a painting.

</details>

### Deploy to GitHub Pages

<details>
<summary>View deployment instructions</summary>

Select **GitHub Actions** as the publishing source under **Settings → Pages**.

Changes to the web app, Python package, build script, or workflow on `main` trigger **Deploy Vox Picta to GitHub Pages**. You can also run the workflow manually.

The workflow publishes the generated `dist/` directory.

</details>

---

<a name="technical-references"></a>

## 📖 Technical References

- [NumPy](https://numpy.org/)
- [librosa](https://librosa.org/) (optional separation worker)
- [SoundFile](https://python-soundfile.readthedocs.io/en/latest/)
- [FFmpeg](https://ffmpeg.org/)
- [Pillow](https://pillow.readthedocs.io/)
- [PyYAML](https://pyyaml.org/) (CLI configuration)
- [Pyodide](https://pyodide.org/)
- [ffmpeg.wasm](https://ffmpegwasm.netlify.app/)
- [Spleeter](https://github.com/deezer/spleeter)
- [Web Audio API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API)

---

