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

## Author

An independent project combining AI engineering, acoustic analysis, robotics, and Nihonga practice.
