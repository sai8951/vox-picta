import { begin } from "./engine.js";
import { afterRender } from "./edition.js";
import { LocalizedError, readRecording } from "./audio.js";
import { startMicrophone } from "./microphone.js";
import { silenceImageUrl } from "./silence.js";

const { LANGUAGE_CHANGE, text } = window.voxPictaLanguage;
const fileInput = document.querySelector("#recording");
const choose = document.querySelector("#choose");
const recordMic = document.querySelector("#record-mic");
const micLabel = document.querySelector("#mic-label");
const micTime = document.querySelector("#mic-time");
const dropZone = document.querySelector("#drop-zone");
const feedback = document.querySelector("#feedback");
const status = document.querySelector("#status");
const spinner = document.querySelector("#busy-indicator");
const art = document.querySelector("#art");
const artKind = document.querySelector("#art-kind");
const artTitle = document.querySelector("#art-title");
const details = document.querySelector("#art-details");
const sampleSource = document.querySelector("#sample-source");
const save = document.querySelector("#save");

let stoppedAt;
let imageUrl;
let statusKey;
let inputState = "idle";
let micRequest;
let micSession;
let micClock;
const sampleAudio = new Audio("./assets/Happy_Birthday_Vox-Picta.m4a");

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

function setInputState(state) {
  inputState = state;
  fileInput.disabled = state !== "idle";
  choose.setAttribute("aria-disabled", String(fileInput.disabled));
  recordMic.disabled = state === "processing" || state === "stopping";
  recordMic.dataset.active = String(state === "recording");
  micTime.hidden = state !== "recording";

  const labels = { requesting: "cancelMic", recording: "stopMic", stopping: "stopMic" };
  const key = labels[state] ?? "startMic";
  micLabel.dataset.i18n = key;
  micLabel.textContent = text(key);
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

function showImage(url, title, filename, altKey) {
  const previousUrl = imageUrl;
  imageUrl = url;
  art.src = imageUrl;
  art.dataset.i18nAlt = altKey;
  art.alt = text(altKey);
  artKind.dataset.i18n = "generated";
  artKind.textContent = text("generated");
  if (previousUrl) URL.revokeObjectURL(previousUrl);
  artTitle.removeAttribute("lang");
  artTitle.textContent = title;
  sampleSource.hidden = true;
  details.hidden = false;
  details.textContent = "1600 × 900 · PNG";
  save.href = imageUrl;
  save.download = filename;
  save.hidden = false;
}

function showSilence() {
  const label = text("silentLabel");
  const url = silenceImageUrl(label);
  showImage(url, label, `${label}.png`, "silentAlt");
}

function startAnalysis(rate) {
  return begin(rate, (key) => {
    if (inputState === "processing" || inputState === "stopping") report(key);
  });
}

async function makeArtwork(file, recordingTitle) {
  if (!file || fileInput.disabled) return;
  const title = recordingTitle ?? (file.name.replace(/\.[^.]+$/u, "") || "Vox Picta");
  setInputState("processing");
  spinner.hidden = false;
  report(recordingTitle ? "analyzing" : "readingAudio");
  try {
    const job = file.finish ? file : await readRecording(file, report, startAnalysis);
    file = null;
    const result = job ? await job.finish() : { voiced: false };
    if (!result.voiced) {
      showSilence();
      report(result.silent ? "zeroReady" : "silentReady");
    } else {
      const url = URL.createObjectURL(new Blob([result.png], { type: "image/png" }));
      showImage(url, title, `${title}-vox-picta.png`, "generatedAlt");
      report("ready");
    }
    if (afterRender) await afterRender(art, result, recordingTitle ? stoppedAt : null);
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
    void makeArtwork(recording, text("micName"));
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
  if (art.dataset.i18nAlt === "silentAlt") showSilence();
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
