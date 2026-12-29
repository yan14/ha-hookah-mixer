// The ways to a mix besides "Mix and match": one line each says when to use it. The one used last on this device comes first.
import { esc } from "./common.js";

// open: shown right here; go: leads to a page of its own
const WAYS = {
  tap: { icon: "mdi:cards-outline", title: "akTap", open: true },
  ask: { icon: "mdi:comment-question-outline", title: "akMe", go: 'data-a="askOpen"' },
  swipe: { icon: "mdi:gesture-swipe-horizontal", title: "swTitle", go: 'data-a="swOpen"' },
  mood: { icon: "mdi:emoticon-outline", title: "mdTitle", open: true },
  pick: { icon: "mdi:format-list-bulleted", title: "pickList", open: true },
  evening: { icon: "mdi:glass-cocktail", title: "moreEvening", go: 'data-a="moreItem" data-v="evening"' },
};
const STORE = "hookah_mixer_way";
// what somebody has to do for a way to count as used
const USED = { askCard: "tap", askOpen: "ask", swOpen: "swipe", moodGo: "mood", classicGo: "mood", add: "pick" };

export const WaysPart = (Base) => class extends Base {
  _wayLast() { try { const v = localStorage.getItem(STORE); return WAYS[v] ? v : ""; } catch { return ""; } }
  _wayUsed(action, el) {
    const way = action === "moreItem" ? (el.dataset.v === "evening" && this._s.tab === "mix" ? "evening" : "") : USED[action];
    if (!way || this._s.tab !== "mix" || (way === "pick" && this._s.selected.length)) return;
    try { localStorage.setItem(STORE, way); } catch { /* storage is optional */ }
    this._s.wayOpen = undefined; // next time the page starts with it
  }
  _wayAction(a, el) {
    const s = this._s;
    if (a === "waysToggle") s.waysOpen = !s.waysOpen;
    else s[s.selected.length ? "wayMix" : "wayOpen"] = this._wayNow() === el.dataset.v ? "" : el.dataset.v;
    this._render();
  }
  // which one is open; with a mix none is, before the first use the cards are
  _wayNow() {
    const s = this._s, last = this._wayLast();
    if (s.selected.length) return s.wayMix || "";
    return s.wayOpen ?? (last ? (WAYS[last].open ? last : "") : "tap");
  }
  _wayRows(names, body) {
    const t = this._t, now = this._wayNow(), last = this._wayLast(), mood = this._s.today.mood;
    return [...names].sort((a, b) => (b === last) - (a === last)).map((name) => {
      const w = WAYS[name], on = name === now, say = name === "mood" && mood ? mood.words.map((x) => this._moodName(x)).join(", ") : t[`way_${name}`];
      return `<button class="fold" ${w.go || `data-a="wayOpen" data-v="${name}" aria-expanded="${on}"`}><ha-icon icon="${w.icon}"></ha-icon><span><b>${esc(t[w.title])}</b><small>${esc(say)}</small></span><ha-icon icon="${w.go ? "mdi:chevron-right" : on ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>${on ? `<div class="waybody" id="way-${name}">${body[name]()}</div>` : ""}`;
    }).join("");
  }
  // on the start page
  _waysCard(list) {
    const names = this._askOwned().length ? Object.keys(WAYS) : ["pick"];
    return `<div class="card ways" id="ways"><h2>${esc(this._t.wayTitle)}</h2>${this._wayRows(names, { tap: () => this._askCards(), mood: () => this._moodBody(), pick: () => list })}</div>`;
  }
  // next to a mix they share one entry
  _waysFold() {
    const s = this._s, t = this._t, mood = s.today.mood;
    if (!this._askOwned().length) return "";
    return `<div class="card ways" id="ways"><button class="fold" data-a="waysToggle" aria-expanded="${!!s.waysOpen}"><span><b>${esc(t.wayOther)}</b><small>${esc(mood ? `${t.mdTitle} ${mood.words.map((x) => this._moodName(x)).join(", ")}` : t.wayOtherWhat)}</small></span><ha-icon icon="${s.waysOpen ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon></button>
      ${s.waysOpen ? this._wayRows(["tap", "ask", "swipe", "mood", "evening"], { tap: () => this._askCards(), mood: () => this._moodBody() }) : ""}</div>`;
  }
};
