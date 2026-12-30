<a name="top"></a>

# 🎨 Vox Picta

Part of the [Sonivestigia Project](https://sai8951.github.io/sonivestigia-project/).

**Turn your voice into art.**

🎤 Voice → 🧠 Acoustic Intelligence → 🎨 Painting → 🤖 Robotics → 🖌️ Nihonga

![Happy Birthday, Vox Picta](web/assets/Happy_Birthday_Vox-Picta.webp)

*Happy Birthday, Vox Picta! — Generated from the creator's own singing voice.*

**[🎤 Try Vox Picta 🎨](https://sai8951.github.io/vox-picta/)**

*Powered by [Sonivestigia](https://github.com/sai8951/sonivestigia) — an open-source acoustic analysis engine born from Vox Picta.*

*Concept initiated: August 12, 2026*  
*Development resumed: December 12, 2026*

Vox Picta is an experimental art and research project that transforms the acoustic characteristics of a human singing voice into a painting.

Not the lyrics. Not the meaning of the song.

**Your voice. Your performance. Your painting.**

Even when two people sing the same song, their paintings can be entirely different. Even two performances by the same person can leave different visual traces.

The ultimate goal is to transform a fleeting human voice into a physical Japanese painting (*Nihonga*, 日本画), created by a robotic painter using traditional materials.


## 🎁 Turn a moment into a keepsake

**A voice may fade, but a painting can remain.**

- Sing a birthday song for someone you love.
- Say a few words of congratulations for a wedding or an anniversary.
- Turn a personal song or a heartfelt message into a painting.

Why not print and frame the artwork as a one-of-a-kind gift?

All audio processing and image generation take place on your device.  
Vox Picta **never uploads** your audio, video, or artwork, so even your most personal songs and messages can become paintings in privacy.

---

## 🧭 Explore Vox Picta

| 🎨 Discover & play | 🚀 Imagine the future | 💻 Behind the canvas ↗ | 👩‍🎨 Meet the creator |
| --- | --- | --- | --- |
| [Try Vox Picta](#try-vox-picta) | [Development Roadmap](#development-roadmap) | [Technical Overview](TECHNICAL.md#technical-overview) | [About the Creator](#about-the-creator) |
| [Play with Your Voice](#play-with-your-voice) | [Research Directions](#research-directions) | [Run Locally](TECHNICAL.md#run-locally) | [Project History](#project-history) |
| [Happy Birthday!](#happy-birthday-vox-picta) | | [Painting Style Settings](TECHNICAL.md#painting-style-settings) | [Copyright](#copyright) |
| [Artistic Concept](#artistic-concept) | | [Vocal Source Separation](TECHNICAL.md#optional-vocal-source-separation) | |
| [From Sound to Brushstrokes](#from-sound-to-brushstrokes) | | [Technical References](TECHNICAL.md#technical-references) | |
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
- 🖼️ Edit the title below your painting.

### Save or share your artwork

**Original artwork.** Long-press the main preview on a phone or click it on a computer. This keeps the original 1600 × 900 PNG.

**Artwork with a caption.** Choose **Save / Share**. The image in the dialog includes your current title and the Vox Picta URL on a white strip below the original artwork. Long-press or click this image to save it at full resolution. You can close the dialog without posting anything. To change the caption, close the dialog, edit the title, and reopen it.

**Save with the edited title.** Click or tap the original for `Your title.png` or the captioned image for `Your title_with-caption.png`. The share sheet receives the captioned filename too. The browser’s own right-click or long-press menu may assign a random filename instead.

**Copy post text** copies the current title, site URL, and hashtag on three lines for use in Instagram, Facebook, mixi2, Threads, Bluesky, or another app. **Share on X** opens an editable draft in a new tab with the same text. Attach your saved image yourself. The link opens Vox Picta and does not publish your painting.

```text
“Happy Birthday to You”
https://sai8951.github.io/vox-picta/
#VoxPicta
```

The **Share image** icon (a box with an upward arrow) sends only the full-resolution captioned PNG to the device share sheet. If the button is disabled, save the image and attach it manually.

**Share Vox Picta** below the preview lets you introduce the site on X, Facebook, or LINE, or copy its URL. These links never include your artwork or its title.

The interface is available in English and Japanese.

Pick a song you love, or just make a sound and see what happens. You might surprise yourself.

An unaccompanied voice makes it easier to see the gestures of the singer. With a band or a backing track, the instruments can leave their own traces in the painting. The browser paints from the full mix. The [local CLI](TECHNICAL.md#optional-vocal-source-separation) can also paint from the extracted voice.

You don't have to sing well. Your voice is the material.

### 🔒 Your voice stays yours

Audio processing and image generation take place locally on your device.

- No audio or video uploads.
- No server-side storage of your recordings.
- No account required.
- No usage tracking or analytics.
- Microphone recordings are processed temporarily in memory.
- Both PNGs are created on your device. Vox Picta does not upload the artwork or audio. Check the title before sharing a captioned image, especially if it came from a filename.

The painting is not an audio encoding and does not retain the information needed to reconstruct the original recording.

To be honest, I don't want to manage servers, and I don't want the responsibility of holding other people's personal data or the risk of a data breach.  
That's why I designed Vox Picta to keep your audio, video, and artwork on your own device.  
The downside? I have no idea who's using it, how often, or what they're creating!  
I'd love to see your paintings on X (Twitter) with the hashtag #VoxPicta — but only if you feel like sharing them. 🎨

<p align="right"><a href="#top">↑ Back to Top</a></p>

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

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="happy-birthday-vox-picta"></a>

## 🎂 Happy Birthday, Vox Picta!

The project's demonstration recording is a performance of *Happy Birthday to You*, sung by the creator of Vox Picta herself.

A birthday song for a project that turns singing into art.

Try singing the same song in your own voice, or sing it twice with different dynamics, phrasing, and expression.

What will your voice look like?

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="artistic-concept"></a>

## 🌈 Artistic Concept

What would your singing voice look like if you could see it?

Vox Picta is inspired by the idea of experiencing music through visual sensations, as in synesthesia.

A spirited performance might evoke vivid colors and energetic brushstrokes. A quiet performance might suggest softer edges, delicate colors, and generous negative space.

The aim is not to produce a scientific plot disguised as a painting, nor to ask a generative AI model to illustrate a song.

Instead, Vox Picta explores how measurable properties of sound can become the building blocks of artistic expression.

**Deterministic mapping of vocal performance techniques to painterly techniques.**

Rather than simply visualizing sound, Vox Picta translates the expressive techniques of singing into the expressive techniques of painting.

The singer should be able to discover something of their own performance in the resulting artwork — and, above all, enjoy that discovery.

A voice exists only for a moment.

A painting can remain long after the voice has disappeared.

<p align="right"><a href="#top">↑ Back to Top</a></p>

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
| A clear tone turning breathy | Dense, opaque pigment thins into a wash that reveals the layers beneath |
| A whisper without pitch | White pigment edged with a pale blue-gray bleed on warm paper |

A dot, a sweep, and a splash are all ways of making **one mark for one vocal event**. The droplets belong to the gesture that threw them. A pause can leave room for the paper to show through.

Across a whole song, the rhythm of phrases and rests shapes where colors gather and where the eye can rest. Grain, bristle marks, and occasional flashes of contrasting pigment give the surface its texture.

The `iwa` palette gives each pitch a fixed pair of pigments across songs. Between C3 and F5, a new pair appears every two or three semitones. The colors blend continuously as the voice slides. A3 is ultramarine (群青), C♯4 is turquoise blue (浅葱), and G4 is malachite green (緑青). Higher notes pass through pine green (松葉) and fresh leaf green (若葉) to ochre (黄土). Notes that sound especially bright within a performance bring out more of the second pigment.

These relationships are artistic choices. There is no single correct color for a note.

<p align="right"><a href="#top">↑ Back to Top</a></p>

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

<p align="right"><a href="#top">↑ Back to Top</a></p>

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
- [x] Extraction of the acoustic analysis engine into an independent open-source Python library, [Sonivestigia](https://github.com/sai8951/sonivestigia)
- [x] Integration of Sonivestigia Mono as the shared production engine for the browser and CLI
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

<p align="right"><a href="#top">↑ Back to Top</a></p>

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

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="technical-overview"></a>

## 🛠️ Technical Documentation

Wanna go beyond the browser? Explore the engine, run Vox Picta locally, and unlock optional vocal separation.

**[Explore the technical documentation →](TECHNICAL.md)**

Vox Picta's acoustic analysis engine has evolved into an independent open-source Python library: **[Sonivestigia](https://github.com/sai8951/sonivestigia)**.

Both the browser and CLI use [Sonivestigia Mono 0.2.0](https://pypi.org/project/sonivestigia/0.2.0/) for deterministic streaming vocal analysis. Sonivestigia is responsible for acoustic measurements, while Vox Picta translates those measurements into artistic gestures, composition, and painting.

The browser loads the bundled analysis code from the site and runs it locally through Pyodide, without contacting PyPI or uploading audio.

[Set up the CLI](TECHNICAL.md#set-up-the-python-environment) or [build the browser edition](TECHNICAL.md#build-and-preview-the-browser-edition).

The browser and the [example YAML](config/cli_config_example.yaml) both use `timbre` layering. As your voice changes, the brush moves between thick pigment and translucent washes.

- Run the CLI [from a YAML file](TECHNICAL.md#run-from-a-yaml-file) to reuse your settings or [with command-line arguments](TECHNICAL.md#run-with-command-line-arguments) for a single run.
- Both methods support the same [audio and video file formats](TECHNICAL.md#supported-input-file-extensions), live singing through your microphone, and [optional vocal separation](TECHNICAL.md#optional-vocal-source-separation).
- When recording in the terminal, start singing when you see **🔴 REC**. Press **Enter** to stop. After **⏹️ REC STOP**, the CLI renders your painting and prints the saved PNG path.
- Keep `voxpicta` active for every run. The CLI calls [`vox-spleeter`](TECHNICAL.md#set-up-the-separation-worker) automatically when needed so Spleeter’s older Python and NumPy dependencies stay isolated.

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="project-history"></a>

## 📚 Project History

| Date | Milestone |
| --- | --- |
| 2026.08.12 | Initial concept documented in a private GitHub repository |
| 2026.12.12 | Development resumed |
| 2026.12.14 | Working browser prototype with microphone recording and PNG generation |
| 2026.12.15 | Unified browser and CLI analysis, streamed audio in blocks, and reduced memory use for longer performances |
| 2026.12.15 | Introduced one gesture per vocal event, pitch-driven color and motion, staccato dots, shout splashes, and phrase-based composition |
| 2026.12.15 | Added timbre-sensitive layering, formant-assisted whisper detection, white pigment with a blue-gray bleed, and editable artwork titles in the browser |
| 2026.12.15 | Added optional Spleeter vocal separation to the local CLI |
| 2026.12.16 | Refined the *iwa-enogu* palette with finer color transitions from C3 to F5 while keeping pigments tied to absolute pitch |
| 2026.12.16 | Added reusable YAML settings, microphone recording until Enter is pressed, and automatic file numbering to the local CLI |
| 2026.12.16 | Introduced experimental underpainting in the local CLI, turning separated accompaniment into translucent washes beneath the singer’s brushstrokes |
| 2026.12.16 | Illustrated the three painting modes with [the same performance of *Happy Birthday*](TECHNICAL.md#happy-birthday-three-ways) in the new technical guide |
| 2026.12.16 | Added automatic detection of the local Spleeter environment and model, with setup guidance before recording if either is missing |
| 2026.12.16 | Added microphone start and stop messages to the CLI and separate error messages for rendering, PNG saving, and JSON trace saving |
| 2026.12.16 | Expanded `hue` and `mineral` from 7 to 17 reference colors each, concentrating color changes between C3 and F5 while preserving absolute pitch mapping |
| 2026.12.16 | Added a [guide to all 19 painting style options](TECHNICAL.md#painting-style-settings) and navigation links in both guides |
| 2026.12.16 | Added artwork sharing and links to the public site in the browser |
| 2026.12.17 | Added full-resolution saving for original and captioned PNGs, image sharing through the device share sheet, and editable X drafts with the artwork title |
| 2026.12.17 | Added permanent links below the preview to share Vox Picta on X, Facebook, or LINE and copy the site URL |
| 2026.12.21 | Released [Sonivestigia 0.1.0](https://pypi.org/project/sonivestigia/0.1.0/) on PyPI, extracting Vox Picta's acoustic analysis engine into an independent open-source Python library with Core and Mono |
| 2026.12.21 | Integrated Sonivestigia Mono 0.1.0 into the browser and CLI on a development branch |
| 2026.12.23 | Released [Sonivestigia 0.2.0](https://pypi.org/project/sonivestigia/0.2.0/) on PyPI, extending the acoustic analysis library beyond vocal analysis with the introduction of Omnia |
| 2026.12.24 | Released the first production version of Vox Picta powered by Sonivestigia Mono 0.2.0, replacing the internal acoustic analysis engine with the independent library and passing all 157 Python regression tests and the browser regression suite |
| 2026.12.25 | Established reproducible Conda development and browser-testing environments, rebuilt both environments from scratch, and successfully repeated all Python and browser regression tests |

The original concept was documented before implementation began. Its development history is preserved in the repository's Git history.

<p align="right"><a href="#top">↑ Back to Top</a></p>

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

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

<a name="copyright"></a>

## 📜 Copyright

The demonstration vocal recording is performed by the creator of Vox Picta.

The rights to the creator's vocal recordings and original artworks are separate from any software license applied to the source code.

<p align="right"><a href="#top">↑ Back to Top</a></p>

---

*Vox Picta — a voice made visible.*
