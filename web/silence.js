export function silenceImageUrl(label) {
  const canvas = document.createElement("canvas");
  canvas.width = 1600;
  canvas.height = 900;

  const context = canvas.getContext("2d");
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#242b26";
  context.font = '600 104px Georgia, "Hiragino Mincho ProN", "Yu Mincho", serif';
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillText(label, canvas.width / 2, canvas.height / 2, canvas.width * 0.82);

  const base64 = canvas.toDataURL("image/png").split(",")[1];
  const bytes = Uint8Array.from(atob(base64), (character) => character.charCodeAt(0));
  return URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
}
