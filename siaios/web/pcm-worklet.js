// Downsamples the mic to 16 kHz mono int16 and posts 80 ms frames (1280 samples).
class PcmCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.step = sampleRate / 16000;
    this.pos = 0;           // fractional read position in the current input block
    this.lp = 0;            // one-pole low-pass state (anti-alias)
    this.alpha = Math.min(1, (2 * Math.PI * 7000) / sampleRate);
    this.frame = new Int16Array(1280);
    this.n = 0;
    this.sum = 0;
  }

  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    const filtered = new Float32Array(ch.length);
    for (let i = 0; i < ch.length; i++) {
      this.lp += this.alpha * (ch[i] - this.lp);
      filtered[i] = this.lp;
    }
    for (; this.pos < ch.length; this.pos += this.step) {
      const s = Math.max(-1, Math.min(1, filtered[Math.floor(this.pos)]));
      this.frame[this.n++] = s * 32767;
      this.sum += s * s;
      if (this.n === this.frame.length) {
        const level = Math.sqrt(this.sum / this.n);
        this.port.postMessage({ pcm: this.frame.buffer, level }, [this.frame.buffer]);
        this.frame = new Int16Array(1280);
        this.n = 0;
        this.sum = 0;
      }
    }
    this.pos -= ch.length;
    return true;
  }
}
registerProcessor("pcm-capture", PcmCapture);
