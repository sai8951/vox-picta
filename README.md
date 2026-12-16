# 🎨 Vox Picta

**Turn your voice into art.**

🎤 Voice → 🧠 Acoustic Intelligence → 🎨 Painting → 🤖 Robotics → 🖌️ Nihonga

![Happy Birthday, Vox Picta](web/assets/Happy_Birthday_Vox-Picta.png)

*Happy Birthday, Vox Picta! — Generated from the creator's own singing voice.*

**[🎤 Try Vox Picta](https://sai8951.github.io/vox-picta/)**

*Concept initiated: August 12, 2026*  
*Development resumed: December 12, 2026*

Vox Picta is an experimental art and research project that transforms the acoustic characteristics of a human singing voice into a painting.

Not the lyrics. Not the meaning of the song.

**Your voice. Your performance. Your painting.**

Even when two people sing the same song, their paintings can be entirely different. Even two performances by the same person can leave different visual traces.

The ultimate goal is to transform a fleeting human voice into a physical Japanese painting (*Nihonga*, 日本画), created by a robotic painter using traditional materials.

---

## 🧭 Explore Vox Picta

| 🎨 Discover & play | 🚀 Imagine the future | 💻 Behind the canvas | 👩‍🎨 Meet the creator |
| --- | --- | --- | --- |
| [Try Vox Picta](#try-vox-picta) | [Development Roadmap](#development-roadmap) | [Technical Overview](#technical-overview) | [About the Creator](#about-the-creator) |
| [Play with Your Voice](#play-with-your-voice) | [Research Directions](#research-directions) | [Run Locally](#run-locally) | [Project History](#project-history) |
| [Happy Birthday!](#happy-birthday-vox-picta) | | [Vocal Source Separation](#optional-vocal-source-separation) | [Technical References](#technical-references) |
| [Artistic Concept](#artistic-concept) | | | [Copyright](#copyright) |
| [From Sound to Brushstrokes](#from-sound-to-brushstrokes) | | | |
| [Why Nihonga?](#why-nihonga) | | | |

---

<a name="try-vox-picta"></a>

## 🎤 Try Vox Picta

**[Launch Vox Picta](https://sai8951.github.io/vox-picta/)**

No installation required. Open the browser app on your computer or smartphone.

- 🎙️ Sing directly into your microphone.
- 🎵 Choose an existing audio recording.
- 🎬 Import a singing video.
- 🎨 Watch your voice become a painting.
- 🖼️ Give your painting a title and save it as a 1600 × 900 PNG.

The interface is available in English and Japanese.

Pick a song you love, or just make a sound and see what happens. You might surprise yourself.

An unaccompanied voice makes it easier to see the gestures of the singer. With a band or a backing track, the instruments can leave their own traces in the painting. The browser paints from the full mix. The [local CLI](#optional-vocal-source-separation) can also paint from the extracted voice.

You do not have to be a professional singer. Your voice is the material.

### 🔒 Your voice stays yours

Audio processing and image generation take place locally on your device.

- No audio or video uploads.
- No server-side storage of your recordings.
- No account required.
- Microphone recordings are processed temporarily in memory.
- Only the generated artwork is downloaded.

---

<a name="play-with-your-voice"></a>

## 🪄 Play with Your Voice

No song in mind? No problem! Your voice is your brush.

- 🎵 **Hold a note.** How long can you make your brushstroke?
- 🌊 **Try a vibrato.** Make your brush dance.
- 🌈 **Slide from low to high.** Watch the pigment change color.
- ✨ **Sing staccato.** Try painting with little dots.
- 💥 **Give it a shout.** See what happens to the pigment.
- 🤫 **Whisper.** Discover the quietest colors.
- 🎭 **Sing the same song twice.** Change the dynamics, phrasing, or mood. How different are your paintings?
- 🎤 **Try something unexpected.** Hum, talk, or imitate a passing race car. What marks will the engine discover?

Give your favorite painting a title, save it, and share it if you like.

**Make a sound. Make a mark. Make it yours.**

---

<a name="happy-birthday-vox-picta"></a>

## 🎂 Happy Birthday, Vox Picta!

The project's demonstration recording is a performance of *Happy Birthday to You*, sung by the creator of Vox Picta herself.

A birthday song for a project that turns singing into art.

Try singing the same song in your own voice, or sing it twice with different dynamics, phrasing, and expression.

What will your voice look like?

---

<a name="artistic-concept"></a>

## 🌈 Artistic Concept

What would your singing voice look like if you could see it?

Vox Picta is inspired by the idea of experiencing music through visual sensations, as in synesthesia.

A spirited performance might evoke vivid colors and energetic brushstrokes. A quiet performance might suggest softer edges, delicate colors, and generous negative space.

The aim is not to produce a scientific plot disguised as a painting, nor to ask a generative AI model to illustrate a song.

Instead, Vox Picta explores how measurable properties of sound can become the building blocks of artistic expression.

The singer should be able to discover something of their own performance in the resulting artwork — and, above all, enjoy that discovery.

A voice exists only for a moment.

A painting can remain long after the voice has disappeared.

---

<a name="from-sound-to-brushstrokes"></a>

## 🔬 From Sound to Brushstrokes

**One note, one brushstroke.** As a singer changes the pitch, strength, and timbre of a single note, the brush changes its path, width, and pigment without leaving the paper.

Imagine a low note that rises quickly, holds steady, then trembles just before it ends. Most of the change in color comes early, where the voice slides upward. The last stretch of pigment carries the small waves of the singer’s vibrato.

| What you hear | What you might see |
| --- | --- |
| A held note or a legato phrase | A long, continuous stroke or several strokes meeting smoothly |
| A crescendo or diminuendo | The brush spreads or narrows as the voice changes in strength |
| A glissando, scoop, or fall | The stroke rises or falls, changing hue along the actual course of the pitch |
| Vibrato | A ripple across the path of the brush, following the depth and pace of the voice |
| Staccato | Short strokes that approach individual dots, spaced by the pauses between notes |
| A rough, explosive shout | A burst of pigment, or droplets along the part of a stroke where the voice turns rough |
| A clear tone turning breathy | Dense, opaque pigment (*impasto*) thinning into a wash that reveals the layers beneath |
| A whisper without pitch | White pigment edged with a pale blue-gray bleed on warm paper |

A dot, a sweep, and a splash are all ways of making **one mark for one vocal event**. The droplets belong to the gesture that threw them. A pause can leave room for the paper to show through.

Across a whole song, the rhythm of phrases and rests shapes where colors gather and where the eye can rest. Grain, bristle marks, and occasional flashes of contrasting pigment give the surface its texture.

The `iwa` palette gives each pitch a fixed pair of pigments across songs. Between C3 and F5, a new pair appears every two or three semitones. The colors blend continuously as the voice slides. A3 is ultramarine (群青), C♯4 is turquoise blue (浅葱), and G4 is malachite green (緑青). Higher notes pass through pine green (松葉) and fresh leaf green (若葉) to ochre (黄土). Notes that sound especially bright within a performance bring out more of the second pigment.

These relationships are artistic choices. There is no single correct color for a note.

---

<a name="why-nihonga"></a>

## 🖌️ Why Nihonga?

Nihonga is a Japanese painting practice that makes use of materials such as:

- **Iwa-enogu (岩絵具)** — mineral pigments
- **Nikawa (膠)** — animal glue
- **Washi (和紙)** — Japanese paper

Mineral pigment particle size, brush pressure, water content, layering, and drying all contribute to the appearance of a physical painting.

These properties offer possibilities that cannot be fully represented by digital pixels alone.

Vox Picta ultimately aims to connect the acoustic properties of a human voice with these physical properties of painting.

The final artwork may bring together several very different timescales:

- The fleeting duration of a human vocal performance.
- The rapid computation of a machine.
- The physical movement of a robotic brush.
- The gradual deposition and drying of mineral pigments.

A single performance, translated across sound, computation, motion, and matter.

---

<a name="development-roadmap"></a>

## 🚀 Development Roadmap

### 🎨 Phase 1 — Voice → Digital Painting

**Working prototype — December 2026**

- [x] Audio file input
- [x] Video audio extraction
- [x] Acoustic feature extraction
- [x] Feature-to-visual mapping
- [x] PNG rendering
- [x] Command-line interface
- [x] Browser application
- [x] Microphone recording
- [x] English and Japanese interfaces
- [x] Shared streaming analysis for the browser and CLI, with lower memory use for long performances
- [x] One gesture per detected vocal event, including dots and splashes
- [x] Pitch contours, vibrato, timbre-sensitive layering, and unpitched whispers
- [x] Deterministic composition guided by phrasing and dynamics
- [x] Experimental vocal separation with Spleeter (local CLI only)
- [ ] Further exploration of vocal source separation, especially for delicate voices and dense accompaniment
- [ ] Refinement of artistic mappings
- [ ] Continued exploration of different singing styles

### 🖌️ Phase 2 — Digital Painting → Human Nihonga

Translate digitally generated artworks into physical Nihonga paintings by hand.

Rather than simply copying the digital image, explore how its visual elements can be interpreted through traditional painting materials.

Document the artistic decisions and material transformations involved.

### 📐 Phase 3 — Painting Behavior Acquisition

Capture the creator's own painting movements and material operations.

Potential measurements include:

- Brush-tip trajectory
- Brush angle
- Brush pressure
- Movement speed
- Stroke duration
- Pigment loading

These observations may eventually provide training or control data for a robotic painter.

### 🤖 Phase 4 — Robotic Painting

Develop a robotic system capable of manipulating a brush and creating physical paintings.

Potential technologies include:

- ROS 2
- Robot kinematics
- Trajectory planning
- Force and pressure sensing
- Computer vision

### 🌏 Phase 5 — Voice → Physical Nihonga

Integrate the complete system.

**Human singing voice → Acoustic analysis → AI → Robotic brush control → Physical Nihonga**

A future closed-loop system may observe pigment deposition, color, bleeding, and drying through camera feedback and adapt subsequent brushstrokes accordingly.

---

<a name="research-directions"></a>

## 🧠 Research Directions

Vox Picta also serves as an experimental platform for exploring questions at the intersection of acoustic analysis, computational art, human creativity, and robotics.

- How can differences between vocal performances be preserved in visual representations?
- Which acoustic features contribute most strongly to perceived visual expression?
- How can computational painting instructions be translated into physical brush movements?
- Can human painting behavior inform robotic painting?
- How can a robotic painter adapt to the changing physical properties of traditional painting materials?

These are open questions rather than claims about the capabilities of the current prototype.

---

<a name="technical-overview"></a>

## 🛠️ Technical Overview

<details>
<summary>Explore the acoustic analysis, brush engine, memory use, and reproducibility</summary>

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

</details>

---

<a name="run-locally"></a>

## 💻 Run Locally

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

### Prepare your local settings once

From the repository root, make a copy of [cli_config_example.yaml](config/cli_config_example.yaml) and rename the copy to `cli_config.yaml`. Git tracks the example and ignores your local settings. This command preserves any existing local file.

```bash
cp -n config/cli_config_example.yaml config/cli_config.yaml
```

Edit `config/cli_config.yaml` to choose your input. Paths can be absolute or relative to the repository root when you run the commands below.

- **Microphone** (default) — Install the [microphone dependency](#record-directly-from-a-microphone) first. With `mode: mic` and `record: null`, there is no time limit. **Press Enter when you finish singing** to render and save. Set `record: 30` to stop after 30 seconds or when you press Enter, whichever comes first. Ctrl+C cancels the run.
- **Audio or video file** — Set `mode: file` to paint the included recording or change `input` to another file. You can leave both `input` and `record` in place when switching modes.

### Run from a YAML file

In a new terminal, run these commands. If you are already in the repository root with `voxpicta` active, just run the last line.

```bash
cd path/to/vox-picta
conda activate voxpicta
python src/vox_picta/cli.py --config config/cli_config.yaml
```

The installed command also accepts `vox-picta --config config/cli_config.yaml`. Use `--config` on its own.

Vox Picta creates missing output directories and prints the saved path. Repeated runs keep each painting as `birthday.png`, `birthday_001.png`, `birthday_002.png`, and so on. Replace the sample with your own audio or video path whenever you like.

Set `debug_json: true` to save a matching trace such as `birthday_001.json` beside the PNG. You can also specify a separate JSON path. If either name is taken, both files advance to the next available number.

### Paint the included recording with individual arguments

```sh
conda run -n voxpicta vox-picta --whisper web/assets/Happy_Birthday_Vox-Picta.m4a outputs/birthday.png
```

The public browser uses `field` composition, the `iwa` palette, timbre-sensitive layering, and cool-edged white whispers. **Run the CLI with `--whisper` to match those painting settings.** The plain CLI defaults to `glaze` layering with whisper detection off. Use `--layers timbre` on its own for voice-sensitive layering without unpitched whispers.

### Generate a painting from a video

```sh
conda run -n voxpicta vox-picta recordings/take.mov outputs/take-from-video.png
```

Only the audio track is used. Video frames do not contribute to the artwork.

### Record directly from a microphone

```sh
conda install -n voxpicta --override-channels -c conda-forge 'python-sounddevice>=0.5,<0.6'

conda run --no-capture-output -n voxpicta vox-picta --record 10 outputs/live.png
```

Grant microphone access if prompted. The CLI normally analyzes blocks as you record.

<a name="optional-vocal-source-separation"></a>

### Optional Vocal Source Separation

**Local CLI only · Experimental · Off by default.** The `--split` option uses [Deezer’s Spleeter](https://github.com/deezer/spleeter) to estimate a vocal track before painting. Separation is unavailable in both the hosted app and locally served browser builds.

A painting of the **full mix** can hold the sound of a room, a chord swelling under a vowel, or the pulse of the accompaniment. A painting of the **extracted voice** can bring the singer’s phrasing back into focus when instruments are loud. Separation can also take away breath, rasp, or the fragile end of a note. Both paintings are interpretations of the same performance.

In one experiment, adding synthetic chords and percussion about 6 dB louder than the *Happy Birthday* vocal changed the painting from 23 marks to 47. Separating the voice yielded 28. In a separate test, a soft, breathy synthetic voice left 11 marks before separation and none afterward. A detail the model filters out may be the very thing you want to paint.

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

#### Paint the same performance both ways

The included sample is unaccompanied. Try these pairs again with a backing track by changing `take` and choosing fresh output names.

```sh
take="web/assets/Happy_Birthday_Vox-Picta.m4a"

# Full mix, then extracted vocals
conda run -n voxpicta vox-picta "$take" outputs/mix.png
conda run -n voxpicta vox-picta --split "$take" outputs/vocals.png

# The same comparison with the browser's whisper and layering settings
conda run -n voxpicta vox-picta --whisper "$take" outputs/mix-whisper.png
conda run -n voxpicta vox-picta --whisper --split "$take" outputs/vocals-whisper.png
```

The switches are independent. `--split` changes the signal that enters analysis. `--whisper` changes how the engine listens and paints. It cannot restore breath that separation has already removed.

The worker processes overlapping 44.1 kHz stereo windows and crossfades their vocal estimates before feeding mono blocks to the shared analyzer. With `--record` and `--split` together, the CLI stores the recording in a temporary file and starts separation after capture ends. Allow disk space for the recording.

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

<a name="project-history"></a>

## 📚 Project History

| Date | Milestone |
| --- | --- |
| 2026-08-12 | Initial concept documented in a private GitHub repository |
| 2026-12-12 | Development resumed |
| 2026-12-14 | Working browser prototype with microphone recording and PNG generation |
| 2026-12-15 | Unified browser and CLI analysis, streamed audio in blocks, and reduced memory use for longer performances |
| 2026-12-15 | Introduced one gesture per vocal event, pitch-driven color and motion, staccato dots, shout splashes, and phrase-based composition |
| 2026-12-15 | Added timbre-sensitive layering, formant-assisted whisper detection, white pigment with a blue-gray bleed, and editable artwork titles in the browser |
| 2026-12-15 | Added optional Spleeter vocal separation to the local CLI |

The original concept was documented before implementation began. Its development history is preserved in the repository's Git history.

---

<a name="about-the-creator"></a>

## 👩‍🎨 About the Creator

Vox Picta is an independent project by **Sai**.

I am a former cell biologist, an AI engineer specializing in medical imaging, an illustrator, and a Nihonga painter.

- 🎓 PhD in Life Sciences — Kyoto University
- 🔬 Former researcher in life sciences
- 💻 AI engineer and medical imaging specialist
- 🎨 BA in Art, specializing in Nihonga — Kyoto University of the Arts
- 🎹 Classical piano from the age of 3 to 19
- 🎤 Currently studying vocal performance

Vox Picta brings together disciplines that have been part of my life for many years: science, computation, visual art, and music.

It is a personal exploration of what becomes possible when these disciplines are allowed to meet.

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

<a name="copyright"></a>

## 📜 Copyright

The demonstration vocal recording is performed by the creator of Vox Picta.

The rights to the creator's vocal recordings and original artworks are separate from any software license applied to the source code.

---

*Vox Picta — a voice made visible.*
