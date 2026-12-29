// The online demo: asks for the age, loads the engine and shows the real dashboard with made-up data.
import { AGE, REPO, followDark, isAdult, lang, rememberAdult } from "./common.js";
import { startTour } from "./tour.js";

const L = lang(), $ = (id) => document.getElementById(id), A = AGE[L];
const T = {
  de: { intro: "Was rauche ich heute? Mixmaker schlägt dir Mixe aus den Shisha-Tabaken vor, die du zu Hause hast. Hier kannst du ihn mit erfundenen Tabaken ausprobieren, ohne etwas zu installieren.", notes: "Alle Marken, Sorten, Läden und Preise in der Demo sind erfunden. Alles läuft in deinem Browser, nichts wird verschickt. Beim Neuladen beginnt die Demo von vorn.", loading: "Die Demo wird geladen, beim ersten Mal etwa {mb} MB ...", failed: "Die Demo konnte nicht geladen werden. Lade die Seite neu oder nimm einen aktuellen Browser.", other: "English", strip: "Demo mit erfundenen Tabaken. Rauchen schadet der Gesundheit, hier wird nichts verkauft.", light: "Hell", dark: "Dunkel", reset: "Von vorn", project: "Zum Projekt", tour: "Kurzer Rundgang" },
  en: { intro: "What do I smoke today? Mixmaker suggests mixes from the hookah tobacco you have at home. Try it here with invented tobaccos, without installing anything.", notes: "All brands, tobaccos, shops and prices in the demo are made up. Everything runs in your browser and nothing is sent anywhere. Reloading starts the demo anew.", loading: "Loading the demo, about {mb} MB the first time ...", failed: "The demo could not be loaded. Reload the page or use a current browser.", other: "Deutsch", strip: "Demo with invented tobaccos. Smoking harms your health, nothing is sold here.", light: "Light", dark: "Dark", reset: "Start over", project: "About the project", tour: "Short tour" },
}[L];
const MB = "__MB__";
document.documentElement.lang = L;
$("intro").textContent = T.intro; $("question").textContent = A.question; $("yes").textContent = A.yes; $("no").textContent = A.no;
$("stopped").textContent = A.stopped; $("notes").textContent = `${A.harm} ${T.notes}`; $("lang").textContent = T.other;
let touring = new URLSearchParams(location.search).get("tour") === "1", endTour = null;
const otherLang = () => { location.search = `?lang=${L === "de" ? "en" : "de"}${touring ? "&tour=1" : ""}`; };
$("lang").addEventListener("click", otherLang);
$("no").addEventListener("click", () => { $("ask").hidden = true; $("intro").hidden = true; $("stop").hidden = false; });
$("yes").addEventListener("click", () => { rememberAdult(); load(); });

let panel = null, dark = false;
followDark((on) => { dark = on; if (panel) draw(); });

const waiting = new Map(), events = new Map();
let worker = null, next = 1;
function send(msg) {
  return new Promise((ok, fail) => { const id = next++; waiting.set(id, { ok, fail }); worker.postMessage({ call: { ...msg, id } }); });
}
const connection = {
  async subscribeMessage(callback, msg) {
    const id = next;
    events.set(id, callback);
    await send(msg);
    return () => { events.delete(id); };
  },
};

function draw() {
  document.documentElement.classList.toggle("dark", dark);
  panel.hass = {
    language: L, locale: { language: L }, themes: { darkMode: dark }, config: { currency: "EUR" }, panels: {},
    states: { "todo.demo": { entity_id: "todo.demo", state: "0", attributes: { friendly_name: L === "de" ? "Einkaufsliste" : "Shopping list", supported_features: 15 } } },
    connection, callWS: send,
  };
}

// with ?tour=1 it starts by itself, otherwise with the button
function tour(from) {
  endTour?.();
  touring = true;
  endTour = startTour(panel, L, () => { touring = false; endTour = null; from.focus({ preventScroll: true }); });
}

function strip() {
  const box = document.createElement("div"), text = document.createElement("span");
  const button = (label, act) => { const b = document.createElement("button"); b.textContent = label; b.addEventListener("click", () => act(b)); return b; };
  const link = document.createElement("a");
  box.className = "strip"; text.textContent = T.strip;
  link.href = REPO; link.textContent = T.project;
  const start = button(T.tour, tour);
  start.id = "tour";
  box.append(text, start, button(dark ? T.light : T.dark, (b) => { dark = !dark; b.textContent = dark ? T.light : T.dark; draw(); }), button(T.other, otherLang), button(T.reset, () => location.reload()), link);
  return box;
}

// the tour points at the dashboard, so that has to be there first
function whenReady(act) { if (panel._s?.data) act(); else setTimeout(whenReady, 60, act); }

async function show() {
  await Promise.all([import("./icons.js"), import("./app/hookah-mixer-panel.js")]);
  panel = document.createElement("hookah-mixer-panel");
  panel.panel = { config: { static_url: new URL("app", document.baseURI).pathname } };
  draw();
  $("gate").remove();
  $("demo").hidden = false;
  $("demo").append(strip(), panel);
  document.title = "Mixmaker, Demo";
  if (touring) whenReady(() => tour($("tour")));
}

function fail() { $("loading").textContent = T.failed; }

function load() {
  $("ask").hidden = true; $("load").hidden = false;
  $("loading").textContent = T.loading.replace("{mb}", MB);
  worker = new Worker("demo-worker.js", { type: "module" });
  worker.addEventListener("error", fail);
  worker.addEventListener("message", ({ data }) => {
    if (data.step) $("bar").style.width = `${data.step * 100}%`;
    else if (data.ready) show().catch(fail);
    else if (data.failed) { console.error(data.failed); fail(); }
    else if (data.event) events.get(data.event)?.(data.data);
    else if (data.answer) {
      const call = waiting.get(data.answer);
      waiting.delete(data.answer);
      if (data.ok) call?.ok(data.result); else call?.fail({ code: data.code, message: data.message });
    }
  });
  worker.postMessage({ start: { lang: L, offset: -new Date().getTimezoneOffset() } });
}
if (isAdult()) load();
