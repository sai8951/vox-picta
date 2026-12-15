import { LocalizedError } from "./audio.js";

export async function startMicrophone(signal, begin) {
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
    throw new LocalizedError("micUnavailable");
  }

  const AudioContext = window.AudioContext ?? window.webkitAudioContext;
  let context;
  try {
    if (AudioContext && window.AudioWorkletNode) context = new AudioContext();
  } catch {
    // MediaRecorder can still work if the device has run out of audio contexts.
  }
  // Resume during the initiating tap for mobile browsers.
  const resumed = context?.resume().catch(() => {});
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
    });
  } catch (error) {
    void context?.close();
    const key = error.name === "NotAllowedError" ? "micDenied" : "micInputError";
    throw new LocalizedError(key, { cause: error });
  }

  const releaseTracks = () => stream.getTracks().forEach((track) => track.stop());
  if (signal.aborted) {
    void context?.close();
    releaseTracks();
    return null;
  }

  if (context) {
    try {
      await resumed;
      await context.audioWorklet.addModule(new URL("./capture.js", import.meta.url));
      if (signal.aborted) {
        releaseTracks();
        await context.close();
        return null;
      }
      if (context.state !== "running") throw new Error("Audio context suspended");
      const source = context.createMediaStreamSource(stream);
      const node = new AudioWorkletNode(context, "vox-capture");
      const job = begin(context.sampleRate);
      let stop;
      const finished = new Promise((resolve, reject) => {
        let timer;
        let ended = false;
        const close = (error) => {
          if (ended) return;
          ended = true;
          clearTimeout(timer);
          signal.removeEventListener("abort", cancel);
          node.port.onmessage = null;
          source.disconnect();
          node.disconnect();
          releaseTracks();
          void context.close();
          if (error || signal.aborted) job.cancel();
          if (error) reject(error);
          else resolve(signal.aborted ? null : job);
        };
        const cancel = () => close();
        stop = () => {
          node.port.postMessage("flush");
          timer = setTimeout(() => close(new LocalizedError("micRecordingError")), 3000);
        };
        signal.addEventListener("abort", cancel, { once: true });
        stream.getAudioTracks()[0].addEventListener("ended", stop, { once: true });
        job.failed.catch(close);
        node.onprocessorerror = () => close(new LocalizedError("micRecordingError"));
        node.port.onmessage = ({ data }) => {
          if (data === null) close();
          else job.push(data);
        };
        try {
          source.connect(node);
          node.connect(context.destination); // The processor's output is always silent.
        } catch (error) {
          close(new LocalizedError("micRecordingError", { cause: error }));
        }
      });
      return { stop, finished };
    } catch (error) {
      await context.close().catch(() => {});
      if (signal.aborted) {
        releaseTracks();
        return null;
      }
    }
  }
  // Older engines can still capture a compressed recording for the file pipeline.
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
