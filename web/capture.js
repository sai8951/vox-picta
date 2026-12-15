// The audio thread only copies and transfers samples. Analysis runs in art-worker.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Float32Array(8192);
    this.used = 0;
    this.done = false;
    this.port.onmessage = () => {
      this.done = true;
      if (this.used) this.flush();
      this.port.postMessage(null);
    };
  }

  flush() {
    const pcm = this.used === this.block.length ? this.block : this.block.slice(0, this.used);
    this.port.postMessage(pcm, [pcm.buffer]);
    this.block = new Float32Array(8192);
    this.used = 0;
  }

  process([input]) {
    if (this.done) return false;
    if (!input.length) return true;
    for (let i = 0; i < input[0].length; i++) {
      let sum = 0;
      for (const channel of input) sum += channel[i];
      this.block[this.used++] = sum / input.length;
      if (this.used === this.block.length) this.flush();
    }
    return true;
  }
}

registerProcessor("vox-capture", Capture);
