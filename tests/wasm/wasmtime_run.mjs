// Runs a batch of wasm32-wasi programs with wasmtime, one process for each job.
// Use: node wasmtime_run.mjs <jobs.json> <results folder> [--jobs <n>]
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { pool, readCommand, start, trapKind, writeResults } from "./node_run.mjs";

const wasmtime = fileURLToPath(new URL(
  "../../../joy-tools/wasmtime/wasmtime-v52.0.0-x86_64-windows/wasmtime.exe", import.meta.url));

// Cuts wasmtime's own report off the end of standard error and gives the trap it names.
function takeReport(file) {
  const all = fs.readFileSync(file);
  const at = Math.max(...["run main module `", "compile: ", "open wasm module "]
    .map(what => all.lastIndexOf("Error: failed to " + what)));
  if (at < 0 || !all.includes("\n\nCaused by:", at)) return null;
  fs.writeFileSync(file, all.subarray(0, at));
  const report = all.subarray(at).toString().trim();
  const trap = report.match(/wasm trap: (.*)/)?.[1];
  // Without a trap (a load or link error), the last cause is the message.
  return trapKind(trap ?? report.split("\n").at(-1).replace(/^\s*(\d+: )?/, ""));
}

const { jobs, folder, count } = readCommand();
const results = await pool(jobs, count, async (job, i) => {
  const out = path.join(folder, `${i}.out`), err = path.join(folder, `${i}.err`);
  const fds = [fs.openSync(job.stdin ?? os.devNull, "r"), fs.openSync(out, "w"), fs.openSync(err, "w")];
  const [program = "prog", ...rest] = job.args ?? [];
  // A program runs for a few milliseconds: to optimize it, on many threads, costs more than its run.
  const args = ["run", "-C", "cache=n", "-C", "parallel-compilation=n", "-O", "opt-level=0", "--argv0", program];
  if (job.directory) args.push("--dir", `${job.directory}::.`);
  for (const [name, value] of Object.entries(job.env ?? {})) args.push("--env", `${name}=${value}`);
  const child = await start(wasmtime, [...args, job.wasm, ...rest], fds, job.timeout_ms);
  fds.forEach(fd => fs.closeSync(fd));
  if (child.timedOut) return { code: -1, trap: "", timed_out: true };
  const trap = child.code === 0 ? null : takeReport(err);
  if (trap !== null) return { code: -1, trap, timed_out: false };
  return { code: child.code ?? -1, trap: "", timed_out: false };
});
writeResults(folder, results);
