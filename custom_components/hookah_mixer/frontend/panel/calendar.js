// The diary by date: the sessions of all mixes, month by month.
import { esc } from "./common.js";

const WEEK = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
const dayOf = (ts) => new Date(ts).toLocaleDateString("sv-SE");
const noon = (day) => new Date(`${day}T12:00`);

export const CalendarPart = (Base) => class extends Base {
  // every entry of every mix, the newest first
  _calEntries() {
    const out = [];
    for (const m of this._s.data.mixes || []) for (const e of m.diary || []) if (!Number.isNaN(new Date(e.ts).getTime())) out.push({ m, e, day: dayOf(e.ts) });
    return out.sort((a, b) => (a.e.ts < b.e.ts ? 1 : -1));
  }
  _calMonth() { return this._s.calMonth || this._today().slice(0, 7); }
  _calStep(month, n) {
    const [y, m] = month.split("-").map(Number);
    return new Date(y, m - 1 + n, 1, 12).toLocaleDateString("sv-SE").slice(0, 7);
  }
  // what is set in Home Assistant, otherwise what is usual for the language
  _weekStart() {
    const set = WEEK.indexOf(this._hass?.locale?.first_weekday);
    if (set >= 0) return set;
    try {
      const lang = new Intl.Locale(this._hass?.language || "en"), week = lang.getWeekInfo?.() || lang.weekInfo;
      return (week?.firstDay ?? 1) % 7;
    } catch { return 1; }
  }
  _calDate(day, options) { return noon(day).toLocaleDateString(this._lang === "de" ? "de-DE" : this._hass?.language, options); }
  _calCount(n) { return n === 1 ? this._t.caOne : this._t.caMany.replace("{n}", n); }

  _calAction(a, el) {
    const s = this._s;
    if (a === "calStep") { s.calMonth = this._calStep(this._calMonth(), Number(el.dataset.v)); s.calDay = ""; }
    else if (a === "calGo") { s.calMonth = el.dataset.v; s.calDay = ""; }
    else if (a === "calDay") s.calDay = s.calDay === el.dataset.v ? "" : el.dataset.v;
    s.dDone = "";
    this._render();
  }

  _calGrid(month, counts) {
    const s = this._s, start = this._weekStart(), first = noon(`${month}-01`), lead = (first.getDay() - start + 7) % 7;
    const length = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate(), today = this._today(), cells = Array(lead).fill("");
    for (let d = 1; d <= length; d++) cells.push(`${month}-${String(d).padStart(2, "0")}`);
    while (cells.length % 7) cells.push("");
    const cell = (day) => {
      if (!day) return "<td></td>";
      const n = counts.get(day) || 0, num = Number(day.slice(8)), now = day === today ? 'aria-current="date"' : "";
      if (!n) return `<td><span class="cday" ${now}>${num}</span></td>`;
      const label = `${this._calDate(day, { day: "numeric", month: "long", year: "numeric" })}: ${this._calCount(n)}`;
      return `<td><button class="cday has ${s.calDay === day ? "on" : ""}" ${now} data-a="calDay" data-v="${day}" aria-pressed="${s.calDay === day}" aria-label="${esc(label)}">${num}<i>${n > 1 ? n : ""}</i></button></td>`;
    };
    // the 4th of January 2026 was a Sunday
    const heads = Array.from({ length: 7 }, (_, i) => `2026-01-${String(4 + ((start + i) % 7)).padStart(2, "0")}`);
    const rows = Array.from({ length: cells.length / 7 }, (_, i) => `<tr>${cells.slice(i * 7, i * 7 + 7).map(cell).join("")}</tr>`).join("");
    return `<table class="cal" aria-labelledby="calname"><thead><tr>${heads.map((d) => `<th scope="col" abbr="${esc(this._calDate(d, { weekday: "long" }))}">${esc(this._calDate(d, { weekday: "short" }))}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table>`;
  }

  _calRow({ m, e }) {
    const s = this._s, t = this._t, k = `data-k="${esc(m.key)}"`, ts = `data-ts="${esc(e.ts)}"`, name = this._mixName(m), editing = s.dd[m.key]?.edit === e.ts;
    const known = m.ids.every((id) => this._by[id]);
    const lines = [...this._diaryLines(e), this._bookedText(e.booked), e.box ? t.bxFrom.replace("{b}", e.box) : "", this._suCost(m.key, e.ts), this._gsText([e.guests]), this._guText(e)].filter(Boolean);
    return `<div class="statrow"><span class="n">${known ? `<button class="calmix" data-a="openMix" ${k}>${esc(name)}<ha-icon icon="mdi:chevron-right"></ha-icon></button>` : `<b>${esc(name)}</b><br>`}<span class="muted">${(lines.length ? lines : [t.smBtn]).map(esc).join("<br>")}</span>${this._gsRow(m, e)}</span>
        <button class="btn sec" data-a="diaryEdit" ${k} ${ts} aria-label="${esc(`${t.dEdit}: ${name}`)}" title="${esc(t.dEdit)}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button>
        <button class="btn sec" data-a="diaryDel" ${k} ${ts} aria-label="${esc(`${t.dDel}: ${name}`)}" title="${esc(t.dDel)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button></div>
      ${editing ? `<div class="why" id="dform">${this._diaryForm(m)}</div>` : ""}`;
  }

  _renderCalendar() {
    const s = this._s, t = this._t, all = this._calEntries(), month = this._calMonth(), here = all.filter((x) => x.day.startsWith(month));
    const counts = new Map(), now = this._today().slice(0, 7), last = all.length && all[0].day.slice(0, 7) > now ? all[0].day.slice(0, 7) : now;
    for (const x of here) counts.set(x.day, (counts.get(x.day) || 0) + 1);
    if (s.calDay && !counts.has(s.calDay)) s.calDay = "";
    const older = all.find((x) => x.day < month)?.day.slice(0, 7), newer = all.filter((x) => x.day.slice(0, 7) > month).at(-1)?.day.slice(0, 7);
    const step = (n, icon, label, off) => `<button class="btn sec" data-a="calStep" data-v="${n}" aria-label="${esc(label)}" title="${esc(label)}" ${off ? "disabled" : ""}><ha-icon icon="${icon}"></ha-icon></button>`;
    const go = (to, icon) => (to ? `<button class="btn sec" data-a="calGo" data-v="${to}"><ha-icon icon="${icon}"></ha-icon>${esc(this._calDate(`${to}-01`, { month: "long", year: "numeric" }))}</button>` : "");
    const shown = s.calDay ? here.filter((x) => x.day === s.calDay) : here, days = [...new Set(shown.map((x) => x.day))];
    const list = days.map((day) => `<h3>${esc(this._calDate(day, { weekday: "long", day: "numeric", month: "long" }))}</h3>${shown.filter((x) => x.day === day).map((x) => this._calRow(x)).join("")}`).join("");
    const none = all.length ? `<p class="muted">${esc(t.caNone)}</p><div class="row">${go(older, "mdi:chevron-left")}${go(newer, "mdi:chevron-right")}</div>` : `<p class="muted">${esc(t.caEmpty)}</p>`;
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreDays)}</h1><p class="sub">${esc(t.caIntro)}</p></div>
      <div class="grid"><div><div class="card"><div class="row sp">${step(-1, "mdi:chevron-left", t.caPrev, !older)}<h2 id="calname" aria-live="polite">${esc(this._calDate(`${month}-01`, { month: "long", year: "numeric" }))}</h2>${step(1, "mdi:chevron-right", t.caNext, month >= last)}</div>${this._calGrid(month, counts)}</div></div>
      <div><div class="card" id="callist"><div class="row sp"><h2>${esc(this._calCount(shown.length))}</h2>${s.calDay ? `<button class="btn sec" data-a="calDay" data-v="${s.calDay}">${esc(t.caAll)}</button>` : ""}</div>${s.dDone ? `<div class="okmsg" role="status">${esc(t.dDone)}</div>${this._suLine()}` : ""}${here.length ? list : none}</div></div></div>`;
  }
};
