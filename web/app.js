import { begin } from "./engine.js";
import { afterRender } from "./edition.js";
import { LocalizedError, readRecording } from "./audio.js";
import { startMicrophone } from "./microphone.js";
import { silenceImageUrl } from "./silence.js";
import { setupSharing } from "./share.js";

const { LANGUAGE_CHANGE, text } = window.voxPictaLanguage;
const fileInput = document.querySelector("#recording");
const extensions = fileInput.accept.split(",").map(value => value.trim().toLowerCase());
const choose = document.querySelector("#choose");
const recordMic = document.querySelector("#record-mic");
const micLabel = document.querySelector("#mic-label");
const micTime = document.querySelector("#mic-time");
const dropZone = document.querySelector("#drop-zone");
const feedback = document.querySelector("#feedback");
const status = document.querySelector("#status");
const spinner = document.querySelector("#busy-indicator");
const art = document.querySelector("#art");
const galleryTitle = document.querySelector("#gallery-title");
const sampleTitle = document.querySelector("#sample-title");
const filename = document.querySelector("#filename");
const artTitle = document.querySelector("#art-title");
const details = document.querySelector("#art-details");
const sampleSource = document.querySelector("#sample-source");
const updateShare = setupSharing(art);

// Match the heading row when the introduction wraps on narrow desktops.
const heading = document.querySelector(".gallery-heading");
const alignHeadings = new ResizeObserver(([entry]) => {
  heading.style.setProperty("--lede-height", entry.contentRect.height + "px");
});
alignHeadings.observe(document.querySelector(".lede"));

// Only move the site links. The guide can shift as instructions or status text wrap.
const guide = document.querySelector(".recording-guide");
const hint = document.querySelector(".gallery .save-hint");
const caption = document.querySelector(".art-caption");
const siteShare = document.querySelector(".site-share");
const alignDividers = new ResizeObserver(() => {
  const gap = guide.getBoundingClientRect().top - caption.getBoundingClientRect().bottom;
  siteShare.style.setProperty("--guide-gap", gap + "px");
});
for (const block of document.querySelectorAll(".intro, .gallery-heading, .art-frame, .art-caption")) {
  alignDividers.observe(block);
}

let stoppedAt;
let imageUrl;
let statusKey;
let inputState = "idle";
let micRequest;
let micSession;
let micClock;
let micCancelTimer;
const sampleAudio = new Audio("./assets/Happy_Birthday_Vox-Picta.m4a");

document.querySelector(".wordmark").addEventListener("click", (event) => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  if (inputState === "idle" || inputState === "requesting") return;
  const key = inputState === "recording" ? "leaveMic" : "leaveProcessing";
  if (!window.confirm(text(key))) event.preventDefault();
});

sampleSource.addEventListener("click", (event) => {
  event.preventDefault();
  if (sampleAudio.paused) {
    void sampleAudio.play();
  } else {
    sampleAudio.pause();
  }
});

sampleAudio.addEventListener("play", () => sampleSource.setAttribute("aria-pressed", "true"));
sampleAudio.addEventListener("pause", () => sampleSource.setAttribute("aria-pressed", "false"));
sampleAudio.addEventListener("ended", () => sampleSource.setAttribute("aria-pressed", "false"));

function report(key, error = false) {
  statusKey = key;
  feedback.hidden = false;
  feedback.classList.toggle("is-error", error);
  status.textContent = text(key);
}

function setMicLabel(key) {
  micLabel.dataset.i18n = key;
  micLabel.textContent = text(key);
}

function setInputState(state) {
  clearTimeout(micCancelTimer);
  inputState = state;
  fileInput.disabled = state !== "idle";
  choose.setAttribute("aria-disabled", String(fileInput.disabled));
  recordMic.disabled = state === "processing" || state === "stopping";
  recordMic.dataset.active = String(state === "recording");
  micTime.hidden = state !== "recording";

  if (state === "requesting") {
    // Keep the start label through a quick permission check and mic setup.
    micCancelTimer = setTimeout(() => setMicLabel("cancelMic"), 500);
  } else {
    setMicLabel(state === "recording" || state === "stopping" ? "stopMic" : "startMic");
  }
}

function updateMicTime(started) {
  const seconds = Math.floor((performance.now() - started) / 1000);
  micTime.dateTime = `PT${seconds}S`;
  micTime.textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function resetMicrophone() {
  clearInterval(micClock);
  micRequest = undefined;
  micSession = undefined;
  setInputState("idle");
}

// Filename sanitization only. Encode separately when building the X draft URL.
function safeTitle(value) {
  let stem = value.normalize("NFC")
    .replace(/[\p{Bidi_Control}\u200b\u2060\ufeff]/gu, "")
    .replace(/[<>:"/\\|?*\p{Cc}\u2028\u2029]/gu, "_")
    .trim()
    .replace(/(?:\.png\s*)+$/iu, "")
    .replace(/^[. ]+/u, "");
  if (/^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]) *(?:\.|$)/iu.test(stem)) stem = "_" + stem;

  // Reserve four bytes for the fixed extension without splitting UTF-8 characters.
  const bytes = new TextEncoder().encode(stem);
  if (bytes.length > 251) stem = new TextDecoder().decode(bytes.subarray(0, 251), { stream: true });
  return stem.replace(/[. ]+$/u, "").replace(/(?:\.png\s*)+$/iu, "").trim();
}

function syncName(commit = false) {
  const title = safeTitle(artTitle.value) || artTitle.defaultValue;
  if (commit) artTitle.value = title;
  artTitle.parentElement.dataset.title = artTitle.value;
  updateShare(title);
}

let beforeEdit;
artTitle.addEventListener("focus", () => { beforeEdit = artTitle.value; });
artTitle.addEventListener("input", () => syncName());
artTitle.addEventListener("blur", () => syncName(true));
artTitle.addEventListener("keydown", (event) => {
  if (event.isComposing || event.keyCode === 229) return;
  if (event.key === "Escape") artTitle.value = beforeEdit;
  if (event.key === "Enter" || event.key === "Escape") {
    event.preventDefault();
    artTitle.blur();
  }
});

function setDefaultTitle(title, preserveEdit = false) {
  const edited = preserveEdit && artTitle.value !== artTitle.defaultValue;
  artTitle.defaultValue = safeTitle(title) || "Vox Picta";
  if (!edited) artTitle.value = artTitle.defaultValue;
  syncName(true);
}

function showImage(url, title, altKey, preserveEdit = false) {
  const previousUrl = imageUrl;
  imageUrl = url;
  art.src = imageUrl;
  art.dataset.i18nAlt = altKey;
  art.alt = text(altKey);
  galleryTitle.dataset.i18n = "generated";
  galleryTitle.textContent = text("generated");
  if (previousUrl) URL.revokeObjectURL(previousUrl);
  sampleTitle.hidden = true;
  hint.hidden = false;
  sampleSource.hidden = true;
  filename.hidden = false;
  setDefaultTitle(title, preserveEdit);
  details.hidden = false;
  document.querySelector("#share").hidden = false;
}

function showSilence(preserveEdit = false) {
  const label = text("silentLabel");
  const url = silenceImageUrl(label);
  showImage(url, label, "silentAlt", preserveEdit);
}

function startAnalysis(rate) {
  return begin(rate, (key) => {
    if (inputState === "processing" || inputState === "stopping") report(key);
  });
}

async function makeArtwork(file, fromMic = false) {
  if (!file || fileInput.disabled) return;
  // The picker only suggests formats. Enforce the same list for drops and manual selections.
  if (!fromMic && !extensions.some(extension => file.name.toLowerCase().endsWith(extension))) {
    report("unsupportedFormat", true);
    return;
  }
  const title = fromMic ? null : (file.name.replace(/\.[^.]+$/u, "") || "Vox Picta");
  setInputState("processing");
  spinner.hidden = false;
  report(fromMic ? "analyzing" : "readingAudio");
  try {
    const job = file.finish ? file : await readRecording(file, report, startAnalysis);
    file = null;
    const result = job ? await job.finish() : { voiced: false };
    if (!result.voiced) {
      showSilence();
      report(result.silent ? "zeroReady" : "silentReady");
    } else {
      const url = URL.createObjectURL(new Blob([result.png], { type: "image/png" }));
      showImage(url, fromMic ? text("micName") : title, "generatedAlt");
      artTitle.dataset.microphone = String(fromMic);
      report("ready");
    }
    if (afterRender) await afterRender(art, result, fromMic ? stoppedAt : null);
  } catch (error) {
    console.error(error);
    report(error instanceof LocalizedError ? error.key : "fileError", true);
  } finally {
    spinner.hidden = true;
    setInputState("idle");
  }
}

async function toggleMicrophone() {
  if (inputState === "recording") {
    setInputState("stopping");
    report("micFinishing");
    stoppedAt = performance.now();
    micSession.stop();
    return;
  }
  if (inputState === "requesting") {
    micRequest.abort();
    resetMicrophone();
    report("micCancelled");
    return;
  }
  if (inputState !== "idle") return;

  const request = new AbortController();
  micRequest = request;
  setInputState("requesting");
  report("micPermission");
  let recording;
  try {
    const session = await startMicrophone(request.signal, startAnalysis);
    if (request.signal.aborted) return;
    stoppedAt = null;
    micSession = session;
    const started = performance.now();
    setInputState("recording");
    report("micRecording");
    updateMicTime(started);
    micClock = setInterval(() => updateMicTime(started), 1000);
    recording = await session.finished;
    if (!request.signal.aborted && !recording?.finish && !recording?.size) {
      throw new LocalizedError("micRecordingError");
    }
  } catch (error) {
    if (!request.signal.aborted) {
      console.error(error);
      report(error instanceof LocalizedError ? error.key : "micRecordingError", true);
    }
  } finally {
    if (micRequest === request) resetMicrophone();
  }
  if (!request.signal.aborted && (recording?.finish || recording?.size)) {
    void makeArtwork(recording, true);
  }
}

window.addEventListener("pagehide", () => {
  if (!micRequest) return;
  micRequest.abort();
  resetMicrophone();
  feedback.hidden = true;
  statusKey = undefined;
});

document.addEventListener(LANGUAGE_CHANGE, () => {
  if (statusKey) status.textContent = text(statusKey);
  if (art.dataset.i18nAlt === "silentAlt") showSilence(true);
  else if (artTitle.dataset.microphone === "true") setDefaultTitle(text("micName"), true);
});

recordMic.addEventListener("click", () => void toggleMicrophone());
fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  fileInput.value = "";
  void makeArtwork(file);
});
dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  if (fileInput.disabled) return;
  event.dataTransfer.dropEffect = "copy";
  dropZone.classList.add("is-dragover");
});
dropZone.addEventListener("dragleave", (event) => {
  if (!dropZone.contains(event.relatedTarget)) dropZone.classList.remove("is-dragover");
});
dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("is-dragover");
  void makeArtwork(event.dataTransfer.files[0]);
});
