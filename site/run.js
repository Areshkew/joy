// The form "Try it" of an example: runs the program, built for WebAssembly, with the input of the
// form. It runs in a worker, so that a program that takes too long can be stopped.
import { run } from "./joy.js";

const LIMIT_MS = 10000;

if (typeof document === "undefined") {
  onmessage = async ({ data }) => {
    const writer = () => {
      const decoder = new TextDecoder();
      return bytes => postMessage(decoder.decode(bytes, { stream: true }));
    };
    let end = "";
    try {
      const code = await run(data.program, { args: data.args, stdin: data.input, stdout: writer(), stderr: writer() });
      if (code) end = `(exit code ${code})\n`;
    } catch (error) {
      end = `(${error.message})\n`;
    }
    postMessage(end);
    postMessage(null);
  };
} else {
  for (const form of document.querySelectorAll("form.run")) {
    const screen = form.querySelector("pre");
    const button = form.querySelector("button");
    const { input, words } = form.elements;
    form.hidden = false;
    form.addEventListener("submit", event => {
      event.preventDefault();
      screen.textContent = "";
      screen.hidden = false;
      button.disabled = true;
      const worker = new Worker(import.meta.url, { type: "module" });
      const stop = text => {
        clearTimeout(timer);
        worker.terminate();
        screen.append(text);
        button.disabled = false;
      };
      const timer = setTimeout(stop, LIMIT_MS, `(stopped after ${LIMIT_MS / 1000} seconds)\n`);
      worker.onmessage = ({ data }) => data === null ? stop("") : screen.append(data);
      worker.onerror = () => stop("(the program could not be loaded)\n");
      worker.postMessage({
        program: new URL(`${form.dataset.program}.wasm`, location.href).href,
        args: [form.dataset.program, ...(words ? words.value.split(/\s+/).filter(Boolean) : [])],
        input: input ? input.value : "",
      });
    });
  }
}
