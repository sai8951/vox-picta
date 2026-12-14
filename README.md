# Vox Picta

**Voice → AI → Painting**

**Concept initiated: 2026-08-12**

Vox Picta is a personal art and research project exploring how the physical and acoustic properties of a human singing voice can be transformed into visual form and, ultimately, into a physical Nihonga painting.

The core idea is not to generate images from lyrics or semantic descriptions of a song.

Instead, **the singing performance itself is the input**.

Different performances of the same song should therefore be capable of producing different works.

---

## Concept

A human voice exists in time and disappears as soon as it is produced.

Vox Picta explores whether the characteristics of a single, transient vocal performance can be translated into a persistent physical object.

The long-term system is envisioned as:

**Human singing voice**
→ **acoustic analysis**
→ **AI / computational interpretation**
→ **visual representation**
→ **robotic brush control**
→ **physical Nihonga**

The final work may therefore contain several very different temporal scales:

* the transient duration of a vocal performance,
* the rapid computation of an AI system,
* the physical movement of a robotic painter,
* and the slow processes of pigment deposition, drying, layering, and material change in Nihonga.

---

## Acoustic Input

Potential features extracted directly from recorded singing include:

* fundamental frequency (F0) and pitch contour
* amplitude and RMS envelope
* spectral features such as spectral centroid
* harmonic structure
* vibrato characteristics
* onset and rhythmic structure
* phrase boundaries and silence
* timbral representations such as MFCCs

The intention is to preserve information about **how something was sung**, rather than merely what was sung.

---

## Visual / Material Mapping

Acoustic and learned representations may eventually control parameters such as:

* composition
* brush trajectory
* stroke direction
* stroke density
* brush speed
* brush pressure
* pigment and color selection
* mineral pigment particle size
* layering
* negative space

The mapping does not necessarily need to be fully learned by a generative model.

Early versions may deliberately use deterministic mappings between measurable vocal features and visual parameters in order to make the transformation interpretable.

---

## Development Roadmap

### Phase 1 — Voice → PNG

Create a minimal system that takes a recorded vocal performance as input, extracts acoustic features, and produces a digital image.

The first implementation may use deterministic mappings from acoustic features to visual parameters rather than a large generative model.

The visual goal is a painting inspired by the experience of hearing music with synesthesia. A singer should be able to recognize something of their own performance in the painting and feel delighted by it. A spirited performance might suggest primary colors and paint splatter. A quiet take might suggest softer edges, gentler colors, and a calmer surface.

### Phase 2 — AI → Human Nihonga

Translate digitally generated images into physical Nihonga paintings by hand.

Rather than simply reproducing the generated image, document how the digital representation must be interpreted and transformed according to the physical behavior of Nihonga materials.

This phase can begin to expose the gap between a computational image and a physical painting.

### Phase 3 — Painting Behavior Acquisition

Record painting behavior during human Nihonga production.

Possible measurements include:

* brush-tip trajectory
* brush angle
* brush pressure
* movement speed
* stroke duration
* pigment loading and related material operations

These observations may later provide training or control data for robotic painting.

### Phase 4 — Robotic Painting

Develop robotic brush control capable of physically producing paintings.

Potential technical components include:

* robotic arm control
* kinematics
* trajectory planning
* force / pressure sensing
* ROS 2 or equivalent robotic control infrastructure

### Phase 5 — Voice → Physical Nihonga

Integrate the entire system:

**Voice → AI → Robot → Nihonga**

A future closed-loop system may use camera feedback to observe the developing painting and adapt subsequent strokes according to physical properties such as pigment deposition, color, bleeding, surface state, and drying.

---

## Artistic Principle

Vox Picta treats a vocal performance not merely as sound to be illustrated, but as a source of measurable structure that can be translated across media.

The goal is not:

**song → picture**

but rather:

**a particular physical act of singing → a particular physical act of painting**

A performance that exists only once in time can thereby leave a material trace.

---

## Current Status

**2026-08-12**

Concept documentation only.

No implementation has been started in this repository.

The immediate purpose of this repository is to document the concept and its proposed technical and artistic development path as of the date above.

Implementation, public release, publication, exhibition, and intellectual-property strategy will be considered separately.

---

## Phase 1 MVP — Run Voice → PNG

Use an audio or video recording of a single singing voice. SoundFile reads WAV, FLAC, and Ogg Vorbis. FFmpeg handles MP4, MOV, M4A, M4V, MKV, WebM, 3GP, AVI, and OGV. [SoundFile](https://python-soundfile.readthedocs.io/en/latest/) · [FFmpeg](https://ffmpeg.org/ffmpeg.html#Stream-selection)

Run these commands from the repository root with Miniconda installed.

```sh
conda env create --file environment.yml
conda run -n voxpicta python -m pip install --no-index --no-deps --no-build-isolation -e .
conda run -n voxpicta vox-picta recordings/take.wav outputs/take.png
conda run -n voxpicta vox-picta recordings/take.mov outputs/take-from-video.png
conda run -n voxpicta python -m pytest -q
```

The CLI creates the output directory as needed. Use a fresh PNG path for each run. A silent recording or a recording with no detected voiced frames produces a blank canvas and a message. A missing, unreadable, or empty input returns a nonzero exit status. Recordings and generated PNGs are ignored by Git.

The file-to-PNG check used two unaccompanied performances from Wikimedia Commons. [Breves dies hominis](https://commons.wikimedia.org/wiki/File:Breves_dies_hominis.ogg) was performed by Makemi, and [Twinkle Twinkle Little Star](https://commons.wikimedia.org/wiki/File:Twinkle_Twinkle_Little_Star_-_sung_with_full_lyrics.ogg) by Dcoetzee.

### Video input

Vox Picta decodes the first audio track locally and sends those samples through the audio pipeline. Video frames play no role in the artwork. A video without an audio track returns an error. If the chosen track contains voice and accompaniment, the analysis receives their mix. A separately isolated vocal stem can be passed in as an audio file. [Spleeter](https://github.com/deezer/spleeter)

The Conda environment includes FFmpeg. If `ffmpeg` is missing from an existing `voxpicta` environment, install it with `conda install -n voxpicta conda-forge::ffmpeg`.

The GitHub Pages edition also accepts local video files. See [Browser edition](#browser-edition--github-pages) for the local preview and publishing steps.

### Optional microphone recording

Install [python-sounddevice](https://anaconda.org/conda-forge/python-sounddevice) into the same Conda environment, then begin singing when the terminal opens the default microphone.

```sh
conda install -n voxpicta --override-channels -c conda-forge 'python-sounddevice>=0.5,<0.6'
conda run --no-capture-output -n voxpicta vox-picta --record 10 outputs/live.png
```

On macOS, grant microphone access to the terminal if prompted. Recording runs for the requested number of whole seconds. The captured samples are processed in memory through the same analysis and rendering pipeline as file input. To keep a reusable take, use an audio recorder and pass the saved file to the CLI.

### How the image is made

`audio.py` reads samples. `features.py` analyzes them after channel averaging and resampling to 22.05 kHz. [librosa](https://librosa.org/doc/0.11.0/generated/librosa.pyin.html) measures pYIN F0, RMS, and spectral centroid on centered 2,048-sample windows, with a 256-sample hop (about 11.6 ms). The feature record keeps time in seconds, frequencies in Hz, and RMS in the audio signal's units. F0 is `NaN` below the −60 dBFS RMS threshold or when pYIN marks a frame unvoiced. The first pitched analysis may take longer while Numba compiles its kernels.

`mapping.py` groups voiced frames into curved brush gestures. `render.py` layers translucent washes, pigment grain, and bristle lines on textured paper. `output.py` saves the 1600 × 900 PNG. [Pillow ImageDraw](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html)

| Measurement | Visual effect |
| --- | --- |
| Time | Placement and layering along an off-center spiral |
| F0 | Register sets the base pigment family and brush direction. Pitch movement changes the curvature of each gesture. |
| RMS | Width, length, and opacity over a 36 dB range ending at the recording's 95th-percentile voiced RMS in dB |
| Spectral centroid | Local pigment shade and contrasting accents, scaled to the recording's voiced centroid range |
| Missing F0 | A break between gestures |

Time, brush strength, and spectral shading are relative to each take. The original measurements remain available in `AcousticFeatures` for comparisons. Microphone gain, distance, and room acoustics can affect the measurements. pYIN can make octave or voicing errors, especially in noisy or accompanied recordings. The mapping and PNG rendering are deterministic within the same software environment. For an experiment that needs an exact package snapshot on the same platform, save `conda list -n voxpicta --explicit` alongside its outputs.

---

## Browser edition — GitHub Pages

Open the site on a phone or computer, select a recording, and save the resulting 1600 × 900 PNG. On a computer, you can also drag a file onto the picker. The site supports MP4, MOV, M4V, WebM, MKV, 3GP, WAV, MP3, M4A, FLAC, and OGG, depending on the codec. Choose a recording with a single voice for the most interpretable result.

To record directly, select **Sing into your mic**, allow microphone access in your browser, sing, then select **Stop and make art**. The browser processes the audio in memory on your device and discards it after making the picture. The save button downloads the PNG. Microphone access is available on the HTTPS site and the localhost preview. [Browser microphone access](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)

On iPhone, use **Share → Save to Files** in Voice Memos and choose the exported M4A in Vox Picta. On a Pixel, use **Share → File → Audio** in Recorder and save the audio file to your device. The export options vary across Android recording apps. [Apple Voice Memos](https://support.apple.com/en-ca/guide/iphone/iph831c37815/27/ios/27) · [Pixel Recorder](https://support.google.com/pixelphone/answer/16267696?hl=en)

There is no fixed minimum duration. A held note of about one second is a good first input. The browser edition outputs a single PNG labeled **無音** or **No sound detected** for recordings below the silence threshold and videos with no audio track.

Use **日 / En** in the top-right corner to switch the interface between Japanese and English. The browser's language sets the initial choice, and your selection is remembered on that browser.

The app reads the selected file with the browser's File API. Web Audio handles decoding when available. Otherwise the browser downloads the pinned single-threaded FFmpeg WebAssembly decoder and extracts the first audio track locally. The audio samples stay in memory on the device. The background worker loads a compressed Pyodide WebAssembly payload in browsers with gzip stream support and reuses the loaded engine for successive recordings within 45 seconds. It runs the existing brush mapping and renderer with a NumPy implementation of YIN. The CLI uses pYIN, which can give a different pitch contour and fine details in the resulting image. [Web Audio](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData) · [ffmpeg.wasm](https://ffmpegwasm.netlify.app/docs/overview/) · [Pyodide](https://pyodide.org/en/0.28.3/usage/downloading-and-deploying.html)

### Preview locally

Build the static site with Python 3.13 and serve the generated directory over HTTP. The build downloads pinned browser libraries and packages the shared Python source in `dist/`. The first use of the fallback decoder also needs an internet connection for its WebAssembly download.

```sh
conda run -n voxpicta python scripts/build_pages.py
conda run --no-capture-output -n voxpicta python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [the local preview](http://127.0.0.1:8000/). Select a recording, wait for the preview, then choose **PNGを保存**.

### Publish to GitHub Pages

Select **GitHub Actions** as the publishing source in the repository's **Settings → Pages**. Push the source files to `main` or run **Deploy Vox Picta to GitHub Pages** manually from the Actions tab. The workflow publishes `dist/`. The project site can run under the repository's URL path. Pages availability for private repositories depends on the GitHub plan. [Publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [GitHub Pages availability](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)

---

## Author

An independent project combining AI engineering, acoustic analysis, robotics, and Nihonga practice.
