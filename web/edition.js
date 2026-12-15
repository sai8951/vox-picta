// Public build. The worker always uses the same settings, independent of the URL.
export const workerURL = new URL("./art-worker.js", import.meta.url);
export const afterRender = null;

export function startSession(runtime, rate) {
  runtime.globals.set("rate", rate);
  runtime.runPython(`
session = Performance(rate, style=Style(layers="timbre", whisper="cool"), retain_features=False)
  `);
}

export function finishSession(runtime) {
  return { voiced: runtime.runPython("bool(complete(session)[1].strokes)") };
}
