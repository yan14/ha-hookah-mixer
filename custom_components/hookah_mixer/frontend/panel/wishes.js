// Wishes: what must not be in the mix, and the guests.
import { esc } from "./common.js";

// the families that count as fruit, as in the engine (taxonomy.py)
export const FRUIT = ["citrus", "berry", "stone_fruit", "tropical", "orchard", "melon", "grape"];

export const WishesPart = (Base) => class extends Base {
  // ---- wishes: what must not be in the mix, and who is there ----
  _loadToday() {
    try { const x = JSON.parse(localStorage.getItem("hookah_mixer_today") || "{}"); if (x.day === new Date().toDateString()) return { without: (x.without || []).map(String), wanted: (x.wanted || []).map(String), guests: (x.guests || []).map(String), passed: (x.passed || []).map(String), mood: x.mood?.words?.length ? x.mood : null }; } catch { /* starts empty */ }
    return { without: [], wanted: [], guests: [], mood: null, passed: [] };
  }
  _saveToday() { try { localStorage.setItem("hookah_mixer_today", JSON.stringify({ day: new Date().toDateString(), ...this._s.today })); } catch { /* storage is optional */ } }
  _here() { return (this._s.data?.guests || []).filter((g) => this._s.today.guests.includes(g.id)); }
  _wishes() { const s = this._s; return { without: s.today.without, wanted: s.today.wanted, guests: this._here().map((g) => g.id), ...(s.today.mood ? { mood: s.today.mood.text } : {}) }; }
  // nothing found: name the wishes that count right now
  _noMatchText(left) {
    const t = this._t, s = this._s, tpl = s.template ? this._tplName(s.template) : "";
    const now = [...new Set([...s.today.without, ...(s.data.avoid || [])])].map((w) => t.wishNot.replace("{x}", this._wishName(w)));
    now.push(...this._here().map((g) => g.name), ...(s.today.mood?.words || []).map((w) => this._moodName(w)), ...(tpl ? [tpl] : []));
    const places = this._places(), here = s.data.tobaccos.filter((x) => x.owned && x.notes.length).length;
    if (places.length) now.push(t.onlyAt.replace("{x}", places.join(", ")));
    if (here < 2) return (places.length ? t.fewThere.replace("{x}", places.join(", ")) : t.fewHere).replace("{n}", here);
    const kept = this._locks(), fixed = kept.length ? ` ${(kept.length > 1 ? t.matchFixedN : t.matchFixed).replace("{x}", kept.map((id) => this._label(id)).join(", "))}` : "";
    return now.length ? `${s.size > 2 && !tpl ? t.matchNoneW : t.matchNoneTwo} ${left == null ? "" : `${left === 1 ? t.matchLeft1 : t.matchLeft.replace("{n}", left)} `}${t.matchNow} ${now.join(", ")}.${fixed}` : t.matchNone + fixed;
  }
  // the names of the places that count, when it is not all of them
  _places() {
    const L = this._s.data.larder;
    return L.status !== "ok" ? [] : L.selected.map((id) => { const [area, part] = id.split("|"); return part || L.areas.find((x) => x.area_id === area)?.name || area; });
  }
  // the message with what helps: take the wishes of today back, or let all places count again
  _matchNote(more = "") {
    const s = this._s, t = this._t, w = s.today;
    if (!s.matchMsg) return "";
    const wishes = w.without.length + w.wanted.length + w.guests.length || w.mood || s.template;
    const acts = `${wishes ? `<button class="btn sec" data-a="wishClear"><ha-icon icon="mdi:filter-remove-outline"></ha-icon>${esc(t.wishClear)}</button>` : ""}${this._places().length ? `<button class="btn sec" data-a="area" data-id="">${esc(t.allPlaces)}</button>` : ""}${more}`;
    return `<div class="warn" id="matchmsg" role="status">${esc(s.matchMsg)}${acts ? `<div class="row" style="margin-top:6px">${acts}</div>` : ""}</div>`;
  }
  _wishing() { const x = this._wishes(); return x.without.length + x.wanted.length + x.guests.length + (this._s.data.avoid || []).length > 0; }
  _wishName(w) { return w.startsWith("fam:") ? this._t.wishAll.replace("{x}", this._t["fam_" + w.slice(4)] || w.slice(4)) : this._noteName(w); }
  // the same rule as in the engine (wishes.py)
  _wishHits(notes, wishes) {
    return notes.filter((n) => wishes.some((w) => (w === "fam:fruit" ? FRUIT.includes(this._note?.[n]?.family) : w.startsWith("fam:") ? this._note?.[n]?.family === w.slice(4) : n === w || n.endsWith(`_${w}`) || (w === "mint" && ["spearmint", "peppermint", "menthol"].includes(n)))));
  }
  _wishChips(list, field) {
    return list.map((w) => { const label = this._t.wishDel.replace("{x}", this._wishName(w)); return `<button class="chip pick wish" data-a="wishDel" data-f="${field}" data-v="${esc(w)}" aria-label="${esc(label)}" title="${esc(label)}">${esc(this._wishName(w))} <ha-icon icon="mdi:close"></ha-icon></button>`; }).join("");
  }
  _wishPick(list, field, label) {
    const d = this._s.data, t = this._t, opt = (v, text) => (list.includes(v) ? "" : `<option value="${esc(v)}">${esc(text)}</option>`);
    const groups = d.families.map((f) => {
      const notes = d.notes.filter((n) => n.family === f).sort((a, b) => a[this._lang].localeCompare(b[this._lang], this._lang)), name = t["fam_" + f] || f;
      return notes.length ? `<optgroup label="${esc(name)}">${opt(`fam:${f}`, t.wishAll.replace("{x}", name))}${notes.map((n) => opt(n.key, n[this._lang])).join("")}</optgroup>` : "";
    }).join("");
    return `<select class="wishsel" data-a="wishAdd" data-f="${field}" aria-label="${esc(label)}"><option value="">${esc(label)}</option>${opt("fam:fruit", t.wishAll.replace("{x}", t.fam_fruit))}${groups}</select>`;
  }
  _wishList(field) { const s = this._s; return field === "today" ? s.today.without : field === "wanted" ? s.today.wanted : field === "avoid" ? s.data.avoid : s.gd[field]; }
  async _wishSet(field, list) {
    const s = this._s;
    if (field === "today" || field === "wanted") {
      const [on, off] = field === "today" ? ["without", "wanted"] : ["wanted", "without"];
      s.today[on] = list; s.today[off] = s.today[off].filter((x) => !list.includes(x));
      this._saveToday(); s.matchMsg = ""; s.swap = null; await this._refresh(); return;
    }
    if (field === "avoid") {
      try { s.data.avoid = (await this._ws("set_avoid", { avoid: list })).avoid; } catch (err) { this._failed(err); }
      await this._refresh();
      return;
    }
    s.gd[field] = list;
    const other = field === "likes" ? "dislikes" : "likes";
    s.gd[other] = s.gd[other].filter((x) => !list.includes(x));
    this._render();
  }

  _wishBox() {
    const s = this._s, t = this._t, never = s.data.avoid || [], guests = s.data.guests || [];
    return `<div class="wishes"><div class="row"><span class="muted">${esc(t.wantToday)}</span>${this._wishChips(s.today.wanted, "wanted")}${this._wishPick(s.today.wanted, "wanted", t.wantAdd)}</div>
      <div class="row"><span class="muted">${esc(t.wishToday)}</span>${this._wishChips(s.today.without, "today")}${this._wishPick(s.today.without, "today", t.wishAdd)}</div>
      <div class="row">${guests.length ? `<span class="muted">${esc(t.wishWho)}</span>${guests.map((g) => { const on = s.today.guests.includes(g.id); return `<button class="chip pick ${on ? "on" : ""}" data-a="guestHere" data-id="${esc(g.id)}" aria-pressed="${on}">${esc(g.name)}</button>`; }).join("")}`
        : ""}${s.gd?.here ? "" : `<button class="chip pick gnew" data-a="guestNew" data-v="here"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.guestNew)}</button>`}</div>${s.gd?.here ? this._guestForm() : ""}
      ${never.length ? `<div class="row"><span class="muted">${esc(t.wishNever)} ${esc(never.map((w) => this._wishName(w)).join(", "))}</span><button class="link" data-a="moreItem" data-v="guests">${esc(t.wishEdit)}</button></div>` : ""}</div>`;
  }

  // does the mix suit the wishes? Chosen by hand anything may be in it, so say it
  _wishNotes(ids) {
    const s = this._s, t = this._t, names = (wishes) => [...new Set(ids.flatMap((id) => this._wishHits(this._by[id].notes, wishes)))].map((n) => this._noteName(n)).join(", ");
    const out = [this._moodNotes(ids)], no = names([...s.today.without, ...(s.data.avoid || [])]);
    if (no) out.push(`<div class="warn">⚠ ${esc(t.wUnwanted.replace("{n}", no))}</div>`);
    for (const g of this._here()) { const n = names(g.dislikes); if (n) out.push(`<div class="warn">⚠ ${esc(t.wDisliked.replace("{x}", g.name).replace("{n}", n))}</div>`); }
    for (const g of this._here()) { const n = names(g.likes); if (n) out.push(`<div class="glad"><ha-icon icon="mdi:emoticon-happy-outline"></ha-icon>${esc(t.wLiked.replace("{x}", g.name).replace("{n}", n))}</div>`); }
    const got = names(s.today.wanted);
    if (got) out.push(`<div class="glad"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(t.wantGot.replace("{n}", got))}</div>`);
    if (ids.length < 2) return out.join("");
    // what was promised and did not work out, and why
    const why = (wishes) => (this._couldBe(wishes) ? t.wantClash : t.wantNowhere);
    for (const w of s.today.wanted) if (!names([w])) out.push(`<div class="warn">${esc(t.wantMiss.replace("{n}", this._wishName(w)))} ${esc(why([w]))}</div>`);
    for (const g of this._here()) if (g.likes.length && !names(g.likes)) out.push(`<div class="warn">${esc(t.guestMiss.replace("{x}", g.name).replace("{n}", g.likes.map((w) => this._wishName(w)).join(", ")))} ${esc(why(g.likes))}</div>`);
    return out.join("");
  }
  // is there a tobacco on the shelf with one of these flavours that nobody minds?
  _couldBe(wishes) {
    const s = this._s, no = [...s.today.without, ...(s.data.avoid || []), ...this._here().flatMap((g) => g.dislikes)];
    return s.data.tobaccos.some((x) => x.owned && this._wishHits(x.notes, wishes).length && !this._wishHits(x.notes, no).length);
  }
  _likedBy(x) { return this._here().filter((g) => this._wishHits(x.notes, g.likes).length).map((g) => g.name).join(", "); }

  // the same form on the page of the guests and right in the mixer
  _guestForm() {
    const s = this._s, t = this._t, gd = s.gd;
    const part = (field, title, label) => `<h3>${esc(title)}</h3><div class="row">${this._wishChips(gd[field], field)}${this._wishPick(gd[field], field, label)}</div>`;
    return `<div class="gedit"><input type="text" class="full" id="gname" maxlength="40" placeholder="${esc(t.guestName)}" aria-label="${esc(t.guestName)}" value="${esc(gd.name)}">
        ${part("likes", t.guestLikes, t.guestAddLike)}${part("dislikes", t.guestDislikes, t.guestAddDislike)}${s.gMsg ? `<div class="warn" role="status">${esc(s.gMsg)}</div>` : ""}
        <div class="row" style="margin-top:14px"><button class="btn" data-a="guestSave"><ha-icon icon="mdi:content-save-outline"></ha-icon>${esc(t.save)}</button><button class="btn sec" data-a="guestCancel"><ha-icon icon="mdi:close"></ha-icon>${esc(t.cancel)}</button>
        ${gd.id ? `<button class="btn danger" data-a="guestDel" data-id="${esc(gd.id)}"><ha-icon icon="mdi:delete-outline"></ha-icon>${esc(t.del)}</button>` : ""}</div></div>`;
  }
  _renderGuests() {
    const s = this._s, t = this._t, gd = s.gd, list = s.data.guests || [];
    const never = `<div class="card"><h2>${esc(t.wishNever)}</h2><p class="muted">${esc(t.neverHint)}</p><div class="row">${this._wishChips(s.data.avoid, "avoid")}${this._wishPick(s.data.avoid, "avoid", t.neverAdd)}</div></div>`;
    const edit = gd ? this._guestForm() : "";
    const says = (g) => [g.likes.length ? `${t.guestLikes} ${g.likes.map((w) => this._wishName(w)).join(", ")}` : "", g.dislikes.length ? `${t.guestDislikes} ${g.dislikes.map((w) => this._wishName(w)).join(", ")}` : ""].filter(Boolean);
    const rows = list.filter((g) => g.id !== gd?.id).map((g) => `<div class="item"><div class="main"><div class="t">${esc(g.name)}</div>${(says(g).length ? says(g) : [t.guestEmpty]).map((x) => `<div class="b">${esc(x)}</div>`).join("")}</div>
      <button class="btn sec" data-a="guestEdit" data-id="${esc(g.id)}"><ha-icon icon="mdi:pencil-outline"></ha-icon>${esc(t.edit)}</button></div>`).join("");
    return `${this._back()}<div class="ptitle"><h1>${esc(t.moreGuests)}</h1></div><div class="card"><h2>${esc(t.guestsTitle)}</h2><p class="muted">${esc(t.guestsHint)}</p>${edit}${rows}
      ${gd ? "" : `<div class="row" style="margin-top:12px"><button class="btn" data-a="guestNew"><ha-icon icon="mdi:plus"></ha-icon>${esc(t.guestNew)}</button></div>`}</div>${never}`;
  }
  async _guestSave() {
    const s = this._s, gd = s.gd;
    try {
      const r = await this._ws("guest_save", { ...(gd.id ? { guest_id: gd.id } : {}), name: gd.name, likes: gd.likes, dislikes: gd.dislikes });
      if (gd.here) { s.today.guests = [...new Set([...s.today.guests, r.guest.id])]; s.matchMsg = ""; s.swap = null; this._saveToday(); } // added in the mixer: then this guest is there
      s.gd = null; s.gMsg = "";
      await this._load();
    } catch { s.gMsg = this._t.guestErr; this._render(); }
  }
  async _guestDelete(id) {
    const s = this._s, g = s.data.guests.find((x) => x.id === id);
    if (!g || !window.confirm(this._t.guestDelQ.replace("{x}", g.name))) return;
    if (!(await this._change("guest_delete", { guest_id: id }, async () => {}))) return;
    s.gd = null; s.today.guests = s.today.guests.filter((x) => x !== id); this._saveToday();
    await this._load();
  }
};
