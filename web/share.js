const SITE_URL = "https://sai8951.github.io/vox-picta/";
const HASHTAG = "#VoxPicta";
const POST = SITE_URL + "\n" + HASHTAG;

function wrapTitle(ctx, title, width) {
  const lines = [];
  let line = "";
  // Prefer word boundaries, then split oversized tokens at grapheme boundaries.
  function segments(value, granularity) {
    if (!Intl.Segmenter) return Array.from(value);
    const segmenter = new Intl.Segmenter(document.documentElement.lang, { granularity });
    return Array.from(segmenter.segment(value), part => part.segment);
  }
  function append(part) {
    if (line && ctx.measureText(line + part).width > width) {
      lines.push(line.trimEnd());
      line = "";
    }
    line += line ? part : part.trimStart();
  }
  for (const word of segments(title, "word")) {
    if (ctx.measureText(word).width > width) {
      for (const char of segments(word, "grapheme")) append(char);
    } else append(word);
  }
  if (line) lines.push(line);
  return lines;
}

function captionFilename(title) {
  const suffix = "_with-caption.png";
  // Keep the entire suffix within 255 bytes, even for multibyte titles.
  const bytes = new TextEncoder().encode(title);
  const stem = new TextDecoder().decode(bytes.subarray(0, 255 - suffix.length), { stream: true });
  return stem + suffix;
}

async function shareFile(image, { title, filename }) {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  const width = image.naturalWidth;
  const height = image.naturalHeight;
  const style = getComputedStyle(document.documentElement);
  const heading = "42px " + style.getPropertyValue("--serif");
  const credit = "Vox Picta: " + SITE_URL;
  const detail = "24px " + style.fontFamily;
  // Align visible ink. Mincho and Latin fonts have different side bearings.
  function measure(value) {
    const bounds = ctx.measureText(value);
    const offset = bounds.actualBoundingBoxLeft ?? 0;
    return { value, offset, width: offset + (bounds.actualBoundingBoxRight ?? bounds.width) };
  }
  ctx.textAlign = "left";
  ctx.font = heading;
  const lines = wrapTitle(ctx, title, width * .6).map(measure);
  ctx.font = detail;
  const label = measure(credit);
  // Let the larger serif letters hang slightly left of the smaller credit.
  const overhang = 2;
  const left = Math.floor(width - 56 - Math.max(label.width + overhang, ...lines.map(line => line.width)));
  const lineHeight = 58;
  canvas.width = width;
  canvas.height = height + 88 + lines.length * lineHeight;
  ctx.drawImage(image, 0, 0);
  // Keep even unusually tall glyphs entirely below the original artwork.
  ctx.beginPath();
  ctx.rect(0, height, width, canvas.height - height);
  ctx.clip();
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, height, width, canvas.height - height);
  ctx.textAlign = "left";
  ctx.fillStyle = style.getPropertyValue("--ink");
  ctx.font = heading;
  lines.forEach((line, i) => ctx.fillText(line.value, left + line.offset, height + 66 + i * lineHeight));
  ctx.fillStyle = "#696969";
  ctx.font = detail;
  ctx.fillText(credit, left + overhang + label.offset, canvas.height - 34);

  const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
  if (!blob) throw new Error("PNG encoding failed");
  return new File([blob], filename, { type: "image/png" });
}

// Native “Save image as…” may derive a UUID from the blob URL. A direct
// activation can suggest a filename without intercepting the context menu.
function namedSave(image) {
  image.addEventListener("click", () => {
    if (!image.dataset.namedSave || image.onclick) return; // Preserve the local stroke inspector.
    const link = document.createElement("a");
    link.href = image.src;
    link.download = image.dataset.namedSave;
    link.click();
  });
  image.addEventListener("keydown", event => {
    if (event.key === "Enter" && image.dataset.namedSave) image.click();
  });
}

export function setupSharing(art) {
  const { text, LANGUAGE_CHANGE } = window.voxPictaLanguage;
  const dialog = document.querySelector("#share-dialog");
  const preview = dialog.querySelector("#share-preview");
  const status = dialog.querySelector("#preview-status");
  const copyStatus = dialog.querySelector("#copy-status");
  const manual = dialog.querySelector("#copy-manual");
  const shareImage = dialog.querySelector("#share-image");
  const shareStatus = dialog.querySelector("#share-status");
  const xLink = dialog.querySelector("#share-x");

  function updateDraft(title) {
    const [open, close] = text("titleQuotes");
    const quoted = title.startsWith(open) && title.endsWith(close) ? title : open + title + close;
    manual.value = quoted + "\n" + POST;
    xLink.href = "https://x.com/intent/tweet?text=" + encodeURIComponent(manual.value);
  }

  document.querySelector("#share").addEventListener("click", () => {
    manual.hidden = true;
    copyStatus.textContent = "";
    dialog.showModal();
    dialog.scrollTop = 0;
  });
  dialog.querySelector("#close-share").addEventListener("click", () => dialog.close());
  // The backdrop and the dialog padding both target the dialog itself.
  function onBackdrop(event) {
    if (event.target !== dialog) return false;
    const { left, right, top, bottom } = dialog.getBoundingClientRect();
    return event.clientX < left || event.clientX >= right ||
           event.clientY < top || event.clientY >= bottom;
  }
  let startedOutside = false;
  dialog.addEventListener("pointerdown", event => {
    startedOutside = onBackdrop(event);
  });
  dialog.addEventListener("click", event => {
    if (startedOutside && onBackdrop(event)) dialog.close();
    startedOutside = false;
  });

  // Site links stay independent of the artwork and its editable title.
  const url = encodeURIComponent(SITE_URL);
  document.querySelector("#site-x").href = "https://x.com/intent/tweet?text=" + encodeURIComponent(POST);
  document.querySelector("#site-facebook").href = "https://www.facebook.com/sharer/sharer.php?u=" + url;
  document.querySelector("#site-line").href = "https://social-plugins.line.me/lineit/share?url=" + url;
  const siteURL = document.querySelector("#site-url");
  siteURL.value = SITE_URL;
  bindCopy("#copy-site", siteURL, document.querySelector("#site-status"));
  bindCopy("#copy-link", manual, copyStatus);

  function bindCopy(selector, field, feedback) {
    let clearFeedback;
    document.querySelector(selector).addEventListener("click", async () => {
      clearTimeout(clearFeedback);
      try {
        await navigator.clipboard.writeText(field.value);
        field.hidden = true;
        feedback.textContent = text("copied");
        clearFeedback = setTimeout(() => { feedback.textContent = ""; }, 2000);
      } catch {
        field.hidden = false;
        field.focus();
        field.select();
        feedback.textContent = text("manualCopy");
      }
    });
  }

  let current;
  let timer;
  namedSave(art);
  namedSave(preview);
  function describeSave() {
    for (const image of [art, preview]) {
      image.dataset.namedSave = image === art ? current.title + ".png" : current.filename;
      image.tabIndex = 0;
      image.title = text("namedSave") + " " + image.dataset.namedSave;
      image.setAttribute("aria-description", image.title);
    }
  }

  function explain(error) {
    return [error.name, error.message].filter(Boolean).join(": ") || String(error);
  }

  function enableSharing(file, request) {
    const payload = { files: [file] };
    try {
      request.unsupported = !navigator.share || !navigator.canShare?.(payload);
    } catch (error) {
      shareStatus.textContent = explain(error);
      return;
    }
    if (request.unsupported) {
      shareStatus.textContent = text("unsupported");
      return;
    }
    shareImage.disabled = false;
    shareImage.onclick = async () => {
      shareStatus.textContent = "";
      try {
        await navigator.share(payload);
      } catch (error) {
        if (error.name !== "AbortError" && request === current) shareStatus.textContent = explain(error);
      }
    };
  }

  document.addEventListener(LANGUAGE_CHANGE, () => {
    if (!current) return;
    updateDraft(current.title);
    describeSave();
    if (current.unsupported) shareStatus.textContent = text("unsupported");
  });

  async function prepare(request) {
    try {
      await art.decode();
      if (request !== current) return;
      const file = await shareFile(art, request);
      if (request !== current) return;
      preview.src = URL.createObjectURL(file);
      await preview.decode();
      if (request !== current) return;
      preview.hidden = false;
      status.textContent = "";
      enableSharing(file, request);
    } catch (error) {
      if (request === current) status.textContent = text("shareError") + " " + explain(error);
    }
  }

  // Retain one derived PNG while the title and original are unchanged. Closing
  // the dialog must not revoke a URL still used by the browser's save menu.
  return function updateShare(title) {
    if (current?.source === art.src && current.title === title) return;
    current = { title, source: art.src, filename: captionFilename(title) };
    updateDraft(current.title);
    describeSave();
    clearTimeout(timer);
    if (preview.hasAttribute("src")) URL.revokeObjectURL(preview.src);
    preview.removeAttribute("src");
    preview.hidden = true;
    shareImage.disabled = true;
    shareImage.onclick = null;
    shareStatus.textContent = "";
    status.textContent = text("preparing");
    timer = setTimeout(prepare, 120, current);
  };
}
