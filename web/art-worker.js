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
from vox_picta.browser_features import extract_browser_features
from vox_picta.mapping import map_strokes
from vox_picta.measurements import SILENCE_RMS
from vox_picta.render import render_image
  `);
  return runtime;
}

self.onmessage = async ({ data: samples }) => {
  try {
    if (!runtimePromise) {
      self.postMessage({ status: "loadingEngine" });
      runtimePromise = prepareRuntime();
    }
    const runtime = await runtimePromise;

    self.postMessage({ status: "analyzing" });
    runtime.FS.writeFile("/samples.f32", new Uint8Array(samples));
    let silent;
    try {
      silent = runtime.runPython(`
features = extract_browser_features(np.fromfile('/samples.f32', dtype='<f4'))
silent = not bool(np.any(features.rms >= SILENCE_RMS))
strokes = () if silent else map_strokes(features)
del features
silent
      `);
    } finally {
      runtime.FS.unlink("/samples.f32");
    }
    if (silent) {
      self.postMessage({ silent: true });
      return;
    }

    self.postMessage({ status: "painting" });
    const voiced = runtime.runPython(`
render_image(strokes).save('/artwork.png')
has_strokes = bool(strokes)
del strokes
has_strokes
    `);
    const png = runtime.FS.readFile("/artwork.png");
    runtime.FS.unlink("/artwork.png");
    self.postMessage({ png: png.buffer, voiced }, [png.buffer]);
  } catch (error) {
    console.error(error);
    self.postMessage({ error: "artworkError" });
  }
};
