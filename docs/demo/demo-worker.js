// Runs the Python code of the integration in the browser, next to the page. Only files of this site are loaded.
import { loadPyodide } from "./pyodide/pyodide.mjs";

let demo = null;
const base = new URL("./", import.meta.url).href;

async function start({ lang, offset }) {
  const step = (part) => postMessage({ step: part });
  step(0.1);
  const [py, code] = await Promise.all([
    loadPyodide({ indexURL: `${base}pyodide/` }),
    fetch(`${base}engine.zip`).then((r) => { if (!r.ok) throw new Error(`engine ${r.status}`); return r.arrayBuffer(); }),
  ]);
  step(0.8);
  py.unpackArchive(code, "zip", { extractDir: "/demo" });
  py.runPython("import sys; sys.path.insert(0, '/demo')");
  const { Demo } = py.pyimport("demo_engine");
  demo = Demo((id, event) => postMessage({ event: id, data: JSON.parse(event) }));
  step(0.95);
  await demo.start(lang, offset);
}

const ready = new Promise((ok, fail) => {
  addEventListener("message", ({ data }) => { if (data.start) start(data.start).then(() => { postMessage({ ready: true }); ok(); }).catch((err) => { postMessage({ failed: String(err) }); fail(err); }); });
});
ready.catch(() => {});

// one command after the other, as in Home Assistant's event loop
let queue = ready;
addEventListener("message", ({ data }) => {
  if (!data.call) return;
  queue = queue.then(async () => {
    try { postMessage({ answer: data.call.id, ...JSON.parse(await demo.call(JSON.stringify(data.call))) }); } catch (err) { postMessage({ answer: data.call.id, ok: false, code: "unknown_error", message: String(err).slice(-300) }); }
  });
});
