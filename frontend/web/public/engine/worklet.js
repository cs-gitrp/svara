// The audio thread: runs svara.wasm and nothing else. After it has started it makes no objects, waits for nothing and reaches
// for nothing outside. What happened goes out through shared memory, or by message where the browser has none to share.

const FIELDS = 6; // numbers in a note, as in svara_notes_at
const RING = 256; // notes kept for the screen
const STATE = 8;
const SPEAK = 1 / 60; // without shared memory, the state goes out this often (seconds)

class SvaraWorklet extends AudioWorkletProcessor {
  constructor({ processorOptions: { bytes, taals, dials, notes, state } }) {
    super();
    const wasm = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
    this.wasm = wasm;
    wasm.svara_begin(sampleRate);
    this.load(taals);
    for (const [dial, to] of dials) wasm.svara_set(dial, to);
    // the memory is fixed, so these stay good
    const { buffer } = wasm.memory;
    this.left = new Float32Array(buffer, wasm.svara_left_at(), 128);
    this.right = new Float32Array(buffer, wasm.svara_right_at(), 128);
    this.notes = new Float64Array(buffer, wasm.svara_notes_at(), 96 * FIELDS);
    this.state = new Float64Array(buffer, wasm.svara_state_at(), STATE);
    this.shared = notes ? { count: new Int32Array(notes, 0, 2), notes: new Float64Array(notes, 8), state: new Float64Array(state, 8), turn: new Int32Array(state, 0, 2) } : null;
    this.mic = new Float32Array(buffer, wasm.svara_mic_at(), 4096);
    this.open = false;
    this.late = 0;
    this.source = 255;
    this.spoke = 0;
    this.on = true;
    this.port.onmessage = ({ data }) => this.told(data);
    this.port.postMessage({ ready: true });
  }

  load(taals) {
    taals.forEach((bytes, slot) => {
      new Uint8Array(this.wasm.memory.buffer, this.wasm.svara_text_at(), bytes.length).set(bytes);
      const wrong = this.wasm.svara_taal(slot, bytes.length);
      if (wrong) this.port.postMessage({ wrong, slot });
    });
  }

  told(m) {
    if (m.hear !== undefined) this.wasm.svara_hear(m.hear, m.source, m.force);
    else if (m.dial !== undefined) this.wasm.svara_set(m.dial, m.to);
    else if (m.tihai) this.wasm.svara_tihai();
    else if (m.stop) this.wasm.svara_stop();
    else if (m.mic !== undefined) {
      this.open = m.mic;
      this.late = m.late ?? 0;
      this.source = m.source ?? 255;
    } else if (m.taals) this.load(m.taals);
    else if (m.end) this.on = false;
  }

  process(inputs, outputs) {
    const out = outputs[0];
    const n = out[0].length;
    const heard = inputs[0]?.[0];
    if (this.open && heard) {
      this.mic.set(heard);
      this.wasm.svara_listen(currentTime - this.late, heard.length, this.source);
    }
    const count = this.wasm.svara_play(currentTime, n);
    if (n === 128) {
      out[0].set(this.left);
      if (out[1]) out[1].set(this.right);
    } else {
      for (let i = 0; i < n; i++) {
        out[0][i] = this.left[i];
        if (out[1]) out[1][i] = this.right[i];
      }
    }
    this.wasm.svara_state_at();
    const s = this.shared;
    if (s) {
      let at = Atomics.load(s.count, 0);
      for (let i = 0; i < count; i++) {
        const to = ((at + i) % RING) * FIELDS;
        for (let f = 0; f < FIELDS; f++) s.notes[to + f] = this.notes[i * FIELDS + f];
      }
      if (count) Atomics.store(s.count, 0, (at + count) | 0);
      // odd while it is being written: a reader that sees odd, or a change, reads again
      Atomics.add(s.turn, 0, 1);
      s.state.set(this.state);
      s.state[STATE] = currentTime;
      Atomics.add(s.turn, 0, 1);
    } else if (count || currentTime - this.spoke > SPEAK) {
      this.spoke = currentTime;
      this.port.postMessage({ notes: this.notes.slice(0, count * FIELDS), state: this.state.slice(), at: currentTime });
    }
    return this.on;
  }
}

registerProcessor("svara", SvaraWorklet);
