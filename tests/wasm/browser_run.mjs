// Runs a batch of wasm32-wasi programs in headless Chrome through lib/wasm/joy.js.
// Use: node browser_run.mjs <jobs.json> <results folder> [--jobs <n>] [--browser <exe>]
// A page takes the jobs from this server and runs them in Web Workers, which take one job after another.
// A worker is replaced by a new one after 4 jobs, as Chrome has room for 125 memories of programs and
// may keep those of old ones, and after a program that crashes or needs too long. `directory` is ignored.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { readCommand, trapKind, writeResults } from "./node_run.mjs";

const argv = process.argv.slice(2);
const at = argv.indexOf("--browser");
const browser = at >= 0 ? argv.splice(at, 2)[1] : fileURLToPath(new URL(
  "../../../joy-tools/chrome-headless-shell/chrome-headless-shell-win64/chrome-headless-shell.exe", import.meta.url));
const { jobs, folder, count } = readCommand(argv);

const PAGE = `<!doctype html><meta charset="utf-8"><title>jobs</title><script type="module">
// Takes jobs until there are none left.
async function lane() {
  let worker;
  let done = 0;
  for (;;) {
    const answer = await fetch("/job");
    if (answer.status === 204) return;
    worker ??= new Worker("/worker.js", { type: "module" });
    const good = await runJob(worker, await answer.json());
    done += 1;
    if (!good || done === 4) {
      worker.terminate();
      worker = null;
      done = 0;
    }
  }
}

// Runs one job in worker and posts its output and its result. Can the worker take another job?
async function runJob(worker, job) {
  const chunks = { 1: [], 2: [] };
  const result = await new Promise(resolve => {
    const fail = message => resolve({ code: -1, trap: message, timed_out: false });
    let timer;
    worker.onerror = event => fail(event.message || "worker error");
    worker.onmessage = ({ data }) => {
      if (data.started) timer = setTimeout(() => resolve({ code: -1, trap: "", timed_out: true }), job.timeout_ms);
      else if (data.fd) chunks[data.fd].push(data.bytes);
      else { clearTimeout(timer); resolve({ timed_out: false, ...data }); }
    };
    worker.postMessage(job);
  });
  await fetch("/out/" + job.id, { method: "POST", body: new Blob(chunks[1]) });
  await fetch("/err/" + job.id, { method: "POST", body: new Blob(chunks[2]) });
  await fetch("/result/" + job.id, { method: "POST", body: JSON.stringify(result) });
  return !result.trap && !result.timed_out;
}

for (let i = 0; i < ${count}; i++) lane();
</script>`;

const WORKER = `import { run } from "/joy.js";
onmessage = async ({ data: job }) => {
  try {
    const answer = await fetch("/wasm/" + job.id);
    if (!answer.ok) throw new Error("cannot open the module");
    const module = await WebAssembly.compile(await answer.arrayBuffer());
    const stdin = job.stdin ? new Uint8Array(await (await fetch("/stdin/" + job.id)).arrayBuffer()) : "";
    const send = fd => bytes => postMessage({ fd, bytes }, [bytes.buffer]);
    postMessage({ started: true });
    const code = await run(module, { args: job.args, env: job.env, stdin, stdout: send(1), stderr: send(2) });
    postMessage({ code, trap: "" });
  } catch (error) {
    postMessage({ code: -1, trap: error.message });
  }
};
`;

const results = new Array(jobs.length);
let next = 0, left = jobs.length, finished, failed, watchdog;
const done = new Promise((resolve, reject) => { finished = resolve; failed = reject; });
// The browser must give a result now and then; else it has crashed or hangs.
const limit = Math.max(0, ...jobs.map(job => job.timeout_ms)) + 30000;
const alive = () => {
  clearTimeout(watchdog);
  watchdog = setTimeout(() => failed(new Error("the browser gave no result in time")), limit);
};

async function answer(request, response) {
  const send = (type, body) => {
    response.writeHead(200, { "content-type": type, "cache-control": "no-store" });
    response.end(body);
  };
  const [, name, id] = request.url.split("/");
  const job = jobs[id];
  if (request.method === "POST") {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const body = Buffer.concat(chunks);
    if (name === "result") {
      const result = JSON.parse(body);
      if (result.trap) result.trap = trapKind(result.trap);
      results[id] = { code: result.code, trap: result.trap ?? "", timed_out: result.timed_out };
      alive();
      if (--left === 0) finished();
    } else {
      fs.writeFileSync(path.join(folder, `${Number(id)}.${name}`), body);
    }
    send("text/plain", "");
  } else if (name === "") send("text/html; charset=utf-8", PAGE);
  else if (name === "joy.js") send("text/javascript", fs.readFileSync(new URL("../../lib/wasm/joy.js", import.meta.url)));
  else if (name === "worker.js") send("text/javascript", WORKER);
  else if (name === "job" && next < jobs.length) {
    const i = next++;
    const { args, env, stdin, timeout_ms } = jobs[i];
    send("application/json", JSON.stringify({ id: i, args, env, timeout_ms, stdin: Boolean(stdin) }));
  } else if (name === "wasm" && job && fs.existsSync(job.wasm)) send("application/wasm", fs.readFileSync(job.wasm));
  else if (name === "stdin" && job?.stdin) send("application/octet-stream", fs.readFileSync(job.stdin));
  else {
    response.writeHead(name === "job" ? 204 : 404);
    response.end();
  }
}

const server = http.createServer((request, response) => answer(request, response).catch(failed));
let chrome, profile;

// Closes the browser with all its processes, then the server.
async function close() {
  clearTimeout(watchdog);
  if (chrome?.pid && chrome.exitCode === null) {
    const ended = new Promise(resolve => chrome.once("exit", resolve));
    if (process.platform === "win32") spawnSync("taskkill", ["/pid", String(chrome.pid), "/t", "/f"]);
    else process.kill(-chrome.pid, "SIGKILL");
    await ended;
  }
  server.closeAllConnections();
  server.close();
  if (profile) fs.rmSync(profile, { recursive: true, force: true, maxRetries: 20, retryDelay: 100 });
}

try {
  if (jobs.length) {
    await new Promise((resolve, reject) => server.on("error", reject).listen(0, "127.0.0.1", resolve));
    profile = fs.mkdtempSync(path.join(folder, "profile-"));
    chrome = spawn(browser, [`--user-data-dir=${profile}`, "--no-first-run", "--disable-gpu",
      "--disable-background-networking",
      `http://127.0.0.1:${server.address().port}/`], { stdio: "ignore", detached: process.platform !== "win32" });
    chrome.on("error", failed);
    chrome.on("exit", code => failed(new Error(`the browser ended with status ${code}`)));
    for (const signal of ["SIGINT", "SIGTERM"]) process.once(signal, () => failed(new Error(signal)));
    alive();
    await done;
  }
  writeResults(folder, results);
} finally {
  await close();
}
