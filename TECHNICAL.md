<a name="top"></a>

# 🛠️ Vox Picta — Technical Documentation

[← Back to Vox Picta](README.md)

- [Technical Overview](#technical-overview)
- [Run Locally](#run-locally)
  - [Set up the Python environment](#set-up-the-python-environment)
  - [Supported input file extensions](#supported-input-file-extensions)
  - [Run from a YAML file](#run-from-a-yaml-file)
  - [Run with command-line arguments](#run-with-command-line-arguments)
- [Painting Style Settings](#painting-style-settings)
  - [Layout](#layout) · [Palette](#palette) · [Layers](#layers) · [Whisper](#whisper)
- [Optional Vocal Source Separation](#optional-vocal-source-separation)
- [Development and Validation](#development-and-validation)
  - [Run tests](#run-tests)
  - [Sonivestigia Mono 0.2.0](#sonivestigia-mono-020)
- [Browser Edition](#browser-edition)
  - [Build and preview the browser edition](#build-and-preview-the-browser-edition)
  - [Browser regression testing](#browser-regression-testing)
  - [Deploy to GitHub Pages](#deploy-to-github-pages)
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

<p align="right"><a href="#top">↑ Back to Top</a></p>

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
python -m pip check
python -m pytest -q
```

Conda runs pip to install `sonivestigia==0.2.0` from PyPI during environment creation. For an existing environment, clear any old `PYTHONPATH` override for `build/mono-deps`, run `conda env update -n voxpicta -f environment.yml` and repeat the editable install and check above.

Alternatively, with Python 3.13 and FFmpeg on your PATH, run the following from the repository root in a fresh shell.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install '.[test]'
python -m pip check
python -m pytest -q
```

Use the activated environment directly in place of the Conda commands below.

#### Microphone setup

For microphone input with either method, install the recording dependency once. Skip this step for audio and video files.

```bash
conda install -n voxpicta --override-channels -c conda-forge 'python-sounddevice>=0.5,<0.6'
```

In a venv, use `python -m pip install 'sounddevice>=0.5,<0.6'` instead. Grant microphone access if prompted. The CLI normally analyzes audio as you record.

### Supported input file extensions

Both CLI methods accept the same audio and video files.

- **Audio** — `.m4a`, `.wav`, `.mp3`, `.flac`, `.ogg`, `.opus`, `.aif`, `.aiff`, `.caf`, `.au`, `.w64`
- **Video** — `.mp4`, `.mov`, `.m4v`, `.webm`, `.mkv`, `.avi`, `.3gp`, `.ogv`

FFmpeg reads the first audio track from M4A and the video formats above. Video frames have no effect on the painting. SoundFile reads other audio files. The codecs available in your installation determine which files can be decoded.

<p align="right"><a href="#top">↑ Back to Top</a></p>

### Run from a YAML file

#### Prepare your local settings once

After [setting up the Python environment](#set-up-the-python-environment), copy [cli_config_example.yaml](config/cli_config_example.yaml) from the repository root. Git ignores your local `cli_config.yaml`, and `cp -n` preserves any settings you already have.

```bash
cp -n config/cli_config_example.yaml config/cli_config.yaml
```

The [painting style settings](#painting-style-settings) at the end of the file control where marks appear, how they overlap, and how the voice turns into color.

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

In microphone mode, wait for **🔴 REC** before singing. **Press Enter in the terminal when you finish singing.** Recording also stops when the time limit is reached. File input skips both recording messages.

```text
Press Enter to finish and save.
🔴 REC
⏹️ REC STOP
🎨 Rendering...
🎊 Successfully Saved outputs/birthday.png 🥳🎉
```

If rendering or saving fails, the CLI exits with status 1 and reports the cause in the terminal. The message identifies the step that failed.

| Message | What to check |
| --- | --- |
| `❌ Rendering failed 😭` | The painting could not be rendered. If the error is `MemoryError`, free up memory before trying again. |
| `❌ PNG save failed 😭` | Check available disk space and write permissions for the output directory. |
| `❌ JSON save failed 😭` | The PNG is already saved at the path printed above. Check the trace directory and disk space. The JSON file may be incomplete. |

Vox Picta creates missing output directories and prints the saved path. Repeated runs keep each painting as `birthday.png`, `birthday_001.png`, `birthday_002.png`, and so on.

Set `debug_json: true` to save a matching trace such as `birthday_001.json` beside the PNG. You can also specify a separate JSON path. If either name is taken, both files advance to the next available number.

<p align="right"><a href="#top">↑ Back to Top</a></p>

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

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="painting-style-settings"></a>

## 🎨 Painting Style Settings

The browser uses the four settings below. To try a different style locally, edit these lines in `config/cli_config.yaml`. Each line is a top-level YAML key.

```yaml
# Painting style settings
layout: field
palette: iwa
layers: timbre
whisper: cool
```

### Layout

**Where do the marks go?** Choose how the painting uses the space on the page. With just one or two notes, several layouts can look alike. Try a recording with several phrases and pauses to see the difference.

| `layout` | What you’ll see |
| --- | --- |
| `field` | Notes at similar pitches and volumes tend to gather in the same areas, even when sung at different times. A repeated chorus can add color to an earlier cluster. |
| `sweep` | The brush travels back and forth across the page in broad passes. A pause lets it travel farther before the next mark. |
| `phrase` | Groups of notes follow curves shaped by the rise and fall of the melody. Pauses and changes in volume help steer each group. |
| `spiral` | Marks travel around the center at a changing distance, forming loose loops. Higher notes pull the path upward. |
| `current` | The path weaves from side to side while rising and falling at a different rate. Longer passages can cross back over earlier ones. |

### Palette

**What color is a note?** All three palettes use absolute pitch. A given note starts from the same base color across songs within a palette. Voice quality can still change how bright that color looks.

**Why does color change faster in the middle register?** Each palette spans B1–C♯7. Within that range, certain pitches have fixed reference colors. Vox Picta blends smoothly between them. The reference colors sit closer together around C3–F5, so even a small step in the melody can produce a visible shift. Near the low and high ends, the same step generally changes the color more gradually.

For example, `hue` and `mineral` each place 14 of their 17 reference colors between C3 and F5, including both endpoints. The spacing is 2–3 semitones inside this range and 9–13 semitones outside it. These positions stay fixed even if a singer uses only a few notes. A4 gets the same base color whether it is the highest note in one song or the lowest in another.

| `palette` | How pitch becomes color |
| --- | --- |
| `iwa` | Inspired by Japanese mineral pigments (*iwa-enogu*). Closely spaced colors from C3 to F5 give small pitch changes distinct shades, from deep blue at A3 through blue-green at F4 to earthy yellow at F5. Bright notes can pick up a second, contrasting color. |
| `hue` | Sweeps through nearly a full color wheel between C3 and F5. As pitch rises, violet gives way to blue, green, yellow, and red. The voice also controls how vivid each color looks. |
| `mineral` | Blends 17 earthy colors. The middle register moves from deep blue at A3 through teal and moss green to ochre at G4 and burnt orange at A4. Higher notes turn toward plum. |

**Happy Birthday in three palettes**

The [same solo recording](web/assets/Happy_Birthday_Vox-Picta.m4a) produced the same 23 brushstrokes in all three paintings. Only `palette` changed. Follow the stroke just above the center of each painting, or click an image to see it at full size.

| `iwa` | `hue` | `mineral` |
| :---: | :---: | :---: |
| [![Blue and turquoise strokes with a golden accent.](docs/images/happy-birthday-iwa.png)](docs/images/happy-birthday-iwa.png) | [![Deep blue strokes shifting through cyan to bright green.](docs/images/happy-birthday-hue.png)](docs/images/happy-birthday-hue.png) | [![Blue and teal strokes with a moss-green accent.](docs/images/happy-birthday-mineral.png)](docs/images/happy-birthday-mineral.png) |
| *A golden stroke stands out against cool blues.* | *The same stroke turns bright green above the cyan.* | *Moss green sits above softer shades of teal.* |

### Layers

**What happens when two marks overlap?** Imagine a red stroke crossing an earlier blue one. A thin red stroke lets blue show through. A thick one can cover it. This setting controls how much color builds up and which details remain visible.

| `layers` | What changes at an overlap |
| --- | --- |
| `timbre` | Follows the sound of the voice within a note. A clear tone can lay down thick red, then reveal more blue as the voice turns breathy. |
| `articulation` | Emphasizes how notes start and end. A sudden rise in volume adds color, while a fading note leaves a thinner tail. |
| `glaze` | A glaze is a thin, see-through layer of color. Blue shows through the red, and repeated passes gradually deepen the color. |
| `impasto` | Impasto means thick paint. A strong stroke deposits extra color where paint has already built up, making the crossing stand out. |
| `reserve` | Protects strong marks already on the page. A light red stroke leaves much of the blue visible, but a strong accent can still cover it. |
| `balanced` | As the page fills up, each new stroke covers less of the earlier ones. Colors from several passes remain visible together. |
| `recent` | Gives later strokes more influence than `balanced` in a dense painting. The last red pass is easier to pick out. |

### Whisper

**What happens when the voice loses its pitch?** A breathy sung note can still have a detectable pitch and a color. A whisper may have no stable pitch at all. Try singing a vowel and gradually turning it into a whisper.

| `whisper` | What happens as the pitch disappears |
| --- | --- |
| `cool` | Paints a detected whisper in white with a faint blue-gray edge. The cool edge helps the white stand out against the warm paper. |
| `pure` | Paints the same whisper in white with no blue-gray edge. Look for a subtler mark on bare paper and a clearer one over dark colors. |
| `pitch` | Keeps the extra detection for soft, breathy singing. Only sounds with detectable pitch leave marks, so the unpitched end of the whisper disappears. |
| `false` | Turns off the extra breath and whisper detection. Ordinary pitched singing still paints, but very soft sung notes may also drop out. Use the YAML boolean `false` without quotes. |

**Command-line equivalents.** Use `--layout`, `--palette`, `--layers`, and `--whisper-mode` with the values above. For example, `--whisper-mode pure` selects white whispers. The shortcut `--whisper` and YAML `whisper: true` both select `cool`. Omit both whisper flags to disable whisper detection. If you omit `layers`, the CLI chooses `timbre` with whisper detection enabled and `glaze` with it disabled.

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="optional-vocal-source-separation"></a>

## 🎙️ Optional Vocal Source Separation

**Local CLI only · Experimental · Off by default.** The `--split` option uses [Deezer’s Spleeter](https://github.com/deezer/spleeter) to estimate a vocal track before painting. Separation is unavailable in both the hosted app and locally served browser builds.

### Spleeter and Sonivestigia Mono

Vox Picta demonstrates how [Sonivestigia Mono](https://github.com/sai8951/sonivestigia#mono) can work with an external source separation model. Spleeter estimates the vocal track first; Vox Picta passes the decoded mono PCM of that track and its sample rate to Sonivestigia Mono for acoustic feature and vocal event analysis. Vox Picta then maps the analysis to painting gestures.

Spleeter is an optional upstream step, not a Sonivestigia dependency. The two tools run in separate Python environments, and Sonivestigia's acoustic analysis itself requires only NumPy. The same architecture can be used in other applications that need to analyze a dominant voice in a mixed recording. Separation artifacts and overlapping voices may still affect the analysis.

### Happy Birthday, three ways

[🎙️ Listen to the original solo vocal (M4A)](web/assets/Happy_Birthday_Vox-Picta.m4a)  
[🎧 Listen with accompaniment (WAV, 23 s)](docs/audio/happy-birthday-mix.wav)

We mixed the creator’s *Happy Birthday* vocal with chords and percussion synthesized locally from sine waves and noise. The backing track was about 6 dB louder than the voice. All three paintings use the same mix and `--whisper` settings. Select a painting to open the full-size PNG.

| Full mix | Vocals only | Vocals over accompaniment |
| :---: | :---: | :---: |
| [![Red arcs and blue splashes spread across the paper.](docs/images/happy-birthday-mix.png)](docs/images/happy-birthday-mix.png) | [![Gold, green and blue strokes cross the warm paper.](docs/images/happy-birthday-vocals.png)](docs/images/happy-birthday-vocals.png) | [![The same strokes float over pale ochre, green and indigo washes.](docs/images/happy-birthday-underpainting.png)](docs/images/happy-birthday-underpainting.png) |
| *Voice and instruments together produce 47 marks.* | *Spleeter isolates the voice, leaving 28 marks.* | *The same 28 marks sit over a wash painted by the backing track.* |

The original solo recording produced 23 marks. Separation can also take away breath, rasp, or the fragile end of a note. In a separate test, a soft, breathy synthetic voice left 11 marks before separation and none afterward.

### Set up the separation worker

**Always run the CLI from `voxpicta`, even when separation is enabled.** After the one-time environment and model setup below, run these commands from the repository root.

```bash
conda activate voxpicta
python src/vox_picta/cli.py --config config/cli_config.yaml
```

Vox Picta uses Python 3.13 and NumPy 2.x for analysis and painting. The tested Spleeter 2.3.2 setup uses Python 3.8, NumPy 1.22.4 and older versions of TensorFlow and Numba. The two sets of dependencies are incompatible. The CLI starts a separate process using the Python interpreter in `vox-spleeter` and reads the separated audio back into `voxpicta`. Your terminal stays in `voxpicta` throughout.

The CLI looks up the `vox-spleeter` Conda environment and checks the local model only when `split.vocal_split` or `split.underpaint` is enabled, or when you pass `--split` or `--split-underpaint`. Ordinary runs skip both checks. The CLI never installs dependencies or downloads weights.

<details>
<summary>Create the isolated Spleeter environment</summary>

Complete the main setup first. Availability of older packages depends on your platform.

```sh
conda create -n vox-spleeter --override-channels -c conda-forge python=3.8.20 pip
conda run -n vox-spleeter python -m pip install \
  "spleeter==2.3.2" "tensorflow==2.13.0" "librosa==0.8.1" \
  "numpy==1.22.4" "numba==0.55.2" "protobuf==3.20.3"
```

Check that the worker can import the required Spleeter API.

```sh
conda run -n vox-spleeter python -I -c 'from spleeter.audio import STFTBackend; from spleeter.separator import Separator; print(STFTBackend.LIBROSA)'
```

</details>

### Install the model once

**The pretrained weights are not bundled with Vox Picta.** If you already have the model, copy its `2stems` directory into `pretrained_models/` at the repository root. The CLI locates this directory from the installed source file, independent of the working directory.

<details>
<summary>First installation — download, verify, and unpack the model</summary>

Run this manual setup command from the repository root. It downloads the two-stem archive from [Spleeter’s official model release](https://github.com/deezer/spleeter/releases/tag/v1.4.0), checks its SHA-256 against the release manifest, and unpacks it locally.

```sh
conda run --no-capture-output -n voxpicta python - <<'PY'
import hashlib, json, shutil, tarfile, tempfile
from pathlib import Path
from urllib.request import urlopen

release = "https://github.com/deezer/spleeter/releases/download/v1.4.0/"
target = Path("pretrained_models/2stems")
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

Check that `pretrained_models/2stems/` directly contains `checkpoint`, `model.index`, and `model.data-00000-of-00001`. Once installed, separation runs locally without uploading your recording or saving separate audio tracks.

**Optional overrides.** If set, `VOX_SPLEETER_PYTHON` selects an absolute path to a trusted Python executable and bypasses Conda discovery. `VOX_SPLEETER_MODELS` selects the parent of `2stems/`. Each setting overrides only its own default. If an override is invalid, correct it or unset it to restore automatic lookup.

### If Spleeter fails to start

The CLI reports the problem in the terminal and exits before microphone recording begins.

- If Conda cannot find `vox-spleeter`, run `conda env list`. If the environment is missing, [create the separation worker](#set-up-the-separation-worker).
- If a Python import fails, check the interpreter path printed in the terminal. In Bash or Zsh, run `unset VOX_SPLEETER_PYTHON` to clear a stale override. Check the package versions in `vox-spleeter` against the setup commands above.
- If model files are missing, [install the model](#install-the-model-once) or correct the path to its parent directory.

Spleeter is released under the [MIT License](https://github.com/deezer/spleeter/blob/master/LICENSE). The authors describe the code and pretrained weights as MIT-licensed in the [Distribution section of their paper](https://joss.theoj.org/papers/10.21105/joss.02154.pdf#page=3). Rights to the music and recordings remain separate.

### Reproduce the three paintings

After [setting up Spleeter](#set-up-the-separation-worker), choose either method below. Both use the [same recording with accompaniment](docs/audio/happy-birthday-mix.wav).

#### Using YAML

Start with the [example settings](config/cli_config_example.yaml). Edit these fields in `config/cli_config.yaml` and keep the painting settings unchanged.

```yaml
mode: file
input: docs/audio/happy-birthday-mix.wav
output: outputs/mix.png
split:
  vocal_split: false
  underpaint: false
```

Run the same command once per row, changing only the two settings under `split`. The CLI numbers the output files automatically.

```bash
python src/vox_picta/cli.py --config config/cli_config.yaml
```

| Painting | `vocal_split` | `underpaint` |
| --- | --- | --- |
| Full mix | `false` | `false` |
| Vocals only | `true` | `false` |
| Vocals over accompaniment | `true` | `true` |

Setting `underpaint: true` automatically enables separation even if `vocal_split` is false.

#### Using command-line arguments

From the repository root with the `voxpicta` environment active, run these three commands.

```bash
take="docs/audio/happy-birthday-mix.wav"
vox-picta --whisper "$take" outputs/mix.png
vox-picta --whisper --split "$take" outputs/vocals.png
vox-picta --whisper --split-underpaint "$take" outputs/underpainting.png
```

The switches are independent. `--split` changes the signal that enters analysis. `--whisper` changes how the engine listens and paints. It cannot restore breath that separation has already removed.

### Paint the accompaniment beneath the voice

The worker processes overlapping 44.1 kHz stereo windows and crossfades their vocal estimates before feeding mono blocks to the shared analyzer. When recording with either separation mode, the CLI stores the recording in a temporary file and starts separation after capture ends. Allow disk space for the recording.

The worker returns both stems from one pass and crossfades them on the same clock. Each 1.5-second interval of accompaniment contributes a translucent wash near the average position of the vocal brush during that interval. Bass adds indigo, mids add celadon, and treble adds ochre. Louder passages spread more pigment. During instrumental breaks, the wash moves across the paper. Very quiet stretches can leave the paper untouched.

A thin outer wash spreads from each pigment pool into the surrounding paper. Where a vocal stroke and the ground share a similar hue, the ground becomes less saturated and more transparent near the stroke. The pigment centers and vocal brush commands stay in place.

Only the vocal stem drives the brush. A recording with no detected voice can still produce a wash. Separation artifacts can tint the ground, even in an unaccompanied performance. The CLI saves no separate audio tracks.

### Measured cost of a five-minute painting

<details>
<summary>View desktop benchmark and measurement conditions</summary>

The benchmark ran on an Apple Silicon Mac (macOS, arm64) with Python 3.13 for Vox Picta, the Spleeter environment described above and the model already on disk. All trials used `--whisper`, a five-minute 48 kHz mono WAV (16-bit PCM, two performances joined), and 1600 × 900 PNG output. TensorFlow used four intra-op threads and one inter-op thread.

| Input to analysis | Trials | Elapsed time | CLI peak RSS | Spleeter worker peak RSS |
| --- | ---: | ---: | ---: | ---: |
| Original recording | 1 | 3.03 s | 166 MB | — |
| Extracted vocals | 2 | 13.52–13.80 s | 202–212 MB | 1,286–1,287 MB |

Timing starts at CLI entry after the main Python imports and ends after saving the PNG. It includes worker startup and model loading when enabled. Peak resident memory is reported in decimal MB per process using `getrusage`. The peaks may occur at different times. Read each column separately. Both separation trials produced PNGs with identical SHA-256 hashes. These figures describe this desktop experiment only.

</details>

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="development-and-validation"></a>

## 🧪 Development and Validation

### Run tests

<details>
<summary>Run the test suite</summary>

```sh
conda run -n voxpicta python -m pytest -q
```

</details>

### Sonivestigia Mono 0.2.0

All four modes use the public EventStream callbacks. Cool and pure include
articulated unpitched events. Pitch keeps formants and breathy pitch detection
with `include_unpitched=False`. Off disables whisper analysis entirely.
Feature batches and contour parts are joined on the absolute frame clock.
A stroke waits for its successor to determine spacing and legato. The app
retains the current and preceding event data plus the painting commands.
A long sustained stroke therefore requires memory proportional to its length.
The stream exposes duration_s and silent. Debug runs request per-frame
extrema with debug=True. Brush smoothing belongs to Vox Picta.
Mono carries an already detected whisper across analysis windows so its
tail can continue without qualifying as a new onset. The synthetic
vowel-to-whisper regression requires identical event boundaries, drawing
commands and PNG bytes for offline, single-push and split-push analysis.

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="browser-edition"></a>

## 🌐 Browser Edition

### Build and preview the browser edition

<details>
<summary>Build the app and open the developer inspector</summary>

Use the CLI environment above or a separate Python 3.13 virtual environment with `python -m pip install --only-binary=:all: --no-deps sonivestigia==0.2.0` for a browser-only build. In a virtual environment omit the `conda run` prefix and its options.

The Pages workflow installs the same PyPI wheel at build time. The builder copies its Python modules and MIT license into `runtime/vox-picta.zip`. Pyodide loads the ZIP and its own bundled NumPy from the site. No runtime PyPI access or sibling checkout is needed.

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

### Browser regression testing

<details>
<summary>Set up the browser testing environment and run regression tests</summary>

The browser regression tests use a dedicated Conda environment to keep Node.js and Playwright separate from the Python development environment.

#### Set up the testing environment

From the repository root, create the environment and install Playwright.

```sh
conda env create -f environment-browser.yml
conda activate voxpicta-browser

npm install -g --prefix "$CONDA_PREFIX" playwright@1.66.1
```

Google Chrome must be installed separately.

Set `NODE_PATH` in each new shell before running the tests.

```sh
export NODE_PATH="$(npm root -g)"
```

Verify the installed tools.

```sh
node --version
npm --version
playwright --version
```

#### Build and run the tests

Build both the release and developer preview editions.

```sh
conda run -n voxpicta python scripts/build_pages.py
conda run -n voxpicta python scripts/build_pages.py --preview
```

With `voxpicta-browser` activated, run the browser regression tests from the repository root.

```sh
node tests/browser.cjs
```

The test script serves local files through Playwright request interception and blocks external requests. No separate HTTP server is required.

The tests cover artwork generation, deterministic rendering, simulated microphone input, silence and noise handling, painting settings, gallery presentation, and public and developer preview behavior.

#### Test artifacts

The generated test artifacts are saved in `studio/browser/pages/`.

| File type | Contents |
| --- | --- |
| WAV | Synthetic audio fixtures |
| PNG | Generated artworks and UI screenshots |
| JSON | Acoustic analysis results and painting commands from the developer inspector |

Existing files with the same names are overwritten on subsequent test runs.

#### Clean environment verification

The development and browser testing environments were successfully reconstructed and verified on December 25, 2026.

| Component | Version / Result |
| --- | --- |
| Python | 3.13 |
| Sonivestigia | 0.2.0 |
| Python regression tests | 157/157 passed |
| Node.js | 24.24.0 |
| npm | 11.21.3 |
| Playwright | 1.66.1 |
| Browser regression tests | Passed |

</details>

### Deploy to GitHub Pages

<details>
<summary>View deployment instructions</summary>

Select **GitHub Actions** as the publishing source under **Settings → Pages**.

Changes to the web app, Python package, build script, or workflow on `main` trigger **Deploy Vox Picta to GitHub Pages**. You can also run the workflow manually.

The workflow publishes the generated `dist/` directory.

</details>

<p align="right"><a href="#top">↑ Back to Top</a></p>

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

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

