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

## 🎤 Try Vox Picta

**[Launch Vox Picta](https://sai8951.github.io/vox-picta/)**

No installation required. Open the browser app on your computer or smartphone.

- 🎙️ Sing directly into your microphone.
- 🎵 Choose an existing audio recording.
- 🎬 Import a singing video.
- 🎨 Watch your voice become a painting.
- 🖼️ Save your artwork as a 1600 × 900 PNG.

The interface is available in English and Japanese.

For the best experience, start with an unaccompanied vocal performance. You do not need to sing an entire song. Even a single sustained note can become a painting.

You do not have to be a professional singer. Your voice is the material.

### 🔒 Your voice stays yours

Audio processing and image generation take place locally on your device.

- No audio or video uploads.
- No server-side storage of your recordings.
- No account required.
- Microphone recordings are processed temporarily in memory.
- Only the generated artwork is downloaded.

---

## 🎂 Happy Birthday, Vox Picta!

The project's demonstration recording is a performance of *Happy Birthday to You*, sung by the creator of Vox Picta herself.

A birthday song for a project that turns singing into art.

Try singing the same song in your own voice, or sing it twice with different dynamics, phrasing, and expression.

What will your voice look like?

---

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

## 🔬 From Sound to Brushstrokes

Vox Picta analyzes the physical characteristics of a vocal performance and translates them into visual gestures.

### Acoustic features

The current implementation primarily uses:

- Fundamental frequency (F0)
- RMS amplitude
- Spectral centroid
- Temporal structure
- Voiced and unvoiced regions

Future experiments may incorporate:

- Vibrato characteristics
- Harmonic structure
- Onset and rhythmic structure
- Phrase boundaries
- MFCCs and other timbral representations

### Visual mapping

| Acoustic property | Visual expression |
| --- | --- |
| Time | Spatial arrangement and layering |
| Pitch | Pigment family and brush direction |
| Pitch movement | Brushstroke curvature |
| Dynamics | Stroke width, length, and opacity |
| Spectral centroid | Pigment shades and contrasting accents |
| Unvoiced regions | Breaks between brush gestures |

The renderer combines curved brush gestures, translucent washes, pigment grain, bristle textures, and a paper-like surface.

The mapping is an artistic interpretation rather than a claim that sound has an objectively correct visual representation.

The current system uses deterministic computational mappings. A large generative AI model is not required to create the artwork.

---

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
- [ ] Further exploration of vocal source separation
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

## 🧠 Research Directions

Vox Picta also serves as an experimental platform for exploring questions at the intersection of acoustic analysis, computational art, human creativity, and robotics.

- How can differences between vocal performances be preserved in visual representations?
- Which acoustic features contribute most strongly to perceived visual expression?
- How can computational painting instructions be translated into physical brush movements?
- Can human painting behavior inform robotic painting?
- How can a robotic painter adapt to the changing physical properties of traditional painting materials?

These are open questions rather than claims about the capabilities of the current prototype.

---

## 🛠️ Technical Overview

Vox Picta separates audio acquisition, acoustic analysis, visual mapping, rendering, and output management.

This separation allows different audio sources to share the same processing pipeline and makes it possible to explore alternative rendering systems in the future.

### Python edition

- Python
- NumPy
- librosa / pYIN
- SoundFile
- FFmpeg
- Pillow
- python-sounddevice (optional microphone recording)
- pytest

### Browser edition

- Web Audio API
- Web Workers
- Pyodide / WebAssembly
- NumPy-based YIN pitch estimation
- FFmpeg WebAssembly
- GitHub Pages

The browser edition reuses the Python brush mapping and rendering implementation.

The Python CLI uses pYIN, while the browser edition uses YIN. Consequently, their pitch estimates and generated artworks may differ.

---

## 💻 Run Locally

### Set up the Python environment

```sh
conda env create --file environment.yml
conda run -n voxpicta python -m pip install --no-index --no-deps --no-build-isolation -e .
```

### Generate a painting from an audio file

```sh
conda run -n voxpicta vox-picta recordings/take.wav outputs/take.png
```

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

Grant microphone access if prompted.

### Run tests

```sh
conda run -n voxpicta python -m pytest -q
```

### Build and preview the browser edition

Do not serve `web/` directly. The browser runtime dependencies are generated in `dist/` during the build.

```sh
conda run -n voxpicta python scripts/build_pages.py

conda run --no-capture-output -n voxpicta python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open http://127.0.0.1:8000/ in your browser.

### Deploy to GitHub Pages

Select **GitHub Actions** as the publishing source under **Settings → Pages**.

Push the source files to `main` or manually run the **Deploy Vox Picta to GitHub Pages** workflow.

The workflow publishes the generated `dist/` directory.

---

## ⚙️ Implementation Notes

The Python acoustic analysis pipeline resamples audio to 22.05 kHz and uses centered 2,048-sample windows with a 256-sample hop.

Original acoustic measurements are retained separately from their normalized visual representations.

The current implementation uses relative scaling for several visual parameters. Recording conditions, microphone gain, room acoustics, and pitch estimation errors can therefore influence the resulting artwork.

Accompaniment may also affect the analysis. Vocal source separation is an area of ongoing exploration.

The current mapping and rendering are deterministic within the same software environment.

For exact experimental reproducibility, retain the input recording, software configuration, and dependency versions.

---

## 📚 Project History

| Date | Milestone |
| --- | --- |
| 2026-08-12 | Initial concept documented in a private GitHub repository |
| 2026-12-12 | Development resumed |
| 2026-12-14 | Working browser prototype with microphone recording and PNG generation |

The original concept was documented before implementation began. Its development history is preserved in the repository's Git history.

---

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

## 📖 Technical References

- [librosa](https://librosa.org/)
- [SoundFile](https://python-soundfile.readthedocs.io/en/latest/)
- [FFmpeg](https://ffmpeg.org/)
- [Pillow](https://pillow.readthedocs.io/)
- [Pyodide](https://pyodide.org/)
- [ffmpeg.wasm](https://ffmpegwasm.netlify.app/)
- [Spleeter](https://github.com/deezer/spleeter)
- [Web Audio API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API)

---

## 📜 Copyright

The demonstration vocal recording is performed by the creator of Vox Picta.

The rights to the creator's vocal recordings and original artworks are separate from any software license applied to the source code.

---

*Vox Picta — a voice made visible.*