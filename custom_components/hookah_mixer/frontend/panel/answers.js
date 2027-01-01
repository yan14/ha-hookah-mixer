// How was it for everybody? Guests give stars on this device, without names and apart from your own.
import { esc } from "./common.js";

const SAID = ["strong", "mild", "fresh", "sweet"], FEW = 3, ASK_DAYS = 7;
const total = (g) => (g ? g.stars.reduce((a, b) => a + b, 0) : 0);

export const AnswersPart = (Base) => class extends Base {
  // the answers of some sessions together; with few of them there is no average, that would tell who said what
  _gsText(list) {
    const t = this._t, n = list.reduce((a, g) => a + total(g), 0);
    if (!n) return "";
    if (n < FEW) return (n === 1 ? t.gsFew1 : t.gsFew).replace("{n}", n);
    const said = SAID.map((w) => [w, list.reduce((a, g) => a + (g?.said[w] || 0), 0)]).filter(([, x]) => x).map(([w, x]) => `${t[`gs_${w}`]} (${x}×)`);
    return [t.gsMean.replace("{x}", this._num(this._gsMean(list), 1)).replace("{n}", n), ...said].join(", ");
  }
  _gsMean(list) { const n = list.reduce((a, g) => a + total(g), 0); return n < FEW ? 0 : list.reduce((a, g) => a + (g ? g.stars.reduce((x, c, i) => x + c * (i + 1), 0) : 0), 0) / n; }
  _gsOfMix(m) { return this._gsText((m.diary || []).map((e) => e.guests)); }
  _gsLately() { const from = Date.now() - ASK_DAYS * 864e5; return (this._s.data.mixes || []).flatMap((m) => (m.diary || []).map((e) => ({ m, e }))).filter((x) => Date.parse(x.e.ts) > from).sort((a, b) => Date.parse(b.e.ts) - Date.parse(a.e.ts)); }

  // under a session in the diary
  _gsRow(m, e) {
    const s = this._s, t = this._t, at = `data-k="${esc(m.key)}" data-ts="${esc(e.ts)}"`, gone = s.gsGone && s.gsGone.key === m.key && s.gsGone.ts === e.ts;
    const ask = Date.now() - Date.parse(e.ts) < ASK_DAYS * 864e5 ? `<button class="link" data-a="gsAsk" ${at}>${esc(t.gsAsk)}</button>` : "";
    const del = e.guests ? `<button class="link" data-a="gsDel" ${at}>${esc(t.gsDel)}</button>` : gone ? `<span role="status">${esc(t.gsGone)}</span> <button class="link" data-a="gsBack" ${at}>${esc(t.bl_undo)}</button>` : "";
    const blind = ask ? `<button class="link" data-a="guStart" ${at}>${esc(t.guBtn)}</button>` : "", more = this._guRow(m, e);
    return ask || del || more ? `<span class="gsrow">${ask}${blind}${del}${more}</span>` : "";
  }
  // on the page of the menu: the host chooses the session, nothing is guessed
  _gsCard() {
    const t = this._t, list = this._gsLately().slice(0, 5);
    return `<div class="card" id="gscard"><h2>${esc(t.gsTitle)}</h2>${this._guNote()}<p class="muted">${esc(list.length ? t.gsHint : t.gsNone)}</p>${list.map(({ m, e }) => `<div class="statrow wrapit"><span class="n"><b>${esc(this._mixName(m))}</b><br><span class="muted">${esc([this._date(e.ts), this._gsText([e.guests])].filter(Boolean).join(". "))}</span></span><span class="row"><button class="btn sec" data-a="gsAsk" data-k="${esc(m.key)}" data-ts="${esc(e.ts)}" aria-label="${esc(`${t.gsAsk}: ${this._mixName(m)}`)}"><ha-icon icon="mdi:tablet"></ha-icon>${esc(t.gsAsk)}</button><button class="btn sec" data-a="guStart" data-k="${esc(m.key)}" data-ts="${esc(e.ts)}" aria-label="${esc(`${t.guBtn}: ${this._mixName(m)}`)}"><ha-icon icon="mdi:eye-off-outline"></ha-icon>${esc(t.guBtn)}</button></span></div>`).join("")}<p class="muted">${esc(t.guHint)}</p></div>`;
  }
  // with the statistics
  _gsStats() {
    const t = this._t, all = (this._s.data.mixes || []).map((m) => ({ m, list: (m.diary || []).map((e) => e.guests) })), some = all.filter((x) => x.list.some(Boolean));
    if (!some.length) return "";
    const best = some.map((x) => ({ ...x, mean: this._gsMean(x.list) })).filter((x) => x.mean).sort((a, b) => b.mean - a.mean).slice(0, 5);
    return `<div class="card" id="gsstats"><h2>${esc(t.gsStats)}</h2>${best.length ? best.map((x) => `<div class="statrow"><span class="n">${esc(this._mixName(x.m))}<br><span class="muted">${esc(this._gsText(x.list))}</span></span></div>`).join("") : `<p class="muted">${esc(t.gsStatsFew)}</p>`}
      <label class="setrow" style="margin-top:8px"><span>${esc(t.gsCount)}<small>${esc(t.gsCountHint)}</small></span><input type="checkbox" id="gscount" ${this._s.data.guests_count ? "checked" : ""}></label></div>`;
  }

  // what a guest reads: the name on the menu, else flavours; never your own name for the mix or the tobaccos
  _gsShown(m) {
    const item = this._mn().items.find((x) => this._mixKey(x.ids) === this._mixKey(m.ids) && x.name), notes = {};
    m.ids.forEach((id, i) => (this._by[id]?.notes || []).forEach((n, at) => { notes[n] = (notes[n] || 0) + (m.shares?.[i] ?? 1) / (1 + at / 2); }));
    return { name: item?.name || "", notes: Object.keys(notes).sort((a, b) => notes[b] - notes[a]).slice(0, 4) };
  }
  _gsScreen(what, el, btn, mid) {
    const t = this._t, ref = this._mnOf, m = this._s.data.mixes.find((x) => x.key === ref.key), shown = m ? this._gsShown(m) : { name: "", notes: [] }, name = this._mnTitle(shown);
    if (what === "thanks") return [mid(el("h1", { textContent: ref.failed ? t.gsFailed : t.gsThanks }), btn(t.mnNext, () => this._mnScreen("ask")))];
    const answer = { stars: 0, said: new Set() }, send = btn(t.gsSend, () => this._gsSend(answer));
    send.disabled = true;
    const stars = el("div", { className: "stars", role: "group" }), words = el("div", { className: "btns" });
    stars.setAttribute("role", "group"); stars.setAttribute("aria-label", t.gsStars);
    const draw = () => {
      [...stars.children].forEach((b, i) => { b.classList.toggle("on", i < answer.stars); b.textContent = i < answer.stars ? "★" : "☆"; b.setAttribute("aria-pressed", String(i + 1 === answer.stars)); });
      [...words.children].forEach((b) => { const on = answer.said.has(b.value); b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); });
      send.disabled = !answer.stars;
    };
    for (let i = 1; i <= 5; i++) { const b = btn("☆", () => { answer.stars = i; draw(); }, "star"); b.setAttribute("aria-label", i === 1 ? t.gsStar1 : t.gsStarN.replace("{n}", i)); stars.append(b); }
    for (const w of SAID) {
      const b = btn(t[`gs_${w}`], () => { if (answer.said.has(w)) answer.said.delete(w); else { answer.said.add(w); if (w === "strong") answer.said.delete("mild"); if (w === "mild") answer.said.delete("strong"); } draw(); }, "word");
      b.value = w; words.append(b);
    }
    draw();
    return [mid(el("p", { className: "soft", textContent: t.gsQuestion }), el("h1", { textContent: name }), shown.name || shown.notes.length > 2 ? el("p", { textContent: this._mnFlavours(shown) }) : null, stars, el("p", { className: "soft", textContent: t.gsWords }), words, el("div", { className: "btns" }, send, btn(t.gsSkip, () => this._mnScreen("ask"), "btn sec")), el("p", { className: "soft", textContent: t.gsPrivate }))];
  }
  async _gsSend(answer) {
    if (this._mnSending || !answer.stars) return;
    this._mnSending = true;
    const { key, ts } = this._mnOf;
    let failed = false;
    try { await this._ws("guest_said", { key, ts, stars: answer.stars, said: [...answer.said] }); } catch { failed = true; }
    this._mnSending = false;
    if (this._mnOf) { this._mnOf.failed = failed; this._mnScreen("thanks"); }
  }

  async _gsSet(key, ts, answers) {
    const s = this._s;
    try {
      const { before } = await this._ws("guests_set", { key, ts, answers });
      s.gsGone = answers ? null : { key, ts, answers: before };
      await this._reloadMixes();
    } catch (err) { this._failed(err); }
    this._render();
  }
  _answersAction(a, el) {
    const { k, ts } = el.dataset;
    if (a === "gsAsk") this._mnShow({ key: k, ts: ts || this._s.data.mixes.find((m) => m.key === k)?.diary.at(-1)?.ts });
    else if (a === "gsDel") this._gsSet(k, ts, null);
    else if (a === "gsBack" && this._s.gsGone) this._gsSet(k, ts, this._s.gsGone.answers);
  }
  _answersChange(el) { this._ws("guests_count", { on: el.checked }).then((r) => { this._s.data.guests_count = r.guests_count; this._load(); }).catch((err) => this._failed(err)); }
};
