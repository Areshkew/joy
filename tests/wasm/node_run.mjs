// Runs a batch of wasm32-wasi programs with node:wasi, one child process for each job.
// Use: node node_run.mjs <jobs.json> <results folder> [--jobs <n>]
// The other runners import the shared parts from this file.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

// The common name of a trap, from the message of V8 or of wasmtime.
export function trapKind(message) {
  const kinds = [
    [/unreachable/i, "unreachable"],
    [/(divide|remainder) by zero/i, "divide by zero"],
    // V8 has one message for NaN and for a too large float, so both are "integer overflow".
    [/integer overflow|result unrepresentable|float unrepresentable|invalid conversion to integer/i, "integer overflow"],
    [/table (index|access)|out of bounds table|undefined element|uninitialized element|indirect call|null function|signature mismatch/i, "indirect call"],
    [/out of bounds/i, "out of bounds"],
    [/call stack|too much recursion/i, "stack overflow"],
  ];
  return kinds.find(([pattern]) => pattern.test(message))?.[1] ?? message;
}

// Reads the command line: the jobs, the results folder and the number of jobs at a time.
export function readCommand(argv = process.argv.slice(2)) {
  const at = argv.indexOf("--jobs");
  const count = at < 0 ? os.availableParallelism() : Number(argv.splice(at, 2)[1]);
  if (argv.length !== 2 || !(count >= 1)) {
    console.error("use: <jobs.json> <results folder> [--jobs <n>]");
    process.exit(2);
  }
  const jobs = JSON.parse(fs.readFileSync(argv[0], "utf8"));
  const folder = path.resolve(argv[1]);
  fs.mkdirSync(folder, { recursive: true });
  return { jobs, folder, count: Math.floor(count) };
}

export function writeResults(folder, results) {
  fs.writeFileSync(path.join(folder, "results.json"), JSON.stringify(results, null, 1) + "\n");
}

// Calls `task` for every job, `count` at a time.
export async function pool(jobs, count, task) {
  const results = [];
  let next = 0;
  const worker = async () => {
    while (next < jobs.length) {
      const i = next++;
      results[i] = await task(jobs[i], i);
    }
  };
  await Promise.all(Array.from({ length: Math.min(count, jobs.length) }, worker));
  return results;
}

// Starts a program and kills it at the timeout.
export function start(program, args, stdio, timeout) {
  return new Promise((resolve, reject) => {
    const child = spawn(program, args, { stdio, windowsHide: true });
    const chunks = [];
    child.stdout?.on("data", chunk => chunks.push(chunk));
    let timedOut = false;
    const timer = setTimeout(() => { timedOut = true; child.kill("SIGKILL"); }, timeout);
    child.on("error", reject);
    child.on("close", code => {
      clearTimeout(timer);
      resolve({ code, timedOut, output: Buffer.concat(chunks).toString() });
    });
  });
}

// Node has no fd_readdir on Windows: it gives ENOSYS. Then ours answers, from the folder
// of each file number. `memory` gives the memory of the module.
function addReaddir(imports, directory, memory) {
  const { path_open, fd_close, fd_readdir } = imports;
  const folders = new Map(directory ? [[3, directory]] : []);
  const view = () => new DataView(memory().buffer);
  imports.path_open = (fd, flags, at, length, ...rest) => {
    const name = Buffer.from(memory().buffer, at >>> 0, length >>> 0).toString();
    const error = path_open(fd, flags, at, length, ...rest);
    if (!error && folders.has(fd)) folders.set(view().getUint32(rest.at(-1) >>> 0, true), path.join(folders.get(fd), name));
    return error;
  };
  imports.fd_close = fd => {
    folders.delete(fd);
    return fd_close(fd);
  };
  // Writes dirents (d_next, d_ino, d_namlen, d_type, name), cut at the end of the buffer.
  // A cookie is the number of an entry; d_ino is 0.
  imports.fd_readdir = (fd, buffer, size, cookie, used) => {
    const error = fd_readdir(fd, buffer, size, cookie, used);
    if (error !== 52) return error;
    if (!folders.has(fd)) return 8; // EBADF
    let entries;
    try { entries = fs.readdirSync(folders.get(fd), { withFileTypes: true }); } catch { return 54; } // ENOTDIR
    const all = [[".", 3], ["..", 3], ...entries.map(e => [e.name, e.isDirectory() ? 3 : e.isSymbolicLink() ? 7 : e.isFile() ? 4 : 0])];
    const data = Buffer.concat(all.slice(Number(cookie)).map(([name, type], i) => {
      const entry = Buffer.alloc(24 + Buffer.byteLength(name));
      entry.writeBigUInt64LE(cookie + BigInt(i + 1), 0);
      entry.writeUInt32LE(entry.length - 24, 16);
      entry[20] = type;
      entry.write(name, 24);
      return entry;
    })).subarray(0, size >>> 0);
    new Uint8Array(memory().buffer).set(data, buffer >>> 0);
    view().setUint32(used >>> 0, data.length, true);
    return 0;
  };
}

// In the child process: runs one job and prints its result.
async function runChild(job, out, err) {
  const { WASI } = await import("node:wasi");
  const result = { code: -1, trap: "", timed_out: false };
  try {
    const wasi = new WASI({
      version: "preview1",
      args: job.args ?? [],
      env: job.env ?? {},
      preopens: job.directory ? { ".": job.directory } : {},
      stdin: fs.openSync(job.stdin ?? os.devNull, "r"),
      stdout: fs.openSync(out, "w"),
      stderr: fs.openSync(err, "w"),
      returnOnExit: true,
    });
    const module = await WebAssembly.compile(fs.readFileSync(job.wasm));
    const imports = wasi.getImportObject();
    let instance;
    addReaddir(imports.wasi_snapshot_preview1, job.directory, () => instance.exports.memory);
    instance = await WebAssembly.instantiate(module, imports);
    result.code = wasi.start(instance) >>> 0;
  } catch (error) {
    result.trap = trapKind(error.message);
  }
  fs.writeSync(1, JSON.stringify(result));
}

async function main() {
  const { jobs, folder, count } = readCommand();
  const self = fileURLToPath(import.meta.url);
  const results = await pool(jobs, count, async (job, i) => {
    const out = path.join(folder, `${i}.out`), err = path.join(folder, `${i}.err`);
    fs.writeFileSync(out, "");
    fs.writeFileSync(err, "");
    const child = await start(process.execPath,
      ["--no-warnings", self, "--child", JSON.stringify(job), out, err],
      ["ignore", "pipe", "inherit"], job.timeout_ms);
    if (child.timedOut) return { code: -1, trap: "", timed_out: true };
    if (child.output) return JSON.parse(child.output);
    return { code: -1, trap: `node ended with status ${child.code}`, timed_out: false };
  });
  writeResults(folder, results);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv[2] === "--child") await runChild(JSON.parse(process.argv[3]), process.argv[4], process.argv[5]);
  else await main();
}
