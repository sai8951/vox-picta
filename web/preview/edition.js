// Local preview only. Pass the URL settings to the isolated worker.
export const workerURL = new URL("./art-worker.js", import.meta.url);
workerURL.search = location.search;
const options = new URLSearchParams(location.search);
const debug = options.has("debug");

export async function afterRender(art, result, stoppedAt) {
  if (!debug) return;
  await art.decode().catch(() => {});
  const elapsed = stoppedAt ? (performance.now()-stoppedAt)/1000 : null;
  const { inspect } = await import("./debug.js");
  inspect(art, result.trace, elapsed);
}

export function startSession(runtime, rate) {
  const style = {};
  if (debug) {
    for (const key of ["layout", "palette", "layers"]) {
      if (options.has(key)) style[key] = options.get(key);
    }
    const mode = options.get("whisper");
    if (["1", "cool", "pure", "pitch"].includes(mode)) {
      style.whisper = mode === "1" ? "cool" : mode;
      style.layers ??= "timbre";
    }
  }
  runtime.globals.set("rate", rate);
  runtime.globals.set("debug", debug);
  runtime.globals.set("style_json", JSON.stringify(style));
  runtime.runPython(`
import json
session = Performance(rate, debug, Style(**json.loads(style_json)), retain_features=False)
  `);
}

export function finishSession(runtime, take) {
  const voiced = runtime.runPython(`
from vox_picta.diagnostics import trace_parts

def inspect_session(session):
    features, comp = complete(session)
    if debug:
        with open('/trace.json', 'w') as out:
            out.writelines(trace_parts(features, comp, session.timings, session.style, summary=features.duration_s > 600))
    return bool(comp.strokes)

inspect_session(session)
  `);
  return { voiced, trace: debug ? take(runtime, "/trace.json") : null };
}
