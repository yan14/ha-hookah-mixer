// Shared by the demo and the page of a shared mix: language, dark mode and the question for the age.
export const lang = () => {
  const asked = new URLSearchParams(location.search).get("lang");
  return (asked === "de" || asked === "en" ? asked : (navigator.language || "en").toLowerCase().startsWith("de") ? "de" : "en");
};
const prefersDark = matchMedia("(prefers-color-scheme: dark)");
export function followDark(changed) {
  const set = () => { document.documentElement.classList.toggle("dark", prefersDark.matches); changed?.(prefersDark.matches); };
  prefersDark.addEventListener("change", set);
  set();
}
// remembered for this tab only, so the two pages do not ask twice
export const isAdult = () => { try { return sessionStorage.getItem("mixmaker_adult") === "1"; } catch (err) { return false; } };
export const rememberAdult = () => { try { sessionStorage.setItem("mixmaker_adult", "1"); } catch (err) { /* then it asks again */ } };

export const AGE = {
  de: { question: "Bist du 18 oder älter?", yes: "Ja", no: "Nein", stopped: "Diese Seite ist nur für Erwachsene.", harm: "Rauchen schadet deiner Gesundheit. Hier wird nichts verkauft und nicht für Tabak geworben." },
  en: { question: "Are you 18 or older?", yes: "Yes", no: "No", stopped: "This page is for adults only.", harm: "Smoking harms your health. Nothing is sold here and tobacco is not advertised." },
};
export const REPO = "https://github.com/yan14/ha-hookah-mixer";
