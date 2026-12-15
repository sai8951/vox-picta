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

async function decodeTrack(file, job) {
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
    // Keep only one decoded interval in the Wasm filesystem.
    const seconds = 20;
    for (let offset = 0; ; offset += seconds) {
      const exit = await ffmpeg.exec([
        "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file",
        "-ss", String(offset), "-i", "/media/input", "-t", String(seconds),
        "-map", "0:a:0", "-vn", "-ac", "1", "-ar", String(SAMPLE_RATE), "-f", "f32le", "block",
      ]);
      if (exit !== 0) {
        if (missingTrack) return false;
        throw new LocalizedError("unreadableAudio");
      }
      const bytes = await ffmpeg.readFile("block");
      await ffmpeg.deleteFile("block");
      const pcm = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4);
      await job.write(pcm);
      if (!pcm.length) return offset > 0;
      // A partial interval may also be caused by codec priming. Only EOF ends the job.
    }
  } finally {
    ffmpeg.terminate();
  }
}

// Decode conventional PCM/float WAVs incrementally at the original sample rate.
async function wave(file, begin) {
  const header = new DataView(await file.slice(0, 65536).arrayBuffer());
  if (header.byteLength < 44 || header.getUint32(0) !== 0x52494646 ||
      header.getUint32(8) !== 0x57415645) return null;
  let format, channels, rate, bytes;
  for (let at = 12; at + 8 <= header.byteLength;) {
    const id = header.getUint32(at);
    const size = header.getUint32(at+4, true);
    at += 8;
    if (id === 0x666d7420 && size >= 16 && at+16 <= header.byteLength) {
      format = header.getUint16(at, true);
      channels = header.getUint16(at+2, true);
      rate = header.getUint32(at+4, true);
      bytes = header.getUint16(at+14, true)/8;
    }
    if (id === 0x64617461) {
      if (!channels || channels > 32 || rate < 4000 || rate > 384000 || !((format === 1 && [1,2,3,4].includes(bytes)) ||
          (format === 3 && bytes === 4))) return null;
      const job = begin(rate);
      const stride = channels*bytes;
      const end = Math.min(file.size, at+size);
      if (end-at < stride) throw new LocalizedError("emptyFile");
      for (; at < end; at += 32768*stride) {
        const data = new DataView(await file.slice(at, Math.min(end, at+32768*stride)).arrayBuffer());
        const pcm = new Float32Array(Math.floor(data.byteLength/stride));
        for (let i = 0; i < pcm.length; i++) {
          let sum = 0;
          for (let c = 0; c < channels; c++) {
            const pos = i*stride+c*bytes;
            if (format === 3) sum += data.getFloat32(pos, true);
            else if (bytes === 1) sum += (data.getUint8(pos)-128)/128;
            else if (bytes === 2) sum += data.getInt16(pos, true)/32768;
            else if (bytes === 3) sum += (data.getInt8(pos+2)*65536+data.getUint16(pos,true))/8388608;
            else sum += data.getInt32(pos, true)/2147483648;
          }
          pcm[i] = sum/channels;
        }
        await job.write(pcm);
      }
      return job;
    }
    at += size + size%2;
  }
  return null;
}

// Compressed byte count alone cannot bound the PCM size of a long, quiet file.
async function shortClip(file) {
  if (file.size >= 8*1024*1024) return false;
  const tag = document.createElement("audio");
  const url = URL.createObjectURL(file);
  try {
    return await new Promise(resolve => {
      const timer = setTimeout(() => resolve(false), 3000);
      tag.preload = "metadata";
      tag.onloadedmetadata = () => {
        clearTimeout(timer);
        resolve(tag.duration <= 150 || (!Number.isFinite(tag.duration) && file.size < 1024*1024));
      };
      tag.onerror = () => {
        clearTimeout(timer);
        resolve(file.size < 1024*1024);
      };
      tag.src = url;
    });
  } finally {
    tag.removeAttribute("src");
    URL.revokeObjectURL(url);
  }
}

export async function readRecording(file, report, begin) {
  if (!file.size) throw new LocalizedError("emptyFile");
  let active;
  const start = rate => (active = begin(rate));
  try {
    const wav = await wave(file, start);
    if (wav) return wav;
    const OfflineContext = window.OfflineAudioContext ?? window.webkitOfflineAudioContext;
    if (!OfflineContext) throw new LocalizedError("unsupportedBrowser");
    if (await shortClip(file)) {
      const context = new OfflineContext(1, 1, SAMPLE_RATE);
      const audio = await context.decodeAudioData(await file.arrayBuffer()).catch(() => null);
      if (audio) {
        const job = start(SAMPLE_RATE);
        await job.write(mono(audio));
        return job;
      }
    }
    report("loadingDecoder");
    const job = start(SAMPLE_RATE);
    if (await decodeTrack(file, job)) return job;
    job.cancel();
    return null;
  } catch (error) {
    active?.cancel();
    throw error;
  }
}
