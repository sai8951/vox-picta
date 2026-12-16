export const SITE_URL = "https://sai8951.github.io/vox-picta/";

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

export function shareFile(image, title) {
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

  // Prepare one file for all menu actions before the next user gesture.
  const encoded = canvas.toDataURL("image/png").split(",")[1];
  if (!encoded) throw new Error("PNG encoding failed");
  const binary = atob(encoded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  const name = new TextEncoder().encode(title).length <= 245 ? title + "-share.png" : "Vox-Picta-share.png";
  return new File([bytes], name, { type: "image/png" });
}
