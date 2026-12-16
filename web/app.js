import { begin } from "./engine.js";
import { afterRender } from "./edition.js";
import { LocalizedError, readRecording } from "./audio.js";
import { startMicrophone } from "./microphone.js";
import { silenceImageUrl } from "./silence.js";
import { shareFile, SITE_URL } from "./share.js";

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
const sampleTitle = document.querySelector("#sample-title");
const filename = document.querySelector("#filename");
const artTitle = document.querySelector("#art-title");
const details = document.querySelector("#art-details");
const sampleSource = document.querySelector("#sample-source");
const save = document.querySelector("#save");
const share = document.querySelector("#share");
const otherShare = document.querySelector("#share-other");
const openX = document.querySelector("#open-x");
const openInstagram = document.querySelector("#open-instagram");
const shareX = document.querySelector("#share-x");
const shareHelp = document.querySelector("#share-help");
let saveBeforeX;
let sharedFile;
// Site links never include the local artwork, its title or the current page query.
const encodedSite = encodeURIComponent(SITE_URL);
openX.href = "https://x.com/intent/tweet?text=" + encodeURIComponent(SITE_URL + "\n#vox_picta");
document.querySelector("#site-x").href = openX.href;
document.querySelector("#site-facebook").href =
  "https://www.facebook.com/sharer/sharer.php?u=" + encodedSite;
document.querySelector("#share-line").href =
  "https://social-plugins.line.me/lineit/share?url=" + encodedSite;
const options = document.querySelector("#share-options");
const saveShare = document.querySelector("#save-share");
const shareStatus = document.querySelector("#share-status");
const siteUrl = document.querySelector("#site-url");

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

// Only a filename stem. Never interpolate a title into HTML, a URL or a path.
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
  if (save.download !== title + ".png") clearShare();
  if (commit) artTitle.value = title;
  artTitle.parentElement.dataset.title = artTitle.value;
  save.download = title + ".png";
  return title;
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
save.addEventListener("click", () => syncName(true));

function shareMessage(key) {
  if (key) shareStatus.dataset.i18n = key;
  else delete shareStatus.dataset.i18n;
  shareStatus.textContent = key ? text(key) : "";
}

function clearShare() {
  if (saveShare.hasAttribute("href")) {
    URL.revokeObjectURL(saveShare.href);
    saveShare.removeAttribute("href");
  }
  options.hidden = true;
  share.setAttribute("aria-expanded", "false");
  sharedFile = undefined;
  openX.hidden = true;
  openInstagram.hidden = true;
  siteUrl.hidden = true;
  shareMessage();
}

art.addEventListener("load", () => {
  if (art.src === imageUrl) share.disabled = false;
});

share.addEventListener("click", () => {
  if (!options.hidden) return clearShare();
  const title = syncName(true);
  clearShare();
  try {
    sharedFile = shareFile(art, title);
    saveShare.href = URL.createObjectURL(sharedFile);
    saveShare.download = sharedFile.name;
  } catch {
    shareMessage("shareError");
    return;
  }
  otherShare.hidden = true;
  try {
    otherShare.hidden = !(navigator.share && navigator.canShare?.({ files: [sharedFile] }));
  } catch {
    // The local copy and download actions still work without native sharing.
  }
  // A narrow desktop window still supports keyboard paste. Choose once per menu
  // so the instructions and the X action always agree.
  saveBeforeX = navigator.userAgentData?.mobile || matchMedia("(pointer: coarse)").matches
    || /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);
  const helpKey = saveBeforeX ? (otherShare.hidden ? "shareMobileSave" : "shareMobile") : "shareHelp";
  shareHelp.dataset.i18n = helpKey;
  shareHelp.textContent = text(helpKey);
  options.hidden = false;
  share.setAttribute("aria-expanded", "true");
  shareX.focus();
});

options.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    clearShare();
    share.focus();
  }
});

otherShare.addEventListener("click", async () => {
  const file = sharedFile;
  shareMessage();
  try {
    await navigator.share({ files: [file], title: artTitle.value, url: SITE_URL });
  } catch (error) {
    if (error.name !== "AbortError" && sharedFile === file) shareMessage("shareUnavailable");
  }
});

async function copyImage(forX) {
  const file = sharedFile;
  openX.hidden = true;
  openInstagram.hidden = true;
  try {
    await navigator.clipboard.write([new ClipboardItem({ "image/png": file })]);
  } catch {
    if (sharedFile !== file) return;
    shareMessage("copyFailed");
    openX.hidden = !forX;
    return;
  }
  if (sharedFile !== file) return;
  shareMessage(forX ? "pasteX" : "imageCopied");
  if (forX) openComposer();
}

function openComposer() {
  // Clipboard or download prompts may consume activation. Keep a direct link if blocked.
  const tab = window.open("about:blank", "_blank");
  if (tab) {
    tab.opener = null;
    tab.location.replace(openX.href);
  } else {
    openX.hidden = false;
    openX.focus();
  }
}

shareX.addEventListener("click", () => {
  if (!saveBeforeX) return copyImage(true);
  openInstagram.hidden = true;
  openX.hidden = true;
  saveShare.click();
  shareMessage("attachX");
  openComposer();
});
document.querySelector("#copy-image").addEventListener("click", () => copyImage(false));
document.querySelector("#share-instagram").addEventListener("click", () => {
  saveShare.click();
  openX.hidden = true;
  openInstagram.hidden = false;
  shareMessage("instagramHelp");
  openInstagram.focus();
});

document.querySelector("#copy-url").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(SITE_URL);
    if (!options.hidden) shareMessage("copied");
  } catch {
    if (options.hidden) return;
    siteUrl.value = SITE_URL;
    siteUrl.hidden = false;
    siteUrl.focus();
    siteUrl.select();
    shareMessage("manualCopy");
  }
});

function setDefaultTitle(title, preserveEdit = false) {
  const edited = preserveEdit && artTitle.value !== artTitle.defaultValue;
  artTitle.defaultValue = safeTitle(title) || "Vox Picta";
  if (!edited) artTitle.value = artTitle.defaultValue;
  syncName(true);
}

function showImage(url, title, altKey, preserveEdit = false) {
  clearShare();
  share.hidden = false;
  share.disabled = true;
  const previousUrl = imageUrl;
  imageUrl = url;
  art.src = imageUrl;
  art.dataset.i18nAlt = altKey;
  art.alt = text(altKey);
  artKind.dataset.i18n = "generated";
  artKind.textContent = text("generated");
  if (previousUrl) URL.revokeObjectURL(previousUrl);
  sampleTitle.hidden = true;
  sampleSource.hidden = true;
  filename.hidden = false;
  setDefaultTitle(title, preserveEdit);
  details.hidden = false;
  save.href = imageUrl;
  save.hidden = false;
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
