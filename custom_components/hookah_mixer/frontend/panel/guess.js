// What is in it? Guests taste blind and tap flavours on this device; only the host shows the solution.
import { esc } from "./common.js";

const KEEP_DAYS = 1; // the result belongs to the session of today

export const GuessPart = (Base) => class extends Base {
  // ---- start it: always for the mix the host chose ----
  async _guStart(ids, shares, key, ts = "") {
    const t = this._t, even = shares?.length === ids.length ? shares : ids.map(() => 100 / ids.length);
    try {
      const r = await this._ws("guess_start", { ids, shares: even });
      if (r.right) this._mnShow({ guess: true, key, ts, right: r.right, options: r.options, rounds: 0, found: {}, wrong: {} });
      else this._guSay(t.guFew.replace("{x}", r.unknown.map((id) => this._label(id)).join(", ") || t.guAll));
    } catch (err) { this._failed(err); }
  }
  _guSay(message) { this._s.guMsg = message; this._render(); this.shadowRoot.getElementById("gumsg")?.scrollIntoView({ block: "center" }); }
  _guNote() { return this._s.guMsg ? `<div class="warn" id="gumsg" role="alert">${esc(this._s.guMsg)}</div>` : ""; }
  _guessAction(a, el) {
    const s = this._s, { k, ts } = el.dataset, m = s.data.mixes.find((x) => x.key === k);
    s.guMsg = "";
    if (a === "guMix") this._guStart([...s.selected], [...s.shares], this._curKey());
    else if (a === "guStart" && m) this._guStart(m.ids, m.shares, k, ts);
    else if (a === "guDel") this._guSet(k, ts, null);
    else if (a === "guBack" && s.guGone) this._guSet(k, ts, s.guGone.guessed);
  }

  // ---- the screens of the guests ----
  _guScreen(what, el, btn, mid) {
    const t = this._t, of = this._mnOf, n = of.right.length;
    if (what === "result") return [mid(el("h1", { textContent: t.guHits.replace("{n}", of.last).replace("{m}", n) }), el("h2", { textContent: t.guSecret }), btn(t.mnNext, () => this._mnScreen("ask")))];
    if (what === "solution") return this._guSolution(el, btn, mid);
    const chosen = new Set(), words = el("div", { className: "btns guess" }), left = el("p", { className: "soft" }), send = btn(t.gsSend, () => this._guDone(chosen));
    left.setAttribute("role", "status");
    const draw = () => {
      [...words.children].forEach((b) => { const on = chosen.has(b.value); b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); b.disabled = !on && chosen.size >= n; });
      left.textContent = t.guChosen.replace("{n}", chosen.size).replace("{m}", n);
      send.disabled = !chosen.size;
    };
    const names = of.options.map((x) => [x, this._noteName(x)]).sort((a, b) => a[1].localeCompare(b[1], this._lang)); // the order gives nothing away
    for (const [x, name] of names) { const b = btn(name, () => { if (!chosen.delete(x)) chosen.add(x); draw(); }, "word"); b.value = x; words.append(b); }
    draw();
    return [mid(el("h1", { textContent: t.guTitle }), el("p", { textContent: t.guHow.replace("{n}", n) }), words, left, el("div", { className: "btns" }, send, btn(t.gsSkip, () => this._mnScreen("ask"), "btn sec")))];
  }
  _guDone(chosen) {
    const of = this._mnOf;
    if (!chosen.size) return;
    of.last = 0; of.rounds++;
    for (const x of chosen) { const hit = of.right.includes(x), into = hit ? of.found : of.wrong; into[x] = (into[x] || 0) + 1; if (hit) of.last++; }
    this._mnKeep();
    this._mnScreen("result");
  }
  _guSolution(el, btn, mid) {
    const t = this._t, of = this._mnOf, list = el("ul", { className: "solution" }), e = this._guEntry(of), wrong = Object.entries(of.wrong).filter(([, c]) => c > 1).sort((a, b) => b[1] - a[1]).slice(0, 3);
    for (const x of of.right) { const dot = el("i"); dot.style.background = this._noteColor(x); list.append(el("li", {}, dot, el("b", { textContent: this._noteName(x) }), el("span", { className: "soft", textContent: t.guFound.replace("{n}", of.found[x] || 0).replace("{m}", of.rounds) }))); }
    const keep = e && !of.kept ? btn(t.guKeep, async () => {
      if (this._mnSending) return;
      this._mnSending = true;
      try { await this._ws("guess_keep", { key: of.key, ts: e.ts, guessed: { rounds: of.rounds, found: of.found } }); of.kept = true; } catch { of.failed = true; }
      this._mnSending = false;
      if (this._mnOf === of) { this._mnKeep(); this._mnScreen("solution"); }
    }) : null;
    return [mid(el("h1", { textContent: t.guWas }), list, wrong.length ? el("p", { className: "soft", textContent: t.guWrong.replace("{x}", wrong.map(([x, c]) => `${this._noteName(x)} (${c}×)`).join(", ")) }) : null,
      of.kept || of.failed ? el("p", { role: "status", textContent: of.kept ? t.guKept : t.guNotKept }) : null, el("div", { className: "btns" }, keep, btn(t.guMore, () => this._mnScreen("ask"), "btn sec")))];
  }
  // the session the result can be written to: the chosen one, else the last one of this mix today
  _guEntry(of) {
    const diary = this._s.data.mixes?.find((m) => m.key === of.key)?.diary || [];
    return of.ts ? diary.find((e) => e.ts === of.ts) : [...diary].reverse().find((e) => Date.now() - Date.parse(e.ts) < KEEP_DAYS * 864e5);
  }

  // ---- in the diary ----
  _guText(e) {
    const g = e.guessed, t = this._t;
    return g ? `${t.guDiary}: ${Object.entries(g.found).sort((a, b) => b[1] - a[1]).map(([x, n]) => `${this._noteName(x)} ${t.crOf.replace("{n}", n).replace("{m}", g.rounds)}`).join(", ") || t.guNobody.replace("{m}", g.rounds)}` : "";
  }
  _guRow(m, e) {
    const t = this._t, gone = this._s.guGone, at = `data-k="${esc(m.key)}" data-ts="${esc(e.ts)}"`;
    return e.guessed ? `<button class="link" data-a="guDel" ${at}>${esc(t.guDel)}</button>` : gone?.key === m.key && gone.ts === e.ts ? `<span role="status">${esc(t.guGone)}</span> <button class="link" data-a="guBack" ${at}>${esc(t.bl_undo)}</button>` : "";
  }
  async _guSet(key, ts, guessed) {
    try {
      const { before } = await this._ws("guess_keep", { key, ts, guessed });
      this._s.guGone = guessed ? null : { key, ts, guessed: before };
      await this._reloadMixes();
    } catch (err) { this._failed(err); }
    this._render();
  }
};
