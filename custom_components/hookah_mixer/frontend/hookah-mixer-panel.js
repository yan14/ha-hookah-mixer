// Dashboard of Mixmaker: a sidebar panel for Home Assistant, without a build step.
// This file holds the frame: data, clicks, drawing, the Back button. Every page is a part in panel/ that adds its
// methods to the panel; Home Assistant serves all files under an address with the version, so an update never mixes
// old and new parts.
import { ICON, attrEsc, esc } from "./panel/common.js";
import { FAMILY_COLOR, FAMILY_HUE, NOTE_COLOR, NO_COLOR, luminance, mixHex } from "./panel/drawing.js";
import { dropShare, rebalanceShares, sessionGrams } from "./panel/numbers.js";
import { CSS } from "./panel/style.js";
import { TEXT } from "./panel/texts.js";
import { WordsPart } from "./panel/words.js";
import { AskPart } from "./panel/ask.js";
import { BarcodesPart } from "./panel/barcodes.js";
import { BatchPart } from "./panel/batch.js";
import { BoxesPart } from "./panel/boxes.js";
import { CalendarPart } from "./panel/calendar.js";
import { AnswersPart } from "./panel/answers.js";
import { GuessPart } from "./panel/guess.js";
import { ComparePart } from "./panel/compare.js";
import { CarePart } from "./panel/care.js";
import { DiaryPart } from "./panel/diary.js";
import { EditorPart } from "./panel/editor.js";
import { EveningPart } from "./panel/evening.js";
import { FindPart } from "./panel/find.js";
import { HomePart } from "./panel/home.js";
import { HeadsPart } from "./panel/heads.js";
import { ImportPagePart } from "./panel/import-page.js";
import { LabelsPart } from "./panel/labels.js";
import { LearnPart } from "./panel/learn.js";
import { LimitPart } from "./panel/limit.js";
import { MenuPart } from "./panel/menu.js";
import { MixerPart } from "./panel/mixer.js";
import { MixesPart } from "./panel/mixes.js";
import { MoodPart } from "./panel/mood.js";
import { MorePart } from "./panel/more.js";
import { OpinionsPart } from "./panel/opinions.js";
import { OutlookPart } from "./panel/outlook.js";
import { OwnPacksPart } from "./panel/own-packs.js";
import { PacksPart } from "./panel/packs.js";
import { PickerPart } from "./panel/picker.js";
import { PrintPart } from "./panel/print.js";
import { ReadyPart } from "./panel/ready.js";
import { ScannerPart } from "./panel/scanner.js";
import { SuppliesPart } from "./panel/supplies.js";
import { SharePart } from "./panel/share.js";
import { ShelfPart } from "./panel/shelf.js";
import { ShoppingPart } from "./panel/shopping.js";
import { StatisticsPart } from "./panel/statistics.js";
import { StockPart } from "./panel/stock.js";
import { TemplatesPart } from "./panel/templates.js";
import { SwipePart } from "./panel/swipe.js";
import { TinsPart } from "./panel/tins.js";
import { TipsPart } from "./panel/tips.js";
import { TidyPart } from "./panel/tidy.js";
import { TimerPart } from "./panel/timer.js";
import { TuningPart } from "./panel/tuning.js";
import { WaysPart } from "./panel/ways.js";
import { VisitPart } from "./panel/visit.js";
import { FRUIT, WishesPart } from "./panel/wishes.js";

const PARTS = [MixerPart, AnswersPart, GuessPart, ComparePart, TuningPart, TidyPart, VisitPart, LimitPart, CarePart, SuppliesPart, TipsPart, PrintPart, LabelsPart, MenuPart, ReadyPart, BatchPart, LearnPart, HeadsPart, WishesPart, MoodPart, WaysPart, AskPart, SwipePart, WordsPart, MixesPart, DiaryPart, ShelfPart, EditorPart, OpinionsPart, PacksPart, OwnPacksPart, PickerPart, ImportPagePart, BarcodesPart, ScannerPart, SharePart, StockPart, StatisticsPart, ShoppingPart, TemplatesPart, TimerPart, EveningPart, OutlookPart, HomePart, BoxesPart, TinsPart, CalendarPart, FindPart, MorePart];
const Parts = PARTS.reduce((base, part) => part(base), HTMLElement);

class HookahMixerPanel extends Parts {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._s = {
      tab: "mix", data: null, error: false, selected: [], sugg: [], mix: null, total: 20, rounds: [{ headId: null, count: 1, g: 20 }], headsEdit: false, headDraft: null, statsRange: "all", stats: null, hist: null, today: this._loadToday(), gd: null, gMsg: "", vd: null, varKey: "", cmp: "", sharing: null, shText: "", shPrev: null, shMsg: "", subs: {}, mixTob: [], dOpen: {}, dd: {}, shares: null, grams: null,
      onlyShelf: true, size: 3, template: "", usedTemplate: "", editing: null, matchMsg: "", useUp: this._kept("useup"), useRest: this._kept("userest"), optsOpen: this._kept("opts", null), dMore: {}, smoked: "", imp: null, short: [], f: this._loadFilters(),
    };
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("input", (e) => this._onInput(e));
    this.shadowRoot.addEventListener("change", (e) => {
      // leaving a field must not rebuild the page before the next field or button got the tap
      e.target.kept = e.target.value;
      this._hold = true;
      try { this._onChange(e); } finally { this._hold = false; }
    });
    this.shadowRoot.addEventListener("mousedown", () => { this._downUntil = Date.now() + 500; });
    // the whole value is marked (after Tab): the next digit replaces it, also when the page was drawn anew meanwhile
    this.shadowRoot.addEventListener("select", (e) => { this._marked = e.target; });
    this.shadowRoot.addEventListener("focusin", (e) => { this._marked = this._tabbed ? e.target : null; });
    for (const kind of ["keydown", "mousedown", "input"]) this.shadowRoot.addEventListener(kind, (e) => { this._tabbed = e.key === "Tab"; if (!this._tabbed) this._marked = null; });
    for (const [kind, f] of [["pointerdown", "_swDown"], ["pointermove", "_swMove"], ["pointerup", "_swUp"]]) this.shadowRoot.addEventListener(kind, (e) => this[f](e));
    this.shadowRoot.addEventListener("pointercancel", (e) => this._swUp(e, true));
    this.shadowRoot.addEventListener("mouseup", () => { this._downUntil = 0; });
    this.shadowRoot.addEventListener("keydown", (e) => {
      const el = e.target;
      if (e.key === "Enter" && el.id === "odname") { this.shadowRoot.querySelector("[data-a=odSave]")?.click(); return; }
      if (e.key === "Enter" && el.id === "mood") { this._moodGo(); return; }
      if (e.key === "Enter" && el.id === "fiq") { this.shadowRoot.querySelector(".mgroup .mrow[data-a]")?.click(); return; }
      if (this._swKey(e)) return;
      if ((e.key !== "Enter" && e.key !== " ") || !el.matches?.("[data-a][role=button]")) return;
      e.preventDefault();
      el.click();
    });
  }

  set hass(hass) {
    const first = !this._hass, dark = !!hass?.themes?.darkMode;
    this._hass = hass;
    if (dark !== this._dark) {
      this._dark = dark;
      this.classList.toggle("dark", dark);
      if (!first && this._s.data && !this._busyEditing()) this._render(); // some colours are brighter on dark
    }
    if (first) this._load();
    this._subscribe();
  }

  // the font comes with the integration; a font can only be registered on the page, not inside the component
  get _static() { return this._base || new URL("/hookah_mixer_static", location.origin).href; }
  set panel(panel) {
    const base = panel?.config?.static_url;
    if (base) this._base = new URL(base, document.baseURI).href.replace(/\/$/, "");
    if (!base || document.getElementById("mixmaker-font")) return;
    const style = document.createElement("style");
    style.id = "mixmaker-font";
    const face = (file, range) => `@font-face{font-family:"Outfit";font-weight:100 900;font-display:swap;src:url("${encodeURI(base)}/${file}") format("woff2");unicode-range:${range}}`;
    style.textContent = face("outfit-latin.woff2", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
      + face("outfit-latin-ext.woff2", "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1E00-1E9F,U+1EF2-1EFF,U+20A0-20AB,U+20AD-20C0");
    document.head.append(style);
  }

  // Home Assistant sets `narrow` on small screens: then the panel has to bring its own menu button
  set narrow(value) {
    const narrow = !!value;
    if (narrow === this._narrow) return;
    this._narrow = narrow;
    if (this.shadowRoot.querySelector(".wrap")) this._render();
  }
  get narrow() { return !!this._narrow; }

  // Like Larder: the page itself scrolls, the minimum height is the space Home Assistant leaves below our top
  // edge, so the bottom bar sits at the screen edge on a short page and sticks there on a long one.
  _fitHeight() {
    const top = this.getBoundingClientRect().top + (window.scrollY || 0);
    if (top >= 0) this._top = top;
    const viewport = window.innerHeight || document.documentElement.clientHeight || 0;
    if (viewport) this.style.minHeight = `${Math.max(240, Math.floor(viewport - (this._top || 0)))}px`;
  }

  // ---- reload when the stock in Larder changed (not while you are typing or editing) ----
  _subscribe() {
    if (this._unsub || !this.isConnected || !this._hass?.connection) return;
    this._unsub = this._hass.connection.subscribeMessage(() => this._stockChanged(), { type: "hookah_mixer/subscribe" });
    this._unsub.catch(() => {});
    this._unsubTm = this._hass.connection.subscribeMessage(() => this._timerLoad(), { type: "hookah_mixer/timer_subscribe" });
    this._unsubTm.catch(() => {});
    this._unsubTag = this._hass.connection.subscribeMessage((d) => this._tagScanned(d), { type: "hookah_mixer/box_subscribe" });
    this._unsubTag.catch(() => {});
  }

  _busyEditing() {
    const s = this._s, el = this.shadowRoot.activeElement;
    return !!(s.drag || this._swDrag || this._swFly || s.editing || s.imp || s.headDraft || s.taking || s.bxEdit || s.bxBusy || (el && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)));
  }

  _stockChanged() {
    clearTimeout(this._liveTimer);
    this._liveTimer = setTimeout(() => {
      if (!this.isConnected) return;
      if (this._busyEditing()) this._stockChanged(); else this._load();
    }, this._busyEditing() ? 3000 : 200);
  }

  connectedCallback() {
    this._subscribe();
    this._fitHeight();
    if (window.requestAnimationFrame) window.requestAnimationFrame(() => this._fitHeight());
    setTimeout(() => this.isConnected && this._fitHeight(), 400);
    this._onResize = () => { this._fitHeight(); this._fitTiles(); };
    window.addEventListener("resize", this._onResize);
    this._onScroll = () => this.classList.toggle("moved", window.scrollY > 8);
    window.addEventListener("scroll", this._onScroll, { passive: true });
    window.addEventListener("orientationchange", this._onResize);
    this._onPop = (e) => this._popped(e.state);
    window.addEventListener("popstate", this._onPop);
  }

  disconnectedCallback() {
    clearTimeout(this._liveTimer);
    this._scanStop?.();
    this._mnClose(false);
    this._unsub?.then((off) => off()).catch(() => {});
    this._unsub = null;
    this._unsubTm?.then((off) => off()).catch(() => {});
    this._unsubTag?.then((off) => off()).catch(() => {});
    clearInterval(this._tmTimer); this._tmTimer = null;
    window.removeEventListener("resize", this._onResize);
    window.removeEventListener("scroll", this._onScroll);
    window.removeEventListener("orientationchange", this._onResize);
    window.removeEventListener("popstate", this._onPop);
    this._views = null; this._skipPop = 0;
  }

  _toggleMenu() {
    this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
  }

  // with own packs some sentences about Larder read differently: "own_x" then takes the place of "x"
  get _t() {
    const lang = this._lang;
    if (!this._s.data?.larder.own) return TEXT[lang];
    return (this._ownText ||= {})[lang] ||= { ...TEXT[lang], ...Object.fromEntries(Object.entries(TEXT[lang]).filter(([k]) => k.startsWith("own_")).map(([k, v]) => [k.slice(4), v])) };
  }
  get _lang() { return (this._hass?.language || "en").startsWith("de") ? "de" : "en"; }

  async _ws(type, extra = {}) { return this._hass.callWS({ type: `hookah_mixer/${type}`, ...extra }); }

  // the card for dashboards opens its mix here: ?mix=id,id&shares=60,40, and a message on the phone the timer
  _fromLink() {
    const p = new URLSearchParams(location.search), ids = (p.get("mix") || "").split(",").filter(Boolean), s = this._s;
    if (p.get("page") === "timer") {
      history.replaceState(history.state, "", location.pathname);
      s.tmMix = ""; s.tmAgain = null; s.tmTip = false;
      s.tab = "timer"; this._timerLoad(); this._timerChoices();
      return;
    }
    if (p.get("page") === "boxes") { // the message after a scan
      const id = p.get("box") || "";
      history.replaceState(history.state, "", location.pathname);
      s.tab = "boxes"; this._fromScan = id;
      return;
    }
    // opened right after a tag was scanned
    if (!this._scanLooked && s.data.scan && !p.has("mix")) this._fromScan = s.data.scan;
    this._scanLooked = true;
    if (this._linked || !p.has("mix")) return;
    this._linked = true;
    history.replaceState(history.state, "", location.pathname);
    if (ids.length < 2 || ids.length > 6 || new Set(ids).size !== ids.length || !ids.every((id) => this._by[id])) return;
    const shares = (p.get("shares") || "").split(",").map(Number);
    s.selected = ids; s.tab = "mix";
    s.shares = shares.length === ids.length && shares.every((x) => x >= 0 && x <= 100) && Math.abs(shares.reduce((a, b) => a + b, 0) - 100) < 1 ? shares : null;
  }

  async _load() {
    try {
      const d = await this._ws("state");
      this._s.data = d;
      this._s.error = false;
      this._by = Object.fromEntries(d.tobaccos.map((t) => [t.id, t]));
      this._note = Object.fromEntries(d.notes.map((n) => [n.key, n]));
      this._fromLink();
      this._s.selected = this._s.selected.filter((id) => this._by[id]);
      if (this._s.ev) this._s.ev.bowls = this._s.ev.bowls.filter((b) => b.ids.every((id) => this._by[id]));
      this._initHeads();
      this._restoreCurrent();
      this._fixRounds();
      this._syncTotal();
      if (d.timer.session && !this._s.tm) this._timerLoad();
    } catch {
      this._s.error = true;
    }
    await this._refresh(false);
    this._render();
    this._mnMaybe();
    if (this._fromScan) { const id = this._fromScan; this._fromScan = ""; this._boxOpen(id); }
  }

  async _refresh(render = true) {
    const s = this._s, turn = this._turn = (this._turn || 0) + 1;
    const late = () => turn !== this._turn; // something else was chosen meanwhile: that answer counts
    s.sugg = []; s.mix = null; s.grams = null;
    if (s.selected.length) {
      try {
        const r = await this._ws("suggest", { selected: s.selected, only_shelf: s.onlyShelf, ...this._wishes(), limit: 50 });
        if (late()) return;
        s.sugg = r.suggestions; s.mix = r.mix;
        if (s.mix && (!s.shares || s.shares.length !== s.selected.length)) s.shares = [...s.mix.shares];
      } catch { if (late()) return; s.error = true; }
    }
    if (s.selected.length >= 2) {
      try {
        const g = await this._ws("grams", {
          ids: s.selected, total_g: sessionGrams(s.rounds),
          ...(s.shares && s.shares.length === s.selected.length ? { shares: s.shares } : {}),
        });
        if (late()) return;
        s.grams = g.grams;
        s.short = g.short || []; s.taste = g.taste || "";
      } catch { if (late()) return; s.grams = null; s.short = []; }
    }
    if (render) this._render();
  }

  _label(id) { const t = this._by[id]; return t ? `${t.brand ? t.brand + " " : ""}${t.name}` : id; }
  _noteName(k) { return this._note?.[k]?.[this._lang] || k; }
  _noteColor(n) { return NOTE_COLOR[n] || FAMILY_COLOR[this._note?.[n]?.family] || NO_COLOR; }
  // the colour of a tobacco; on a dark background the dark ones get brighter
  _color(id) {
    const x = this._by[id], note = x?.notes.find((n) => this._note?.[n]?.family !== "fresh_cool") || x?.notes[0];
    const hex = (note && (NOTE_COLOR[note] || FAMILY_COLOR[this._note?.[note]?.family])) || NO_COLOR;
    return this._dark && luminance(hex) < 0.13 ? mixHex(hex, "#ffffff", 0.3) : hex;
  }
  // the colours of a mix: two tobaccos of the same colour are told apart by brightness
  _colors(ids) {
    const used = new Map();
    return ids.map((id) => {
      const c = this._color(id), n = used.get(c) || 0;
      used.set(c, n + 1);
      return n ? mixHex(c, n % 2 ? "#ffffff" : "#1A1026", 0.28 + 0.1 * Math.floor((n - 1) / 2)) : c;
    });
  }
  _tin(color, cls = "") { return `<span class="tin ${cls}" style="--c:${color}" aria-hidden="true"></span>`; }
  _num(v, digits = 1) { return Number(v).toLocaleString(this._lang === "de" ? "de-DE" : "en", { minimumFractionDigits: digits, maximumFractionDigits: digits }); }

  _chip(n) {
    const hue = FAMILY_HUE[this._note?.[n]?.family];
    return `<span class="chip ${hue === undefined ? "" : "fc"}" ${hue === undefined ? "" : `style="--h:${hue}"`}>${esc(this._noteName(n))}</span>`;
  }
  _chips(notes) {
    return notes.length
      ? `<div class="chips">${notes.map((n) => this._chip(n)).join("")}</div>`
      : `<div class="chips"><span class="chip">${esc(this._t.noNotes)}</span></div>`;
  }
  _brandLine(x) {
    const leaf = x.base ? `<span class="leaf ${esc(x.base)}" title="${esc(this._t["base_" + x.base] || x.base)}"></span>` : "";
    const extra = [x.base ? this._t["base_" + x.base] || x.base : "", x.strength ? this._t["str_" + x.strength] : "", x.origin || ""].filter(Boolean);
    return `<div class="b">${leaf}<span>${esc(x.brand)}${extra.length ? " · " + extra.map(esc).join(" · ") : ""}</span></div>`;
  }
  _scoreCls(v) { return v >= 7 ? "s-hi" : v >= 5 ? "s-mid" : "s-lo"; }
  _reasonText(r) {
    const t = this._t["r_" + r.code] || r.code;
    const notes = r.notes.length === 2 ? `${this._noteName(r.notes[0])} + ${this._noteName(r.notes[1])}: ` : "";
    return `${notes}${t}`;
  }

  _onClick(e) {
    const el = e.target.closest("[data-a]");
    if (!el) return;
    const a = el.dataset.a, id = el.dataset.id, s = this._s;
    this._wayUsed(a, el);
    if (a === "menu") this._toggleMenu();
    else if (a === "tab") {
      s.sharing = null; s.tab = el.dataset.v; s.editing = null; s.imp = null; s.adding = false; s.cmp = ""; s.impMsg = ""; s.mixOrder = null; s.dDone = ""; this._render(); window.scrollTo(0, 0);
      if (s.tab === "mixes") this._reloadMixes().then(() => { if (s.tab === "mixes") { s.mixOrder = null; this._render(); } }); // the list may have changed since the page was loaded
    }
    else if (a === "more") { s.tab = "more"; s.editing = null; s.headDraft = null; this._render(); window.scrollTo(0, 0); }
    else if (a === "moreItem") { s.tab = el.dataset.v; if (s.vt) { s.vt.gone = null; s.vt.msg = ""; s.vt.list = null; } s.gsGone = null; s.tuBefore = null; s.tuMsg = ""; s.guGone = null; s.guMsg = ""; s.crUndo = null; s.crEdit = ""; s.suEdit = ""; s.editing = null; s.imp = null; s.gd = null; s.impMsg = ""; s.shMsg = ""; s.headDraft = null; this._render(); window.scrollTo(0, 0); if (s.tab === "stats") { this._loadStats(); this._tuLoad(); } if (s.tab === "shopping") this._loadShopping(); if (s.tab === "bag") this._loadBag(); if (s.tab === "year") this._yearLoad(); if (s.tab === "days") this._reloadMixes(); if (s.tab === "timer") { s.tmMix = this._tmRef(el.dataset.for || ""); s.tmAgain = null; s.tmTip = false; s.tmMsg = ""; s.tmNoted = ""; s.tmEnd = false; this._timerLoad(); this._timerChoices(); } s.slMsg = ""; s.td = null; s.tplMsg = ""; s.bk = null; }
    else if (/^(mood|classic)[A-Z]/.test(a)) this._moodAction(a, el);
    else if (/^ask[A-Z]/.test(a)) this._askAction(a, el);
    else if (/^ai[A-Z]/.test(a)) this._aiAction(a, el);
    else if (/^sw[A-Z]/.test(a)) this._swAction(a, el);
    else if (/^bl[A-Z]/.test(a)) this._blockClick(a, el);
    else if (a === "op") this._opinionClick(el);
    else if (a === "habitForget") { if (window.confirm(this._t.hbForgetQ)) this._habitSet({ forget: true }); }
    else if (/^wi[A-Z]/.test(a) && !a.startsWith("wish")) this._wiAction(a, el);
    else if (a === "nmAsk") { s.nmAsk = s.nmAsk === el.dataset.k ? "" : el.dataset.k; this._render(); }
    else if (a === "nmUndo") this._nameSet(s.nmDone.product, s.nmDone.brand, "");
    else if (/^yr[A-Z]/.test(a)) this._yearAction(a, el);
    else if (/^ev[A-Z]/.test(a)) this._eveningAction(a, el);
    else if (/^bt[A-Z]/.test(a)) this._batchAction(a, el);
    else if (/^bx[A-Z]/.test(a)) this._boxAction(a, el);
    else if (/^rd[A-Z]/.test(a)) this._readyAction(a, el);
    else if (/^ln[A-Z]/.test(a)) this._learnAction(a, el);
    else if (/^su[A-Z]/.test(a)) this._suppliesAction(a, el);
    else if (/^od[A-Z]/.test(a)) this._tidyAction(a, el);
    else if (/^tu[A-Z]/.test(a)) this._tuningAction(a, el);
    else if (/^cp[A-Z]/.test(a)) this._compareAction(a, el);
    else if (/^gu[A-Z]/.test(a)) this._guessAction(a, el);
    else if (/^gs[A-Z]/.test(a)) this._answersAction(a, el);
    else if (a === "gzStop") this._gzSave({ sessions: null, until: null });
    else if (/^vt[A-Z]/.test(a)) this._visitAction(a, el);
    else if (/^cr[A-Z]/.test(a)) this._careAction(a, el);
    else if (/^ti[A-Z]/.test(a)) this._tipsAction(a, el);
    else if (/^lb[A-Z]/.test(a)) this._labelsAction(a, el);
    else if (/^mn[A-Z]/.test(a)) this._menuAction(a, el);
    else if (/^go[A-Z]/.test(a)) this._goAction(a);
    else if (/^ow(c?)[A-Z]/.test(a)) this._owAction(a, el);
    else if (/^cal[A-Z]/.test(a)) this._calAction(a, el);
    else if (/^fi[A-Z]/.test(a)) this._findAction(a, el);
    else if (/^gp[A-Z]/.test(a)) this._gapAction(a, el);
    else if (a === "shelfMenu") { s.shelfMenu = !s.shelfMenu; this._render(); }
    else if (/^tn[A-Z]/.test(a)) this._tinAction(a, el);
    else if (/^tm[A-Z]/.test(a)) this._timerAction(a, el);
    else if (a === "tobMixes") { this._odClear(); s.mixTob = [id]; s.tab = "mixes"; s.editing = null; this._render(); window.scrollTo(0, 0); }
    else if (a === "tobFilterDel") { s.mixTob = s.mixTob.filter((x) => x !== id); this._render(); }
    else if (a === "tobFilterClear") { s.mixTob = []; this._render(); }
    else if (a === "diaryToggle") { s.dOpen[el.dataset.k] = !s.dOpen[el.dataset.k]; if (s.dOpen[el.dataset.k] && !s.dd[el.dataset.k]) s.dd[el.dataset.k] = this._diaryDraft(); this._render(); }
    else if (a === "dMore") { s.dMore[el.dataset.k] = !s.dMore[el.dataset.k]; s.dd[el.dataset.k] ||= this._diaryDraft(); this._render(); }
    else if (a === "smoke") this._smokeMix();
    else if (a === "smokeOnly") this._smokeMix(true);
    else if (a === "smokeUndo") this._smokeUndo();
    else if (a === "dchip") { const d = (s.dd[el.dataset.k] ||= this._diaryDraft()); d[el.dataset.f] = d[el.dataset.f] === el.dataset.v ? "" : el.dataset.v; this._render(); }
    else if (a === "stepAdd") { const d = (s.dd[el.dataset.k] ||= this._diaryDraft()); ((d[el.dataset.p] ||= {}).steps ||= [{}]).push({}); this._render(); }
    else if (a === "stepDel") { const d = s.dd[el.dataset.k]; if (d && d[el.dataset.p]?.steps) { d[el.dataset.p].steps.splice(Number(el.dataset.i), 1); this._render(); } }
    else if (a === "diaryAdd") this._diaryAdd(el.dataset.k);
    else if (a === "diaryEdit") this._diaryEdit(el.dataset.k, el.dataset.ts);
    else if (a === "diaryStop") { s.dd[el.dataset.k] = this._diaryDraft(); s.dBad = ""; this._render(); }
    else if (a === "whyToggle") { s.whyOpen = !s.whyOpen; this._render(); }
    else if (a === "diaryDel") this._diaryDel(el.dataset.k, el.dataset.ts);
    else if (a === "statsRange") { s.statsRange = el.dataset.v; this._loadStats(); }
    else if (a === "slAdd") this._shopAdd(id);
    else if (a === "bagClear") { s.bag = { ...(s.bag || {}), bowls: {} }; this._loadBag(); }
    else if (a === "bagCopy") this._bagCopy();
    else if (a === "tplNew") { s.td = this._tplDraft(null); s.tplMsg = ""; this._render(); }
    else if (a === "tplEdit" || a === "tplCopy") { const x = s.data.templates.find((y) => y.id === id); if (x) { s.td = this._tplDraft(x, a === "tplCopy"); s.tplMsg = ""; this._render(); window.scrollTo(0, 0); } }
    else if (a === "tplDel") this._tplDelete(id);
    else if (a === "tplSave") this._tplSave();
    else if (a === "tplCancel") { s.td = null; s.tplMsg = ""; this._render(); }
    else if (a === "tplAdd") { s.td.slots.push({ role: "partner", families: [], optional: false }); this._render(); }
    else if (a === "tplSlotDel") { s.td.slots.splice(Number(el.dataset.i), 1); this._render(); }
    else if (a === "tplFam") { const slot = s.td.slots[Number(el.dataset.i)], f = slot.families, v = el.dataset.v; if (v === "fruit") slot.families = this._allFruit(f) ? f.filter((x) => !FRUIT.includes(x)) : [...new Set([...f, ...FRUIT])]; else if (f.includes(v)) f.splice(f.indexOf(v), 1); else f.push(v); s.tplMsg = ""; this._render(); }
    else if (a === "tplFromMix") this._tplFromMix();
    else if (a === "bkSave") this._bkSave();
    else if (a === "bkPick") this.shadowRoot.getElementById("bkfile")?.click();
    else if (a === "bkGo") this._bkRestore();
    else if (a === "bkCancel") { s.bk = null; this._render(); }
    else if (a === "mixRow") this._mixToggle(el.dataset.k);
    else if (a === "imToggle") { s.imOpen = !s.imOpen; if (!s.imOpen) { s.shPrev = null; s.shText = ""; s.shMsg = ""; } this._render(); }
    else if (a === "shareMix") { s.shNote = false; this._share(el.dataset.k); }
    else if (a === "shClose") { s.sharing = null; this._render(); }
    else if (a === "shCopyText" || a === "shCopyCode") this._copy(a === "shCopyText" ? s.sharing.text : s.sharing.code);
    else if (a === "shDownload") this._download(s.sharing);
    else if (a === "shPick") this.shadowRoot.getElementById("shfile")?.click();
    else if (a === "shRead") this._shRead();
    else if (a === "shSave") this._shSave(el.dataset.v === "add");
    else if (a === "shCancel") { s.shPrev = null; s.shText = ""; s.shMsg = ""; this._render(); }
    else if (a === "subFind") this._findSubs(el.dataset.k, id);
    else if (a === "subSwap") this._swapIn(el.dataset.k, el.dataset.m, id);
    else if (a === "add") { if (!s.selected.includes(id) && s.selected.length < 6) { s.selected.push(id); s.shares = null; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); } }
    else if (a === "remove") { const at = s.selected.indexOf(id), now = s.shares || s.mix?.shares; s.shares = at >= 0 && now && now.length === s.selected.length ? dropShare(now, at) : null; s.selected = s.selected.filter((x) => x !== id); s.discAsk = ""; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); }
    else if (a === "clear") this._clearMix();
    else if (a === "clearUndo") this._clearUndo();
    else if (a === "nextMix") this._match(true);
    else if (a === "restFit") this._restFit();
    else if (a === "match" || a === "matchNew") { if (a === "matchNew") s.mixMenu = false; this._match(a === "matchNew", el.dataset.v === "top"); }
    else if (a === "wishClear") { Object.assign(s.today, { without: [], wanted: [], guests: [], mood: null }); s.moodText = ""; s.template = ""; s.matchMsg = ""; s.swap = null; this._saveToday(); this._refresh(); }
    else if (a === "lock") this._lock(id);
    else if (/^way[A-Zs]/.test(a)) this._wayAction(a, el);
    else if (a === "ingOpen") { s.ingOpen = s.ingOpen === id ? "" : id; if (!s.ingOpen) s.swap = null; this._render(); }
    else if (a === "mixMenu") { s.mixMenu = !s.mixMenu; this._render(); }
    else if (a === "addToggle") { s.addOpen = !(s.addOpen ?? this._wide()); this._render(); }
    else if (a === "swap") this._swapAsk(id);
    else if (a === "swapTake") this._swapTake(id);
    else if (a === "explain") {
      s.explain = !s.explain || (el.dataset.v !== undefined && !this._inView("explain"));
      this._render();
      if (s.explain) this.shadowRoot.getElementById("explain")?.scrollIntoView({ block: "nearest" });
    }
    else if (a === "optsToggle") { s.optsOpen = !this._optsOpen(); this._keep("opts", s.optsOpen); this._render(); }
    else if (a === "toHa") { history.pushState(null, "", el.dataset.v); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }
    else if (a === "homeCopy") { s.hoCopied = el.dataset.v; this._copy(el.dataset.v); }
    else if (a === "resetShares") { s.shares = s.mix ? [...s.mix.shares] : null; this._refresh(); }
    else if (a === "markAll" || a === "markNone") this._markAll(a === "markAll");
    else if (a === "edit" || a === "fixPack") { s.editBack = a === "fixPack" && s.tab !== "shelf" ? s.tab : ""; if (a === "fixPack") { s.tab = "shelf"; s.cardMore = ""; } s.editing = this._editState(this._by[id]); s.hist = null; s.editY = a === "edit" ? window.scrollY : null; this._render(); if (a === "edit") window.scrollTo(0, 0); if (a === "fixPack") this.shadowRoot.getElementById("packh")?.scrollIntoView({ block: "center" }); this._loadHist(id); }
    else if (a === "new") { s.editBack = ""; s.edMsg = ""; s.editing = this._newKind(el.dataset.v === "shelf"); if (s.editing.shelf) this._newFrom(s.f.add.q); this._render(); window.scrollTo(0, 0); }
    else if (a === "cancel") this._editCancel();
    else if (a === "addRound") { if (s.rounds.length < 8) { const h = this._head(s.rounds[0].headId); s.rounds.push({ headId: h ? h.id : null, count: s.rounds[0].count, g: s.rounds[0].g }); this._refresh(); } }
    else if (a === "delRound") { s.rounds.splice(Number(el.dataset.i), 1); this._syncTotal(); this._refresh(); }
    else if (a === "roundsToggle") { s.roundsOpen = !(s.roundsOpen || s.rounds.length > 1 || s.headsEdit); s.headsEdit = s.roundsOpen && s.headsEdit; this._render(); }
    else if (a === "mixWith") this._mixWith(id);
    else if (a === "cardMore") { s.cardMore = s.cardMore === id ? "" : id; s.hist = null; this._render(); if (s.cardMore) this._loadHist(id); }
    else if (a === "card") { s.cardMore = ""; s.cardOpen = s.cardOpen === id ? "" : id; this._render(); this.shadowRoot.querySelector(".tcard.open")?.scrollIntoView({ block: "nearest" }); }
    else if (a === "srcToggle") { s.srcOpen = !s.srcOpen; this._render(); }
    else if (a === "quick") this._quick(el.dataset.v);
    else if (a === "setView") this._setView(el.dataset.v);
    else if (a === "wishDel") this._wishSet(el.dataset.f, this._wishList(el.dataset.f).filter((x) => x !== el.dataset.v));
    else if (a === "guestHere") { const g = s.today.guests; s.today.guests = g.includes(id) ? g.filter((x) => x !== id) : [...g, id]; s.matchMsg = ""; s.swap = null; this._saveToday(); this._refresh(); }
    else if (a === "guestNew") { s.gd = { id: "", name: "", likes: [], dislikes: [], here: el.dataset.v === "here" }; s.gMsg = ""; this._render(); this.shadowRoot.getElementById("gname")?.focus(); }
    else if (a === "guestEdit") { const g = s.data.guests.find((x) => x.id === id); if (g) { s.gd = { ...g, likes: [...g.likes], dislikes: [...g.dislikes] }; s.gMsg = ""; this._render(); window.scrollTo(0, 0); } }
    else if (a === "guestCancel") { s.gd = null; this._render(); }
    else if (a === "guestSave") this._guestSave();
    else if (a === "guestDel") this._guestDelete(id);
    else if (a === "varTry") this._varStart(el.dataset.k);
    else if (a === "varSave") this._draftSave().then((ok) => { if (ok) this._load(); });
    else if (a === "varStop") { const of = s.vd?.of; s.vd = null; this._openMix(of); }
    else if (a === "cmp") { s.cmp = el.dataset.k; this._render(); window.scrollTo(0, 0); }
    else if (a === "cmpClose") { s.cmp = ""; this._render(); window.scrollTo(0, 0); }
    else if (a === "headsToggle") { s.headsEdit = !s.headsEdit; s.headDraft = null; s.headMsg = ""; this._render(); }
    else if (a === "headNew") { s.headDraft = { id: null, name: "", grams: 12, count: 1, default: !(s.data.heads || []).length }; this._render(); }
    else if (a === "headEdit") { const h = this._head(id); if (h) { s.headDraft = { ...h }; this._render(); } }
    else if (a === "headCancel") { s.headDraft = null; this._render(); }
    else if (a === "headSave") this._headSave();
    else if (a === "headDel") { if (window.confirm(this._t.headDelAsk.replace("{x}", this._head(id)?.name || ""))) this._headDelete(id); }
    else if (a === "usedUp") this._usedUp(id);
    else if (a === "opened") this._opened(id);
    else if (a === "takeGrams") this._takeGrams();
    else if (a === "undoTake") this._undoTake(el.dataset.v);
    else if (a === "discardUndo") this._discardUndo();
    else if (a === "discardOnly") this._discard(true);
    else if (a === "discardStop") { s.discAsk = ""; this._render(); }
    else if (a === "note") {
      const k = el.dataset.k, n = s.editing.notes;
      s.editing.notes = n.includes(k) ? n.filter((x) => x !== k) : [...n, k];
      this._render();
    }
    else if (a === "famToggle") { const f = (s.editing.fams ||= []), v = el.dataset.v; s.editing.fams = f.includes(v) ? f.filter((x) => x !== v) : [...f, v]; this._render(); }
    else if (a === "save") this._save();
    else if (a === "saveNext") this._save(true);
    else if (a === "delete") this._delete();
    else if (a === "area") this._setAreas(el.dataset.id);
    else if (a === "pick") this._pickAction(el);
    else if (a === "rate" || a === "fav") this._rateClick(el);
    else if (a === "discard") this._discard();
    else if (a === "discardClose") this._discard("close");
    else if (a === "keepMix") { if (el.dataset.k) this._keepMix(el.dataset.k); else this._saveMix(s.selected, {}, s.shares, this._amount()); }
    else if (a === "sugAll") { s.sugAll = true; this._render(); }
    else if (a === "openMix") this._openMix(el.dataset.k);
    else if (a === "delMix") this._odDelete(el.dataset.k);
    else if (a === "expList") this._exportList(el.dataset.v);
    else if (a === "put") { s.tab = "shelf"; s.adding = true; s.addMsg = s.addErr = ""; s.f.add = this._loadFilters().add; this._render(); window.scrollTo(0, 0); this.shadowRoot.getElementById("pq-add")?.focus(); }
    else if (a === "putGo") this._putOnShelf(id);
    else if (a === "putClose") { s.adding = false; this._render(); window.scrollTo(0, 0); }
    else if (a === "openLarder") { history.pushState(null, "", `/larder${el.dataset.v ? `?scan=${el.dataset.v}` : ""}`); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }
    else if (a === "qrMake") this._qrMake(el.dataset.v);
    else if (a === "qrShare" || a === "qrSave") this._qrOut(a === "qrShare");
    else if (a === "scanPick") this.shadowRoot.getElementById("scanfile")?.click();
    else if (a === "scanLive") this._scanLive();
    else if (a === "eanScan") this._eanScan(el.dataset.v);
    else if (a === "eanPhoto") { s.eanFor = el.dataset.v; this.shadowRoot.getElementById("eanfile")?.click(); }
    else if (/^(codes|bc)[A-Z]/.test(a) && this._codeAction(a, el)) { /* done there */ }
    else if (a === "impPick") { s.impMode = el.dataset.v; this.shadowRoot.getElementById("impfile")?.click(); }
    else if (a === "impCancel") { s.imp = null; this._render(); }
    else if (a === "impAll" || a === "impNone") this._impSelect(el.dataset.v, a === "impAll");
    else if (a === "impMore") { s.imp.limit += 150; this._render(); }
    else if (a === "impApply") this._impApply();
  }

  // something could not be saved: Home Assistant shows it at the bottom of the page
  _failed(err) {
    this.dispatchEvent(new CustomEvent("hass-notification", { bubbles: true, composed: true, detail: { message: `${this._t.saveErr} ${err?.message || ""}`.trim() } }));
  }
  // save, then read again what is there; says so when it did not work
  async _change(type, extra, then = () => this._load()) {
    try { await this._ws(type, extra); } catch (err) { this._failed(err); await then(); return false; }
    await then();
    return true;
  }

  _onInput(e) {
    const id = e.target.id, s = this._s;
    if (id === "bxname" || id === "bxplace") { if (s.bxEdit) s.bxEdit[id.slice(2)] = e.target.value; }
    else if (id === "gname") { if (s.gd) s.gd.name = e.target.value; }
    else if (/^vt(q$|text|whoin|a-)/.test(id)) this._visitInput(e.target);
    else if (id.startsWith("pq-")) {
      const f = s.f[id.slice(3)]; f.q = e.target.value; f.limit = 60; this._render(id);
    }
    else if (e.target.dataset.a === "slide") this._slide(e.target);
    else if (e.target.dataset.a === "hdraft" && e.target.dataset.f === "name") { if (s.headDraft) s.headDraft.name = e.target.value; }
    else if (id === "tplname") { if (s.td) s.td.name = e.target.value; }
    else if (id === "ebrand") s.editing.brand = e.target.value;
    else if (id === "ename") s.editing.name = e.target.value;
    else if (id === "nq") { s.editing.nq = e.target.value; this._render("nq"); }
    else if (id === "eorigin") s.editing.origin = e.target.value;
    else if (id === "eeans") s.editing.eans = e.target.value;
    else if (id === "fiq") { s.fiQ = e.target.value; this._render("fiq"); }
    else if (id === "bcq") { s.bcQ = e.target.value; this._render("bcq"); }
    else if (id === "mq") { s.mixQ = e.target.value; this._render("mq"); this._mixMoodSoon(); }
    else if (id === "aitext") (s.aiSay ||= {}).text = e.target.value;
    else if (id === "askleaf") this._askSlide(e.target);
    else if (id === "mood") s.moodText = e.target.value;
    else if (id === "shin") s.shText = e.target.value;
    else if (e.target.dataset.a === "dfield") this._setPath((s.dd[e.target.dataset.k] ||= this._diaryDraft()), e.target.dataset.f, e.target.value);
    else if (id === "iq") { s.imp.q = e.target.value; s.imp.limit = 150; this._render("iq"); }
  }

  _onChange(e) {
    const t = e.target, s = this._s;
    if (t.dataset.a === "rhead" || t.dataset.a === "rcount" || t.dataset.a === "rg") this._roundChange(t);
    else if (t.dataset.a === "hdraft") this._draftChange(t);
    else if (t.dataset.a === "wishAdd") { if (t.value) this._wishSet(t.dataset.f, [...this._wishList(t.dataset.f), t.value]); }
    else if (t.dataset.a === "lnPick") { s.learn[t.dataset.f] = t.value; this._render(); }
    else if (/^mn(n-|title|card)/.test(t.id)) this._menuChange(t);
    else if (t.dataset.a === "suField") this._suppliesChange(t);
    else if (t.id === "cpa" || t.id === "cpb") this._compareChange(t);
    else if (t.id === "gscount") this._answersChange(t);
    else if (/^vt(both|file|who2|until)$/.test(t.id) || (t.dataset.a === "vtField" && t.dataset.f !== "aromas")) this._visitChange(t);
    else if (t.dataset.a === "gzField") this._limitChange(t);
    else if (t.dataset.a === "crField") this._careChange(t);
    else if (/^ti(device|offset)/.test(t.id)) this._tipsChange(t);
    else if (/^lb(size|qr|copies|skip|w|h)$/.test(t.id)) this._labelsChange(t);
    else if (t.dataset.a === "tmf") this._timerChange(t);
    else if (t.dataset?.a === "nmPick") { if (t.value) this._nameSet(t.dataset.p, t.dataset.b, t.value); }
    else if (t.dataset.a === "tnf") this._tinChange(t);
    else if (t.dataset.a === "btf") this._batchChange(t);
    else if (t.id === "bxg") { const g = Number(t.value); if (s.bxPut && g > 0 && g <= 500) s.bxPut.grams = Math.round(g * 10) / 10; this._render(); }
    else if (t.id === "bxnotify") { s.data.box_notify = t.checked; this._change("box_notify", { on: t.checked }, () => {}); }
    else if (t.id === "evn" || t.id === "evg") this._eveningChange(t);
    else if (t.id === "size") { s.size = Number(t.value); }
    else if (t.id === "shnote") this._shareNote(t.checked);
    else if (t.id === "tkstrict") { s.strict = t.checked; }
    else if (t.id === "userest") { s.useRest = t.checked; this._keep("userest", t.checked); this._render(); }
    else if (t.id === "useup") { s.useUp = t.checked; this._keep("useup", t.checked); }
    else if (t.id === "habiton") this._habitSet({ on: t.checked });
    else if (t.id === "todolist") this._setTodo(t.value);
    else if (t.dataset.a === "bagN") { const n = Math.max(0, Math.min(99, Math.round(Number(t.value)) || 0)); s.bag.bowls = { ...s.bag.bowls, [t.dataset.k]: n }; this._loadBag(); }
    else if (t.id === "bagg") { const g = Number(t.value); if (g >= 1 && g <= 500) { s.bag.bowl_g = g; this._loadBag(); } }
    else if (t.id === "lowg") {
      const v = Math.max(1, Math.min(1000, Number(t.value) || 20));
      this._change("set_source", { low_g: v });
    }
    else if (t.id === "packg") {
      const v = Math.max(1, Math.min(5000, Number(t.value) || 200));
      this._change("set_source", { pack_g: v });
    }
    else if (t.id === "bkfile") this._bkFile(t.files?.[0]);
    else if (t.id === "tpldir") { s.td.direction = t.value; }
    else if (t.dataset.a === "tplrole") { s.td.slots[Number(t.dataset.i)].role = t.value; this._render(); }
    else if (t.dataset.a === "tplopt") { s.td.slots[Number(t.dataset.i)].optional = t.checked; }
    else if (t.id === "tpl") { s.template = t.value; this._render(); }
    else if (t.id === "onlyfav") { s.onlyFav = t.checked; this._odKeep(); this._render(); }
    else if (t.id === "odsort") { this._od().sort = t.value; s.mixOrder = null; this._odKeep(); this._render(); }
    else if (t.id === "odstock") { this._od().stock = t.checked; this._odKeep(); this._render(); }
    else if (t.id === "mname" && s.vd) s.vd.name = t.value;
    else if (t.id === "mname" || t.id === "mnote") {
      const m = this._mixEntry(s.selected);
      if ((m?.[t.id === "mname" ? "name" : "note"] || "") !== t.value.trim() && s.selected.length >= 2) {
        this._saveMix(s.selected, { [t.id === "mname" ? "name" : "note"]: t.value }, s.shares, this._amount());
      }
    }
    else if (t.id === "only") { s.onlyShelf = t.checked; this._refresh(); }
    else if (t.dataset.a === "slide") { this._slide(t); this._slideEnd(); }
    else if (t.dataset.a === "share") {
      const v = Math.max(0, Math.min(100, Number(t.value) || 0));
      if (!s.shares) return;
      s.shares = rebalanceShares(s.shares, Number(t.dataset.i), v);
      this._refresh();
    }
    else if (t.dataset.a === "pf") this._pickChange(t);
    else if (t.dataset.a === "owf") this._owField(t);
    else if (t.dataset.a === "owned") { if (!t.checked && this._ownPacks(t.dataset.id).length) this._owOff(t.dataset.id); else this._setOwned([t.dataset.id], t.checked); }
    else if (t.id === "ebase") s.editing.base = t.value;
    else if (t.id === "estrength") s.editing.strength = t.value;
    else if (t.id === "usel") this._change("set_source", { use_larder: t.checked });
    else if (t.id === "impfile") this._impLoad(t.files?.[0]);
    else if (t.id === "eanfile") this._eanFile(t.files?.[0]);
    else if (t.id === "codesfile") this._codesFile(t.files?.[0]);
    else if (t.id === "shfile") this._shFile(t.files?.[0]);
    else if (t.id === "scanfile") this._scanFile(t.files?.[0]);
    else if (t.id === "mixtob") { if (t.value && !s.mixTob.includes(t.value)) s.mixTob.push(t.value); this._render(); }
    else if (t.dataset.a === "extra") this._extraSave(t);
    else if (t.dataset.a === "opNote") this._opinionSet(t.dataset.id, "note", t.value.trim());
    else if (t.dataset.a === "impsel") {
      if (t.checked) s.imp.sel.add(t.dataset.key); else s.imp.sel.delete(t.dataset.key);
      this._render();
    }
  }

  // small switches that only matter in this browser
  _keep(name, on) { try { localStorage.setItem(`hookah_mixer_${name}`, on ? "1" : ""); } catch { /* storage is optional */ } }
  _kept(name, unset = false) { try { const v = localStorage.getItem(`hookah_mixer_${name}`); return v === null ? unset : v === "1"; } catch { return unset; } }

  _inView(id) { const r = this.shadowRoot.getElementById(id)?.getBoundingClientRect(); return !!r && r.bottom > 0 && r.top < window.innerHeight; }

  _date(ts) {
    const d = new Date(ts);
    return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString(this._lang === "de" ? "de-DE" : undefined, { day: "numeric", month: "short", year: "numeric" });
  }

  _repeatText(notes) {
    const t = this._t;
    const names = notes.map((n) => this._note?.[n]?.[this._lang] || n).join(", ");
    return names ? `${t.w_repeat}: ${names} ${t.w_repeat_tail}` : t.w_repeat;
  }

  // how to find the same element again after the page was rebuilt
  _pathOf(el) {
    if (!el) return "";
    if (el.id) return `[id="${attrEsc(el.id)}"]`;
    return el.dataset?.a ? `${el.localName}${Object.entries(el.dataset).map(([k, v]) => `[data-${k.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}="${attrEsc(v)}"]`).join("")}` : "";
  }

  // ---- the Back button of the phone and the browser goes through the pages of Mixmaker ----
  _viewKey() {
    const s = this._s;
    return JSON.stringify({ tab: s.tab, ...(s.editing ? { ed: s.editing.id || "new" } : {}), ...(s.cmp && s.tab === "mixes" ? { cmp: s.cmp } : {}), ...(s.adding && s.tab === "shelf" ? { adding: true } : {}), ...(s.tab === "whatif" && s.wi ? { wi: s.wi.id } : {}) });
  }
  _syncHistory() {
    if (!this.isConnected || !this._s.data) return;
    const now = this._viewKey(), mark = (i) => ({ ...(history.state || {}), mixmaker: { i, view: now } });
    if (!this._views) { this._views = [now]; history.replaceState(mark(0), ""); return; }
    if (now === this._views[this._views.length - 1]) return;
    if (this._views.length > 1 && now === this._views[this._views.length - 2]) { this._views.pop(); this._skipPop = (this._skipPop || 0) + 1; history.back(); return; }
    this._views.push(now);
    history.pushState(mark(this._views.length - 1), "");
  }
  _popped(state) {
    if (this._skipPop) { this._skipPop -= 1; return; }
    if (this._mnBox) { this._mnGuard(); return; }
    const at = state?.mixmaker, s = this._s;
    if (!at || !this._views || !s.data) return;
    if (s.editing && this._edited() && !window.confirm(this._t.edDrop)) {
      history.pushState({ ...(history.state || {}), mixmaker: { i: this._views.length - 1, view: this._viewKey() } }, "");
      return;
    }
    const view = JSON.parse(at.view), wasEditing = !!s.editing, y = s.editY;
    this._views = [...this._views.slice(0, at.i), at.view];
    Object.assign(s, { tab: view.tab, cmp: view.cmp || "", adding: !!view.adding, editing: null, editBack: "", editY: null, edMsg: "", sharing: null, imp: null, gd: null, td: null, bk: null, headDraft: null });
    if (view.tab === "whatif" && !view.wi) s.wi = null;
    if (view.ed) s.editing = view.ed === "new" || !this._by[view.ed] ? null : this._editState(this._by[view.ed]);
    this._views[this._views.length - 1] = this._viewKey();
    this._render();
    window.scrollTo(0, wasEditing && y != null ? y : 0);
    if (s.tab === "stats") { this._loadStats(); this._tuLoad(); }
    if (s.tab === "shopping") this._loadShopping();
    if (s.tab === "bag") this._loadBag();
    if (s.tab === "year" && !s.yr) this._yearLoad();
    if (s.tab === "whatif" && view.wi && s.wi?.id !== view.wi) this._wiLoad(view.wi);
    if (s.tab === "timer") { this._timerLoad(); this._timerChoices(); }
    if (s.tab === "mixes") this._reloadMixes();
  }
  _edited() {
    const ed = this._s.editing;
    return !!ed && (!!ed.extra || (ed.id ? ed.was !== JSON.stringify([ed.brand, ed.name, ed.notes, ed.base, ed.strength, ed.origin]) : !!(ed.brand !== (ed.kept || "") || ed.name || ed.notes.length)));
  }
  // the mix in the mixer survives leaving Mixmaker for some hours
  _keepCurrent() {
    const s = this._s;
    if (!s.data || !this._restored || s.vd) return;
    try { localStorage.setItem("hookah_mixer_current", JSON.stringify({ ts: Date.now(), selected: s.selected, shares: s.shares, rounds: s.rounds, varKey: s.varKey, base: s.base || "", locks: s.locks || null })); } catch { /* storage is optional */ }
  }
  _restoreCurrent() {
    const s = this._s;
    if (this._restored) return;
    this._restored = true;
    if (s.selected.length) return;
    try {
      const x = JSON.parse(localStorage.getItem("hookah_mixer_current") || "{}");
      if (!(Date.now() - x.ts < 12 * 3600e3) || !Array.isArray(x.selected) || !x.selected.length || x.selected.length > 6 || !x.selected.every((id) => this._by[id])) return;
      s.selected = x.selected.map(String); s.varKey = String(x.varKey || ""); s.base = String(x.base || "");
      if (Array.isArray(x.locks)) s.locks = x.locks.map(String);
      if (Array.isArray(x.shares) && x.shares.length === s.selected.length && x.shares.every((n) => Number.isFinite(n))) s.shares = x.shares;
      if (Array.isArray(x.rounds) && x.rounds.length && x.rounds.length <= 8 && x.rounds.every((n) => n && Number(n.g) > 0 && Number(n.count) >= 1)) s.rounds = x.rounds;
    } catch { /* starts empty */ }
  }

  _render(focusId) {
    const s = this._s, t = this._t;
    if (this._hold || Date.now() < (this._downUntil || 0)) {
      this._later = focusId || this._later || true;
      clearTimeout(this._laterT);
      this._laterT = setTimeout(() => this._later && this._render(this._later === true ? undefined : this._later), 20);
      return;
    }
    this._later = null;
    if (s.tab !== "mixes") { s.mixOrder = null; s.imOpen = false; s.odNew = s.odEdit = s.odOpen = ""; }
    if (s.odGone && s.odGone.tab !== s.tab) s.odGone = null;
    const active = this.shadowRoot.activeElement;
    const keep = focusId ? `[id="${attrEsc(focusId)}"]` : this._pathOf(active);
    const old = keep && this.shadowRoot.querySelector(keep), caret = old?.selectionStart, marked = !!old && this._marked === old;
    // typed but not taken over yet
    const typed = old && /^(INPUT|TEXTAREA)$/.test(old.tagName) && !/^(checkbox|radio|range|file)$/.test(old.type) && old.value !== old.defaultValue && old.kept !== old.value ? old.value : null;
    // keep the page height while the content is replaced so the scroll position stays
    if (this.isConnected && this.offsetHeight) this.style.minHeight = `${this.offsetHeight}px`;
    let body;
    if (s.error && !s.data) body = `<div class="card err">${esc(t.errorLoad)}</div>`;
    else if (!s.data) body = "";
    else body = s.tab === "compare" ? this._renderCompare2() : s.tab === "supplies" ? this._renderSupplies() : s.tab === "visit" ? this._renderVisit() : s.tab === "limit" ? this._renderLimit() : s.tab === "care" ? this._renderCare() : s.tab === "menu" ? this._renderMenu() : s.tab === "labels" ? this._renderLabels() : s.tab === "mix" ? this._renderMix() : s.tab === "mixes" ? this._renderMixes() : s.tab === "profiles" ? this._renderProfiles() : s.tab === "stats" ? this._renderStats() : s.tab === "more" ? this._renderMore() : s.tab === "shopping" ? this._renderShopping() : s.tab === "bag" ? this._renderBag() : s.tab === "find" ? this._renderFind() : s.tab === "gaps" ? this._renderGaps() : s.tab === "days" ? this._renderCalendar() : s.tab === "count" ? this._renderCount() : s.tab === "view" || s.tab === "settings" ? this._renderSettings() : s.tab === "kinds" ? this._renderKinds() : s.tab === "guests" ? this._renderGuests() : s.tab === "blocked" ? this._renderBlocked() : s.tab === "home" ? this._renderHome() : s.tab === "boxes" ? this._renderBoxes() : s.tab === "timer" ? this._renderTimer() : s.tab === "ask" ? this._renderAsk() : s.tab === "swipe" ? this._renderSwipe() : s.tab === "evening" ? this._renderEvening() : s.tab === "year" ? this._renderYear() : s.tab === "whatif" ? (s.editing ? this._renderEditor() : this._renderWhatIf()) : s.tab === "templates" ? this._renderTemplates() : s.tab === "backup" ? this._renderBackup() : this._renderShelf();
    const tab = (id, label) => `<button class="tab ${s.tab === id || (id === "mix" && (s.tab === "ask" || s.tab === "swipe")) ? "on" : ""}" data-a="tab" data-v="${id}"><ha-icon icon="${ICON[id]}"></ha-icon>${esc(label)}</button>`;
    const moreTab = `<button class="tab ${this._moreOn() ? "on" : ""}" data-a="more"><ha-icon icon="${ICON.more}"></ha-icon>${esc(t.tabMore)}</button>`;
    const menu = this._narrow
      ? `<button class="menu" data-a="menu" aria-label="${esc(t.menu)}" title="${esc(t.menu)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18v2H3V6m0 5h18v2H3v-2m0 5h18v2H3v-2z"/></svg></button>` : "";
    this.shadowRoot.innerHTML = `<style>${CSS}</style>${s.data ? this._smoke() : ""}<div class="bar ${this._narrow ? "" : "wide"}">${menu}<h1>${esc(t.title)}</h1>${s.data ? this._findButton() : ""}</div><div class="wrap">${body}</div>${s.data ? this._timerBar() : ""}
      <nav class="nav" aria-label="${esc(t.title)}">${tab("mix", t.tabMix)}${tab("mixes", t.tabMixes)}${tab("shelf", t.tabShelf)}${moreTab}</nav>`;
    // tappable things that are no buttons work with the keyboard as well
    this.shadowRoot.querySelectorAll("[data-a]:not(button,input,select,textarea,a,label)").forEach((el) => {
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      if (el.classList.contains("pick") || el.classList.contains("heart")) el.setAttribute("aria-pressed", String(el.classList.contains("on")));
    });
    this._syncHistory();
    this._keepCurrent();
    this._timerTick();
    const nav = this.shadowRoot.querySelector(".nav");
    if (nav?.offsetHeight) this.style.setProperty("--mx-navh", `${nav.offsetHeight - 1}px`);
    this._fitTiles();
    if (window.requestAnimationFrame) window.requestAnimationFrame(() => this._fitHeight());
    if (keep) {
      const el = this.shadowRoot.querySelector(keep);
      if (el) {
        if (typed != null && el.value !== typed) el.value = typed;
        el.focus({ preventScroll: !focusId });
        if (marked && typed == null && el.select) { el.select(); this._marked = el; }
        else if (caret != null && /^(text|textarea|search)$/.test(el.type)) el.setSelectionRange(caret, caret);
        else if (el.type === "number" && el.value) { const v = el.value; el.value = ""; el.value = v; } // the cursor goes to the end
      }
    }
  }
}

customElements.define("hookah-mixer-panel", HookahMixerPanel);
