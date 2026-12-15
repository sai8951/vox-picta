import { startSession, finishSession } from "./edition.js";
import { loadPyodide } from "./runtime/pyodide/pyodide.mjs";

const runtimeURL = new URL("./runtime/", import.meta.url);
let runtimePromise;

async function startPython() {
  const indexURL = new URL("./pyodide/", runtimeURL);
  const options = { indexURL: indexURL.href, packages: ["numpy", "pillow"] };
  if (typeof DecompressionStream !== "function") return loadPyodide(options);

  const wasmURL = new URL("pyodide.asm.wasm", indexURL).href;
  const nativeFetch = self.fetch;
  // Replace only this worker's Wasm startup request. Pyodide can still compile it as a stream.
  self.fetch = async (input, init) => {
    const url = input instanceof Request ? input.url : String(input);
    if (url === wasmURL) {
      const compressed = await nativeFetch.call(self, `${wasmURL}.gz`, init).catch(() => null);
      if (compressed?.ok && compressed.body) {
        return new Response(compressed.body.pipeThrough(new DecompressionStream("gzip")), {
          headers: { "Content-Type": "application/wasm" },
        });
      }
    }
    return nativeFetch.call(self, input, init);
  };
  try {
    return await loadPyodide(options);
  } finally {
    self.fetch = nativeFetch;
  }
}

async function prepareRuntime() {
  const bundleRequest = fetch(new URL("./vox-picta.zip", runtimeURL)).then(async (response) => {
    if (!response.ok) throw new Error(`Artwork library could not be loaded (${response.status})`);
    return response.arrayBuffer();
  });
  const [runtime, bundle] = await Promise.all([startPython(), bundleRequest]);
  runtime.unpackArchive(bundle, "zip", { extractDir: "/artwork" });
  runtime.runPython(`
import sys
sys.path.insert(0, '/artwork')
import numpy as np
from time import perf_counter
from vox_picta.pipeline import Performance
from vox_picta.style import Style
from vox_picta.render import render_image

def complete(session):
    features, comp = session.finish()
    if comp.strokes:
        start = perf_counter()
        render_image(comp.strokes, session.style).save('/artwork.png')
        session.timings['render_png'] = perf_counter() - start
    return features, comp
  `);
  return runtime;
}

function take(runtime, path) {
  const data = runtime.FS.readFile(path);
  runtime.FS.unlink(path);
  return data.buffer;
}

async function processMessage(data) {
  runtimePromise ??= prepareRuntime();
  const runtime = await runtimePromise;
  if (data.type === "begin") {
    startSession(runtime, data.rate);
    self.postMessage({ type: "ready" });
  } else if (data.type === "pcm") {
    runtime.FS.writeFile("/block", new Uint8Array(data.buffer));
    try {
      runtime.runPython("session.push(np.fromfile('/block', dtype='<f4'))");
    } finally {
      runtime.FS.unlink("/block");
    }
    self.postMessage({ type: "ack" });
  } else if (data.type === "finish") {
    self.postMessage({ status: "painting" });
    const silent = runtime.runPython("session.analyzer.silent");
    const result = finishSession(runtime, take);
    runtime.runPython("del session");
    const png = result.voiced ? take(runtime, "/artwork.png") : null;
    const transfer = Object.values(result).filter(value => value instanceof ArrayBuffer);
    if (png) transfer.push(png);
    self.postMessage({ type: "result", png, silent, ...result }, transfer);
  }
}

// Messages arriving during Wasm startup must never overtake buffered microphone frames.
let queue = Promise.resolve();
self.onmessage = ({ data }) => {
  queue = queue.then(() => processMessage(data)).catch((error) => {
    console.error(error);
    self.postMessage({ error: "artworkError" });
    self.close();
  });
};
