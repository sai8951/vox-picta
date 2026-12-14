import { LocalizedError } from "./audio.js";

export async function startMicrophone(signal) {
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder !== "function") {
    throw new LocalizedError("micUnavailable");
  }

  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
    });
  } catch (error) {
    const key = error.name === "NotAllowedError" ? "micDenied" : "micInputError";
    throw new LocalizedError(key, { cause: error });
  }

  const releaseTracks = () => stream.getTracks().forEach((track) => track.stop());
  if (signal.aborted) {
    releaseTracks();
    return null;
  }

  try {
    const recorder = new MediaRecorder(stream);
    const stop = () => {
      if (recorder.state !== "inactive") recorder.stop();
    };
    const cancel = () => {
      stop();
      releaseTracks();
    };
    const cleanup = () => {
      signal.removeEventListener("abort", cancel);
      releaseTracks();
    };

    const chunks = [];
    const finished = new Promise((resolve, reject) => {
      recorder.addEventListener("dataavailable", ({ data }) => {
        if (data.size) chunks.push(data);
      });
      recorder.addEventListener("stop", () => {
        cleanup();
        const audio = signal.aborted ? null : new Blob(chunks, { type: recorder.mimeType || chunks[0]?.type || "" });
        chunks.length = 0;
        resolve(audio);
      }, { once: true });
      recorder.addEventListener("error", ({ error }) => {
        cleanup();
        chunks.length = 0;
        reject(new LocalizedError("micRecordingError", { cause: error }));
      }, { once: true });
    });

    recorder.start();
    signal.addEventListener("abort", cancel, { once: true });
    return { stop, finished };
  } catch (error) {
    releaseTracks();
    throw new LocalizedError("micRecordingError", { cause: error });
  }
}
