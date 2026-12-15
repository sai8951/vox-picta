import { workerURL } from "./edition.js";
import { LocalizedError } from "./audio.js";

let worker;
let idle;

export function begin(rate, report) {
  clearTimeout(idle);
  worker ??= new Worker(workerURL, { type: "module" });
  const current = worker;
  let pending = 0;
  let closed = false;
  let drain;
  let fail;
  let done;
  const failed = new Promise((_, reject) => { fail = reject; });
  // A file decoder can be awaiting data when the worker fails.
  failed.catch(() => {});
  const result = new Promise((resolve) => { done = resolve; });
  function cancel(key = "artworkError") {
    if (closed) return;
    closed = true;
    current.terminate();
    if (current === worker) worker = null;
    fail(new LocalizedError(key));
  }
  current.onmessage = ({ data }) => {
    if (data.error) cancel(data.error);
    else if (data.status) report(data.status);
    else if (data.type === "ready") report("analyzing");
    else if (data.type === "ack") {
      pending--;
      drain?.();
      drain = undefined;
    } else if (data.type === "result") {
      closed = true;
      current.onmessage = current.onerror = null;
      idle = setTimeout(() => {
        current.terminate();
        if (current === worker) worker = null;
      }, 45000);
      done(data);
    }
  };
  current.onerror = () => cancel("engineError");
  current.postMessage({ type: "begin", rate });
  return {
    failed, cancel,
    push(pcm) {
      if (closed) return;
      // Fail explicitly on sustained capture overrun. Never drop PCM or grow indefinitely.
      if (pending >= 192) return cancel("micOverrun");
      pending++;
      current.postMessage({ type: "pcm", buffer: pcm.buffer }, [pcm.buffer]);
    },
    async write(pcm) {
      for (let i = 0; i < pcm.length; i += 65536) {
        if (closed) return failed;
        if (pending >= 4) await Promise.race([new Promise(resolve => { drain = resolve; }), failed]);
        this.push(pcm.slice(i, i + 65536));
      }
    },
    finish() {
      if (!closed) current.postMessage({ type: "finish" });
      return Promise.race([result, failed]);
    },
  };
}
