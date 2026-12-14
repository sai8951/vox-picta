const SAMPLE_RATE = 22_050; // Matches vox_picta.measurements.SAMPLE_RATE.
const FFMPEG_CORE = "https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.10/dist/esm/";

export class LocalizedError extends Error {
  constructor(key, options) {
    super(key, options);
    this.key = key;
  }
}

function mono(audio) {
  const samples = new Float32Array(audio.length);
  for (let channel = 0; channel < audio.numberOfChannels; channel++) {
    const data = audio.getChannelData(channel);
    for (let i = 0; i < data.length; i++) {
      samples[i] += data[i] / audio.numberOfChannels;
    }
  }
  return samples;
}

async function decodeTrack(file) {
  const { FFmpeg } = await import("./runtime/ffmpeg/index.js");
  const ffmpeg = new FFmpeg();
  let missingTrack = false;
  ffmpeg.on("log", ({ message }) => {
    missingTrack ||= message.includes("matches no streams");
  });
  try {
    try {
      await ffmpeg.load({ coreURL: `${FFMPEG_CORE}ffmpeg-core.js`, wasmURL: `${FFMPEG_CORE}ffmpeg-core.wasm` });
    } catch (error) {
      throw new LocalizedError("decoderError", { cause: error });
    }

    // Mount the local Blob if WORKERFS is available, avoiding a second full copy of the video.
    await ffmpeg.createDir("/media");
    const mounted = await ffmpeg.mount("WORKERFS", { blobs: [{ name: "input", data: file }] }, "/media");
    if (!mounted) {
      await ffmpeg.writeFile("/media/input", new Uint8Array(await file.arrayBuffer()));
    }
    const exit = await ffmpeg.exec([
      "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file",
      "-i", "/media/input", "-map", "0:a:0", "-vn", "-c:a", "pcm_s16le", "audio.wav",
    ]);
    if (exit !== 0) {
      if (missingTrack) return null;
      throw new LocalizedError("unreadableAudio");
    }
    const wav = await ffmpeg.readFile("audio.wav");
    const chunks = new DataView(wav.buffer, wav.byteOffset, wav.byteLength);
    for (let offset = 12; offset + 8 <= chunks.byteLength;) {
      const size = chunks.getUint32(offset + 4, true);
      if (chunks.getUint32(offset) === 0x64617461) { // RIFF's "data" chunk.
        if (size === 0) return null;
        break;
      }
      offset += 8 + size + (size % 2);
    }
    return wav.byteOffset === 0 && wav.byteLength === wav.buffer.byteLength ? wav.buffer : wav.slice().buffer;
  } finally {
    ffmpeg.terminate();
  }
}

export async function readRecording(file, report) {
  if (!file.size) {
    throw new LocalizedError("emptyFile");
  }
  const OfflineContext = window.OfflineAudioContext ?? window.webkitOfflineAudioContext;
  if (!OfflineContext) {
    throw new LocalizedError("unsupportedBrowser");
  }
  const context = new OfflineContext(1, 1, SAMPLE_RATE);
  try {
    return mono(await context.decodeAudioData(await file.arrayBuffer()));
  } catch {
    report("loadingDecoder");
    const wav = await decodeTrack(file);
    return wav === null ? null : mono(await context.decodeAudioData(wav));
  }
}
