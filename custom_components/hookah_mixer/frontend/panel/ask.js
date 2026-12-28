// "What shall it be?": one tap on a card, or four short questions.
import { esc } from "./common.js";
import { bowlSvg } from "./drawing.js";

const CARDS = { proven: "mdi:star-check-outline", new: "mdi:compass-outline", use_up: "mdi:package-variant", guests: "mdi:account-group-outline" };
const LEAVES = ["virginia", "dark", "honey", "other"];
const STEPS = 4, NOTES = 12;

export const AskPart = (Base) => class extends Base {
  _askNew() { return { step: 0, leaf: [], split: 50, strength: "", ice: "", dirs: [], want: [], no: [], card: "", res: null, miss: "", all: false }; }
  _asking() { return (this._s.ask ||= this._askNew()); }
  _askOwned() { return this._s.data.tobaccos.filter((x) => x.owned); }
  _askAny(q = this._asking()) { return !!(q.leaf.length || q.strength || q.ice || q.dirs.length || q.want.length || q.no.length); }

  // ---- on the start page ----
  _askCards() {
    const s = this._s, t = this._t, state = s.data.cards || {};
    return `<div class="askgrid">${Object.entries(CARDS).map(([id, icon]) => {
      const no = state[id]?.missing, guests = no === "no_guests";
      return `<button class="askcard" ${guests ? 'data-a="moreItem" data-v="guests"' : `data-a="askCard" data-v="${id}"`} ${(no && !guests) || s.askBusy ? "disabled" : ""}><ha-icon icon="${icon}"></ha-icon><b>${esc(t[`ak_${id}`])}</b><small>${esc(no ? t[`akNo_${no}`] : t[`akIs_${id}`])}</small></button>`;
    }).join("")}</div>`;
  }
  _askStart() {
    const t = this._t;
    if (!this._askOwned().length) return "";
    return `<div class="card" id="askcard"><h2>${esc(t.akTap)}</h2>${this._askCards()}
      ${this._askWays()}</div>`;
  }
  _askWays() { const t = this._t; return `<div class="row askgo"><button class="btn big" data-a="askOpen"><ha-icon icon="mdi:comment-question-outline"></ha-icon>${esc(t.akMe)}</button><button class="btn big sec" data-a="swOpen"><ha-icon icon="mdi:gesture-swipe-horizontal"></ha-icon>${esc(t.swTitle)}</button></div>`; }
  // next to a mix: only the way there
  _askLink() { return this._askOwned().length ? `<div class="card"><button class="fold" style="margin:0" data-a="askOpen"><span><b>${esc(this._t.akTitle)}</b><small>${esc(this._t.akLink)}</small></span><ha-icon icon="mdi:chevron-right"></ha-icon></button><button class="fold" data-a="swOpen"><span><b>${esc(this._t.swTitle)}</b><small>${esc(this._t.swLink)}</small></span><ha-icon icon="mdi:chevron-right"></ha-icon></button></div>` : ""; }

  // ---- asking the integration ----
  _askBody(q) {
    const [a, b] = q.leaf;
    return {
      ...(q.card ? { card: q.card } : {
        leaf: b ? { [a]: q.split, [b]: 100 - q.split } : a ? { [a]: 100 } : {},
        strength: q.strength, ice: q.ice, directions: q.dirs, wanted: q.want, unwanted: q.no,
      }),
      without: this._s.today.without, guests: this._here().map((g) => g.id), size: this._s.size,
    };
  }
  async _askGo() {
    const s = this._s, q = this._asking();
    if (s.askBusy) return;
    if (q.card === "guests" && !this._here().length) { q.res = null; q.miss = "who"; this._render(); return; }
    s.askBusy = true; this._render();
    try {
      const r = await this._ws("ask", this._askBody(q));
      q.res = r.mix ? r : null;
      q.miss = r.mix ? "" : r.missing;
      if (r.mix) q.step = STEPS;
    } catch (err) { this._failed(err); }
    s.askBusy = false;
    this._render();
    this.shadowRoot.getElementById("askres")?.scrollIntoView({ block: "nearest" });
  }
  async _askTake() {
    const r = this._asking().res;
    if (r) await this._takeMix(r.mix.ids, r.mix.shares, r.use_up);
  }
  // a mix from here goes to the mixer
  async _takeMix(ids, shares, why = []) {
    const s = this._s;
    Object.assign(s, { locks: null, vd: null, varKey: "", selected: [...ids], shares: [...shares], tab: "mix", matchMsg: "", usedTemplate: "", discAsk: "", sharing: null, swap: null, base: null, why: { key: this._mixKey(ids), list: why } });
    window.scrollTo(0, 0);
    await this._refresh();
    // like every mix the mixer makes it is remembered as a suggestion
    if (!this._mixEntry(s.selected)) await this._saveMix(s.selected, { suggested: true }, s.shares, this._amount());
  }

  _askAction(a, el) {
    const s = this._s, q = this._asking(), v = el.dataset.v;
    const flip = (list, max = 9) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v].slice(-max));
    if (a === "askCard") { s.ask = { ...this._askNew(), card: v }; s.tab = "ask"; window.scrollTo(0, 0); this._askGo(); return; }
    if (a === "askGo") { this._askGo(); return; }
    if (a === "askTake") { this._askTake(); return; }
    if (a === "askOpen") { if (q.card) s.ask = this._askNew(); s.tab = "ask"; window.scrollTo(0, 0); }
    else if (a === "askBack") { s.tab = "mix"; window.scrollTo(0, 0); }
    else if (a === "askReset") { s.ask = this._askNew(); window.scrollTo(0, 0); }
    else if (a === "askStep") { q.step = Number(v); q.miss = ""; }
    else if (a === "askLeaf") { q.leaf = flip(q.leaf, 2); q.split = 50; }
    else if (a === "askStrength") q.strength = q.strength === v ? "" : v;
    else if (a === "askIce") q.ice = q.ice === v ? "" : v;
    else if (a === "askDir") q.dirs = flip(q.dirs, 3);
    else if (a === "askAll") q.all = !q.all;
    // gladly, not, no matter
    else if (a === "askNote") {
      if (q.want.includes(v)) { q.want = q.want.filter((x) => x !== v); q.no = [...q.no, v]; }
      else if (q.no.includes(v)) q.no = q.no.filter((x) => x !== v);
      else q.want = [...q.want, v];
    }
    this._render();
    if (a === "askStep") this.shadowRoot.getElementById("askq")?.focus();
  }
  // the slider between two kinds of leaf moves without rebuilding the page
  _askSlide(el) {
    const q = this._asking();
    q.split = Number(el.value);
    const out = this.shadowRoot.getElementById("asksplit");
    if (out) out.textContent = this._askSplit(q);
    el.style.setProperty("--p", `${this._askFill(q)}%`);
    el.setAttribute("aria-valuetext", this._askSplit(q));
  }

  // ---- the questions ----
  _askFill(q) { return Math.round((q.split - 5) / 0.9); }
  _askLeafText(leaf) { return Object.entries(leaf).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${v} % ${this._t[`base_${k}`]}`).join(", "); }
  _askSplit(q) { return `${q.split} % ${this._t[`base_${q.leaf[0]}`]}, ${100 - q.split} % ${this._t[`base_${q.leaf[1]}`]}`; }
  _askChip(action, v, label, n, on, cls = "", hint = "") {
    return `<button class="chip pick ${on ? "on" : ""} ${cls}" data-a="${action}" data-v="${esc(v)}" ${hint ? `aria-label="${esc(hint)}"` : `aria-pressed="${on}"`}>${esc(label)}${n == null ? "" : ` <small>${n}</small>`}</button>`;
  }
  _askQuestion(q) {
    const s = this._s, t = this._t, own = this._askOwned(), known = own.filter((x) => x.notes.length);
    const count = (f) => own.filter(f).length;
    const blank = (n, text) => (n ? `<p class="muted">${esc(text.replace("{n}", n).replace("{m}", own.length))}</p>` : "");
    if (q.step === 0) {
      const leaves = LEAVES.filter((b) => b === "virginia" || b === "dark" || q.leaf.includes(b) || count((x) => x.base === b));
      return `<h3>${esc(t.akLeaf)}</h3><div class="chips">${leaves.map((b) => this._askChip("askLeaf", b, t[`base_${b}`], count((x) => x.base === b), q.leaf.includes(b))).join("")}</div>
        ${q.leaf.length === 2 ? `<label class="asksplit"><span id="asksplit">${esc(this._askSplit(q))}</span><input type="range" class="slide" id="askleaf" min="5" max="95" step="5" value="${q.split}" style="--c:var(--mx-accent);--p:${this._askFill(q)}%" aria-label="${esc(t.akSplit)}" aria-valuetext="${esc(this._askSplit(q))}"></label>` : `<p class="muted">${esc(t.akLeafTwo)}</p>`}
        ${blank(count((x) => !x.base), t.akNoLeaf)}
        <h3>${esc(t.akStrength)}</h3><div class="chips">${["light", "medium", "strong"].map((v) => this._askChip("askStrength", v, t[`str_${v}`], count((x) => x.strength === v), q.strength === v)).join("")}</div>${blank(count((x) => !x.strength), t.akNoStrength)}`;
    }
    if (q.step === 1) return `<div class="chips">${(s.data.directions || []).map((d) => this._askChip("askDir", d.id, t[`md_${d.id}`], d.want.length ? known.filter((x) => this._wishHits(x.notes, d.want).length).length : null, q.dirs.includes(d.id))).join("")}</div><p class="muted">${esc(t.akDirMax)}</p>`;
    if (q.step === 2) {
      const n = known.filter((x) => this._wishHits(x.notes, ["fam:fresh_cool"]).length).length;
      return `<div class="chips">${["none", "touch", "cold"].map((v) => this._askChip("askIce", v, t[`akIce_${v}`], null, q.ice === v)).join("")}</div><p class="muted">${esc(t.akIceHint.replace("{n}", n))}</p>`;
    }
    const notes = [...new Set(known.flatMap((x) => x.notes))].map((k) => [k, known.filter((x) => this._wishHits(x.notes, [k]).length).length]).sort((a, b) => b[1] - a[1] || this._noteName(a[0]).localeCompare(this._noteName(b[0]), this._lang));
    const shown = notes.filter(([k], i) => q.all || i < NOTES || q.want.includes(k) || q.no.includes(k));
    return `<p class="muted" style="margin-top:0">${esc(t.akNotesHint)}</p><div class="chips">${shown.map(([k, n]) => {
      const yes = q.want.includes(k), no = q.no.includes(k), name = this._noteName(k);
      return this._askChip("askNote", k, no ? t.wishNot.replace("{x}", name) : name, n, yes, no ? "asknot" : "", `${name} (${n}), ${yes ? t.akYes : no ? t.akNot : t.akAny}`);
    }).join("")}</div>${notes.length > NOTES ? `<button class="link" data-a="askAll" aria-expanded="${q.all}">${esc(q.all ? t.clLess : t.akMore.replace("{n}", notes.length))}</button>` : ""}`;
  }
  // the answers so far; a tap leads back to the question
  _askSaid(q) {
    const t = this._t, parts = [
      [0, [q.leaf.length === 2 ? this._askSplit(q) : q.leaf.length ? t[`base_${q.leaf[0]}`] : "", q.strength ? t[`str_${q.strength}`] : ""]],
      [1, q.dirs.map((d) => t[`md_${d}`])],
      [2, [q.ice ? t[`akIce_${q.ice}`] : ""]],
      [3, [...q.want.map((k) => this._noteName(k)), ...q.no.map((k) => t.wishNot.replace("{x}", this._noteName(k)))]],
    ];
    return `<div class="asksaid">${parts.map(([i, list]) => { const said = list.filter(Boolean).join(", "), at = q.step === i; return `<button data-a="askStep" data-v="${i}" class="${at ? "at" : ""}" ${at ? 'aria-current="step"' : ""}><span>${esc(t[`akQ${i}`])}</span><b class="${said ? "" : "none"}">${esc(said || t.akAny)}</b></button>`; }).join("")}</div>`;
  }

  // ---- what came of it ----
  _askCheck(c) {
    const t = this._t, icon = c.ok == null ? "mdi:help-circle-outline" : c.ok ? "mdi:check-circle-outline" : "mdi:close-circle-outline";
    const names = c.ok == null && c.kind !== "ice" && c.kind !== "without" ? "" : c.unknown.map((id) => this._label(id)).join(", ");
    let say = "", more = "";
    if (c.kind === "leaf") {
      say = c.ok == null ? t.akLeafBlank : t.akGotLeaf.replace("{x}", this._askLeafText(c.got));
      if (c.ok != null && this._askLeafText(c.got) !== this._askLeafText(c.goal)) more = t.akWished.replace("{x}", this._askLeafText(c.goal));
    } else if (c.kind === "strength") {
      say = c.ok == null ? t.akStrengthBlank : t.akGotStrength.replace("{x}", t[`str_${c.got}`]);
      if (c.ok === false) more = t.akWished.replace("{x}", t[`str_${c.goal}`]);
    } else if (c.kind === "ice") {
      say = c.got ? t.akGotIce.replace("{n}", c.got) : t.akIce_none;
      if (c.ok === false) more = t.akWished.replace("{x}", t[`akIce_${c.goal}`]);
    } else {
      const name = c.kind === "direction" ? t[`md_${c.goal}`] : this._wishName(c.goal);
      say = c.kind === "without" ? t.wishNot.replace("{x}", name) : name;
      if (c.ok === false) more = c.kind === "wanted" && !this._couldBe([c.goal]) ? t.wantNowhere : t.akMissed;
    }
    if (names) more = [more, t.akBlank.replace("{x}", names)].filter(Boolean).join(" ");
    return `<li class="${c.ok == null ? "" : c.ok ? "yes" : "no"}"><ha-icon icon="${icon}"></ha-icon><span><span class="sr">${esc(c.ok == null ? t.akUnknown : c.ok ? t.akMet : t.akUnmet)}, </span>${esc(say)}${more ? `<small>${esc(more)}</small>` : ""}</span></li>`;
  }
  _askGuests(ids) {
    const t = this._t;
    return this._here().filter((g) => g.likes.length).map((g) => {
      const n = [...new Set(ids.flatMap((id) => this._wishHits(this._by[id].notes, g.likes)))].map((x) => this._noteName(x)).join(", ");
      return n ? `<div class="glad"><ha-icon icon="mdi:emoticon-happy-outline"></ha-icon>${esc(t.wLiked.replace("{x}", g.name).replace("{n}", n))}</div>` : `<div class="warn">${esc(t.guestMiss.replace("{x}", g.name).replace("{n}", g.likes.map((w) => this._wishName(w)).join(", ")))}</div>`;
    }).join("");
  }
  // the bowl with shares and grams
  _mixTable(ids, shares) {
    const colors = this._colors(ids), total = this._amount();
    return `<div class="askmix"><span class="askbowl" aria-hidden="true">${bowlSvg(colors, shares, null, 120)}</span><div>${ids.map((id, i) => `<div class="cl"><i style="background:${colors[i]}"></i><span>${esc(this._label(id))}<small>${esc(this._by[id].notes.map((n) => this._noteName(n)).join(", "))}</small></span><b>${esc(this._num(shares[i], 0))} %<small>${esc(this._num((total * shares[i]) / 100))} ${esc(this._t.g)}</small></b></div>`).join("")}</div></div>`;
  }
  // what counts besides the answers or the swipes
  _alsoLine(wished = true) {
    const s = this._s, t = this._t, w = s.today;
    const also = [...this._here().map((g) => g.name), ...[...w.without, ...(s.data.avoid || [])].map((x) => t.wishNot.replace("{x}", this._wishName(x))), ...(wished ? [...w.wanted.map((x) => this._wishName(x)), ...(w.mood?.words || []).map((x) => this._moodName(x))] : []), ...this._places()];
    return also.length ? `<p class="muted askalso">${esc(t.akAlso.replace("{x}", also.join(", ")))}</p>` : "";
  }
  _askResult(q) {
    const s = this._s, t = this._t, r = q.res;
    if (!r || r.mix.ids.some((id) => !this._by[id])) return "";
    const { ids, shares, score } = r.mix;
    const about = ["proven", "new"].includes(q.card) && r.about.length ? `<p class="askwhy">${esc(t[`akWhy_${q.card}`].replace("{x}", r.about.map((id) => this._label(id)).join(", ")))}</p>` : "";
    const soon = r.use_up.map((x) => `<div>${esc(this._label(x.id))}: ${esc(this._useUpWhy(x.reasons))}</div>`).join("");
    return `<div class="card" id="askres"><div class="row sp"><h2>${esc(q.card ? t[`ak_${q.card}`] : t.akRes)}</h2><span class="score ${this._scoreCls(score)}">${esc(this._num(score))}</span></div>
      ${this._mixTable(ids, shares)}
      ${r.weak ? `<div class="warn">${esc(t.akWeak)}</div>` : ""}${ids.length < s.size ? `<p class="muted">${esc(t.akFewer.replace("{n}", ids.length))}</p>` : ""}${about}${soon ? `<div class="why">${soon}</div>` : ""}
      ${r.checks.length ? `<ul class="askchecks">${r.checks.map((c) => this._askCheck(c)).join("")}</ul>` : ""}${this._askGuests(ids)}
      <div class="row" style="margin-top:16px"><button class="btn" data-a="askTake"><ha-icon icon="mdi:tune-variant"></ha-icon>${esc(t.akOpen)}</button>
        <button class="btn sec" data-a="askGo" ${s.askBusy ? "disabled" : ""}><ha-icon icon="mdi:refresh"></ha-icon>${esc(t.akOther)}</button>
        <button class="btn sec" data-a="askReset"><ha-icon icon="mdi:restart"></ha-icon>${esc(t.akReset)}</button></div></div>`;
  }

  _renderAsk() {
    const s = this._s, t = this._t, q = this._asking(), busy = s.askBusy ? "disabled" : "";
    const back = `<button class="btn sec back" data-a="askBack"><ha-icon icon="mdi:chevron-left"></ha-icon>${esc(t.tabMix)}</button>`;
    const size = `<label class="muted">${esc(t.matchSize)} <select id="size">${this._sizes()}</select></label>`;
    const miss = q.miss && q.miss !== "who" ? `<div class="warn" role="status">${esc(t[`akNo_${q.miss}`] || t.akNo_nothing_fits)}</div>` : "";
    const who = (s.data.guests || []).length ? `<div class="chips">${s.data.guests.map((g) => { const on = s.today.guests.includes(g.id); return `<button class="chip pick ${on ? "on" : ""}" data-a="guestHere" data-id="${esc(g.id)}" aria-pressed="${on}">${esc(g.name)}</button>`; }).join("")}</div>` : "";
    let main;
    if (q.card) main = q.card === "guests" ? `<div class="card"><h2>${esc(t.wishWho)}</h2>${who}<div class="row" style="margin-top:14px"><button class="btn" data-a="askGo" ${busy || (this._here().length ? "" : "disabled")}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(t.matchBtn)}</button>${size}</div></div>` : "";
    else {
      const at = q.step < STEPS, last = q.step === STEPS - 1, answered = [q.leaf.length || q.strength, q.dirs.length, q.ice, q.want.length || q.no.length][q.step];
      main = `<div class="card">${this._askSaid(q)}
        ${at ? `<div class="askq"><h2 id="askq" tabindex="-1">${esc(t[`akAsk${q.step}`])}</h2><span class="muted askof">${esc(t.akOf.replace("{n}", q.step + 1).replace("{m}", STEPS))}</span></div>${this._askQuestion(q)}` : ""}
        <div class="row" style="margin-top:16px">${at && !last ? `<button class="btn" data-a="askStep" data-v="${q.step + 1}">${esc(answered ? t.akNext : t.akSkip)}<ha-icon icon="mdi:chevron-right"></ha-icon></button>` : ""}
          <button class="btn ${at && !last ? "sec" : ""}" data-a="askGo" ${busy}><ha-icon icon="mdi:shuffle-variant"></ha-icon>${esc(q.res ? t.akAgain : last || !at || this._askAny(q) ? t.matchBtn : t.akNow)}</button>${size}</div></div>`;
    }
    return `${back}<div class="ptitle"><h1>${esc(t.akTitle)}</h1><p class="sub">${esc(this._aiOn() && !q.card ? t.aiSub : t.akIntro)}</p></div>
      ${q.card && !q.res && !q.miss ? `<p class="muted">…</p>` : ""}${q.card ? "" : this._aiAskCard()}${main}${miss}${this._askResult(q)}
      ${this._alsoLine(false)}${q.card ? `<div class="card" style="margin-top:14px"><h2>${esc(t.akElse)}</h2>${this._askCards()}<button class="btn sec askgo" data-a="askReset"><ha-icon icon="mdi:comment-question-outline"></ha-icon>${esc(t.akMe)}</button></div>` : ""}`;
  }
};
