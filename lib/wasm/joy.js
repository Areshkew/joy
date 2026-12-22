// Runs a wasm32-wasi program of Joy in a browser or in Node. No dependencies.
// The imports follow WASI preview1: github.com/WebAssembly/WASI, branch wasi-0.1, folder preview1.
// The program has standard input, output and error, but no files and no processes.

const WASI = "wasi_snapshot_preview1";
const BADF = 8, INVAL = 28, NOSYS = 52; // errno values

// Thrown by proc_exit to leave the program.
class Exit {
  constructor(code) { this.code = code; }
}

// Turns any accepted source into a compiled module.
async function compile(source) {
  if (source instanceof WebAssembly.Module) return source;
  if (typeof source === "string") source = await fetch(source);
  if (typeof Response === "function" && source instanceof Response) {
    if (!source.ok) throw new Error(`cannot load ${source.url}: HTTP ${source.status}`);
    source = await source.arrayBuffer();
  }
  return WebAssembly.compile(source);
}

// The default output: gives whole lines to `print`. `end` gives the last part without a newline.
function lines(print) {
  const decoder = new TextDecoder();
  let rest = "";
  const write = bytes => {
    const parts = (rest + decoder.decode(bytes, { stream: true })).split("\n");
    rest = parts.pop();
    for (const line of parts) print(line);
  };
  write.end = () => {
    rest += decoder.decode();
    if (rest) print(rest);
    rest = "";
  };
  return write;
}

// The imports of wasi_snapshot_preview1. `host.memory` is set after the module is instantiated.
function wasiImports(host, { args = [], env = {}, stdin = "" }, output) {
  const encoder = new TextEncoder();
  const input = typeof stdin === "string" ? encoder.encode(stdin) : stdin;
  let inputAt = 0;
  const open = new Set([0, 1, 2]);
  const environ = Object.entries(env).map(([name, value]) => `${name}=${value}`);

  // New views on each use: the buffer changes when the memory grows.
  const view = () => new DataView(host.memory.buffer);
  const bytes = (at, length) => new Uint8Array(host.memory.buffer, at >>> 0, length >>> 0);
  const set32 = (at, value) => view().setUint32(at >>> 0, value, true);
  const set64 = (at, value) => view().setBigUint64(at >>> 0, value, true);

  // Writes the pointers and the zero-ended strings of args_get and environ_get.
  const strings = list => (pointers, buffer) => {
    for (const text of list) {
      const data = encoder.encode(text + "\0");
      set32(pointers, buffer);
      bytes(buffer, data.length).set(data);
      pointers += 4;
      buffer += data.length;
    }
    return 0;
  };
  // Writes the count and the total size for args_sizes_get and environ_sizes_get.
  const sizes = list => (count, size) => {
    set32(count, list.length);
    set32(size, list.reduce((sum, text) => sum + encoder.encode(text).length + 1, 0));
    return 0;
  };
  // The (pointer, length) pairs of an iovec array.
  const iovecs = (at, count) => Array.from({ length: count >>> 0 }, (_, i) =>
    [view().getUint32((at >>> 0) + 8 * i, true), view().getUint32((at >>> 0) + 8 * i + 4, true)]);
  // The time of a clock in nanoseconds: 0 is the real time, 1 to 3 count from the start of the page.
  const now = id => id === 0 ? BigInt(Date.now()) * 1000000n : BigInt(Math.round(performance.now() * 1e6));

  return {
    args_get: strings(args),
    args_sizes_get: sizes(args),
    environ_get: strings(environ),
    environ_sizes_get: sizes(environ),

    clock_time_get(id, precision, result) {
      if (id >>> 0 > 3) return INVAL;
      set64(result, now(id));
      return 0;
    },
    clock_res_get(id, result) {
      if (id >>> 0 > 3) return INVAL;
      set64(result, id === 0 ? 1000000n : 1000n);
      return 0;
    },

    // Writes to standard output or standard error.
    fd_write(fd, list, count, written) {
      if (!open.has(fd) || fd === 0) return BADF;
      let total = 0;
      for (const [at, length] of iovecs(list, count)) {
        if (length) output[fd](bytes(at, length).slice());
        total += length;
      }
      set32(written, total);
      return 0;
    },
    // Reads from standard input. A size of 0 means the end of the input.
    fd_read(fd, list, count, read) {
      if (!open.has(fd) || fd !== 0) return BADF;
      let total = 0;
      for (const [at, length] of iovecs(list, count)) {
        const part = input.subarray(inputAt, inputAt + length);
        bytes(at, part.length).set(part);
        inputAt += part.length;
        total += part.length;
      }
      set32(read, total);
      return 0;
    },
    fd_close: fd => open.delete(fd) ? 0 : BADF,
    // Fills an fdstat: file type "unknown", no flags, the right to read or to write.
    fd_fdstat_get(fd, result) {
      if (!open.has(fd)) return BADF;
      bytes(result, 24).fill(0);
      set64(result + 8, fd === 0 ? 2n : 64n);
      return 0;
    },
    fd_fdstat_set_flags: fd => open.has(fd) ? 0 : BADF,
    fd_prestat_get: () => BADF, // there are no folders

    random_get(at, length) {
      const all = bytes(at, length);
      // getRandomValues takes at most 65536 bytes in one call.
      for (let i = 0; i < all.length; i += 65536) crypto.getRandomValues(all.subarray(i, i + 65536));
      return 0;
    },
    sched_yield: () => 0,

    // Waits for the first clock that is due. Other subscriptions get an event with ENOSYS at once.
    poll_oneoff(input, output, count, result) {
      if (!count) return INVAL;
      const start = now(1);
      const subscriptions = Array.from({ length: count >>> 0 }, (_, i) => {
        const at = (input >>> 0) + 48 * i, data = view();
        const userdata = data.getBigUint64(at, true), type = data.getUint8(at + 8);
        if (type !== 0) return { userdata, type, error: NOSYS, wait: 0n };
        const id = data.getUint32(at + 16, true), timeout = data.getBigUint64(at + 24, true);
        const absolute = data.getUint16(at + 40, true) & 1;
        const wait = absolute ? timeout - now(id) : timeout;
        return { userdata, type, error: 0, wait: wait > 0n ? wait : 0n };
      });
      const first = subscriptions.reduce((least, s) => s.wait < least ? s.wait : least, subscriptions[0].wait);
      while (now(1) - start < first) { /* busy wait: a page cannot sleep */ }
      const due = subscriptions.filter(s => s.wait <= first);
      due.forEach((s, i) => {
        const at = (output >>> 0) + 32 * i;
        bytes(at, 32).fill(0);
        set64(at, s.userdata);
        view().setUint16(at + 8, s.error, true);
        view().setUint8(at + 10, s.type);
      });
      set32(result, due.length);
      return 0;
    },

    proc_exit(code) { throw new Exit(code >>> 0); },
  };
}

// Runs the program. Resolves to its exit code. A trap rejects with WebAssembly.RuntimeError.
export async function run(source, options = {}) {
  const module = await compile(source);
  const stdout = options.stdout ?? lines(line => console.log(line));
  const stderr = options.stderr ?? lines(line => console.error(line));
  const host = {};
  const wasi = wasiImports(host, options, { 1: stdout, 2: stderr });
  const imports = { ...options.imports, [WASI]: {} };
  for (const wanted of WebAssembly.Module.imports(module)) {
    if (wanted.module === WASI) imports[WASI][wanted.name] = wasi[wanted.name] ?? (() => NOSYS);
  }
  try {
    const instance = await WebAssembly.instantiate(module, imports);
    host.memory = instance.exports.memory;
    instance.exports._start();
    return 0;
  } catch (error) {
    if (error instanceof Exit) return error.code;
    // Engines report a stack overflow with another error type. It is a trap too.
    if (/call stack|too much recursion/i.test(error?.message)) throw new WebAssembly.RuntimeError(error.message);
    throw error;
  } finally {
    if (!options.stdout) stdout.end();
    if (!options.stderr) stderr.end();
  }
}
