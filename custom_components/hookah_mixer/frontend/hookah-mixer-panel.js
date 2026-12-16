/* Hookah Mixer panel: plain web component, no build step. */

const TEXT = {
  de: {
    title: "Mixmaker", tabMix: "Mixer", tabShelf: "Regal", tabMixes: "Meine Mixe",
    mxRate: "Bewertung", mxFav: "Favorit", mxOpen: "Öffnen", mxDelete: "Löschen", mxOnlyFav: "Nur Favoriten", mxEmpty: "Noch keine Mixe. Erzeuge oder baue einen Mix und bewerte ihn.",
    mxHint: "Gute Bewertungen machen die Tabake und Paare eines Mixes etwas wahrscheinlicher, schlechte etwas unwahrscheinlicher. Mix and Match und die Vorschläge berücksichtigen das.",
    mxUsed: "mal erzeugt", mxGone: "nicht mehr vorhanden", pkByRating: "Bewertung",
    pickFirst: "Wähle einen Tabak, dann siehst du, was dazu passt.",
    search: "Suchen …", selected: "Auswahl", clear: "Leeren",
    srcPlaces: "Wo liegt es", srcUpTo: "bis zu", srcPlaceHint: "Bei einem Fach nennt Larder nur die Menge des ganzen Bereichs. Die Gramm sind deshalb eine Obergrenze.",
    pkSearch: "Name, Marke oder Aroma …", pkAllBrands: "Alle Marken", pkBack: "← Alle Marken", pkBrands: "Marken",
    pkCount: "Sorten", pkOnShelf: "im Regal", pkFilters: "Filter", pkReset: "Zurücksetzen", pkShelfOnly: "Nur mein Regal",
    pkCat: "Kategorie", pkBase: "Tabakblatt", pkNote: "Aroma", pkSort: "Sortierung", pkAny: "Alle", pkByName: "Name", pkByBrand: "Marke",
    pkMore: "Mehr anzeigen", pkNone: "Nichts gefunden.", pkResults: "Treffer",
    tplLabel: "Rezeptvorlage", tplNone: "Ohne Vorlage", tplAuto: "Der Mixer wählt", tplUsed: "Vorlage", tplOptional: "optional",
    tplDir: "Richtung", dir_sweet: "süß", dir_tart: "spritzig", dir_fresh: "frisch", dir_rich: "cremig und rund",
    tpl_sour: "Sour", tpl_dessert: "Dessert", tpl_long_drink: "Long Drink", tpl_berry_bowl: "Beerenschale",
    tplDesc_sour: "Süße Frucht als Basis, Zitrus als Gegenspieler, zum Schluss ein Hauch Kühle.",
    tplDesc_dessert: "Cremiges oder Gebäck als Basis, Frucht dazu, wenn es passt ein Gewürz als Akzent.",
    tplDesc_long_drink: "Tropische Basis, Zitrus dazu und etwas Kühle: lang und erfrischend.",
    tplDesc_berry_bowl: "Beeren als Basis mit Beeren, Steinobst oder Traube, optional ein Spritzer Zitrus.",
    matchBtn: "Mix and Match", matchSize: "Sorten", matchNone: "Dazu habe ich nichts Passendes gefunden.",
    fitsNow: "Passt dazu", nothingFits: "Dazu passt nichts mehr aus deinem Regal.",
    onlyShelf: "Nur mein Regal", add: "Dazu", remove: "Entfernen",
    score: "Passung", mix: "Dein Mix", grams: "Gramm gesamt", perTobacco: "Menge je Tabak",
    share: "Anteil %", resetShares: "Anteile zurücksetzen", g: "g",
    emptyShelf: "Dein Regal ist leer. Markiere im Reiter „Regal“, was du zuhause hast.",
    shelfHint: "Hier pflegst du, was du hast und welche Noten ein Tabak hat.",
    have: "Habe ich", markAll: "Alle markieren", markNone: "Keine markieren", newTobacco: "Neuer Tabak",
    brand: "Marke", name: "Sorte", notes: "Noten", base: "Tabakbasis", save: "Speichern", cancel: "Abbrechen",
    reset: "Zurücksetzen", del: "Löschen", edit: "Bearbeiten", own: "eigener Eintrag", noNotes: "keine Noten",
    errorLoad: "Daten konnten nicht geladen werden.", notesMissing: "Ohne Noten kann ich nicht bewerten.",
    base_virginia: "Virginia", base_dark: "Dark Blend", base_honey: "Honey Blend", base_other: "Sonstige", base_: "unbekannt",
    fam_citrus: "Zitrus", fam_berry: "Beeren", fam_stone_fruit: "Steinobst", fam_tropical: "Tropisch",
    fam_orchard: "Kernobst", fam_melon: "Melone", fam_grape: "Traube", fam_fresh_cool: "Frische",
    fam_cream: "Cremig", fam_bakery: "Gebäck", fam_nut_choc: "Nuss & Schoko", fam_coffee: "Kaffee",
    fam_floral: "Blumig", fam_herbal: "Kräuter & Tee", fam_spice: "Gewürz", fam_beverage: "Getränke",
    fam_candy: "Süßes",
    r_classic: "Klassiker", r_cooling_lift: "Kühle hebt die Frucht", r_sweet_tart_balance: "süß und spritzig",
    r_creamy_sweet: "cremig und süß", r_warm_spice: "warme Würze", r_floral_accent: "blumiger Akzent",
    r_good_match: "passt gut", r_okay: "geht in Ordnung", r_weak: "eher schwach", r_clash: "beißt sich",
    r_neutral: "Noten unbekannt", r_same_family: "ähnlicher Geschmack",
    w_duplicate: "Ein Tabak ist doppelt gewählt.", w_clash: "Zwei Sorten beißen sich.",
    w_two_coolants: "Zwei Kühl-Sorten: wird schnell zu viel Menthol.",
    w_one_sided: "Alle Sorten gehen in dieselbe Richtung: wirkt einseitig.",
    w_too_many_flavours: "Mehr als vier Sorten: der Geschmack verwischt.",
    w_strength_gap: "Die Stärken liegen weit auseinander.",
    w_recent_repeat: "Diese Kombi gab es vor kurzem schon.",
    role_base: "Basis", role_partner: "Partner", role_accent: "Akzent", role_fresh: "Frische",
    w_too_sweet: "Zu süß: es fehlt etwas Spritziges oder Frisches als Gegengewicht.",
    w_too_sharp: "Zu scharf: es fehlt etwas Süßes oder Rundes als Gegengewicht.",
    w_base_mix: "Dark Blend neben hellem Tabak: der dunkle überdeckt leicht den Rest.",
    srcTitle: "Quelle des Regals", srcLarder: "Bestand aus Larder lesen", srcAreas: "Bereiche", srcAll: "Alle",
    srcOk: "Larder verbunden", srcOff: "Eigenes Regal", srcUnavailable: "Larder nicht erreichbar, es gilt das eigene Regal.",
    srcNew: "ohne Noten (aus Larder)", srcNewHint: "Neue Tabake aus Larder haben noch keine Noten. Tippe auf „Bearbeiten“, um welche zu vergeben.",
    srcNoGrams: "In Larder ist keine Grammzahl hinterlegt für", srcNoGramsTail: "– die Mengenprüfung entfällt dort.",
    srcHint: "Mit mehreren Bereichen zählt die Summe. Nichts wird in Larder verändert.",
    srcStock: "Bestand", srcUnknown: "Menge unbekannt", short: "Zu wenig im Bestand", shortMissing: "es fehlen",
    imp: "Import", impTitle: "Import-Vorschau", impBack: "Abbrechen", impRead: "gelesen",
    impNew: "Neu", impChanged: "Geändert", impSame: "Unverändert (nichts zu tun)", impApply: "Übernehmen",
    impAll: "Alle", impNone: "Keine", impUnknown: "nicht erkannt", impBase: "Tabakart",
    impNoNotes: "ohne erkannte Noten", impMore: "Mehr anzeigen", impDone: "Import fertig",
    impAdded: "neu", impUpdated: "geändert", impBad: "Die Datei kann ich nicht lesen.",
    impHint: "Bei geänderten Einträgen ersetzen die Noten aus der Datei deine bisherigen (grün ist neu, rot fällt weg). Es wird nie ein Tabak gelöscht. Ohne Haken ändert sich nichts.",
    impNewHint: "Neue Tabake landen nicht im Regal. Dort markierst du, was du hast.",
    impLoading: "Vergleiche …", impEmptyChanged: "Keine Änderungen an vorhandenen Tabaken.",
  },
  en: {
    title: "Mixmaker", tabMix: "Mixer", tabShelf: "Shelf", tabMixes: "My mixes",
    mxRate: "Rating", mxFav: "Favourite", mxOpen: "Open", mxDelete: "Delete", mxOnlyFav: "Favourites only", mxEmpty: "No mixes yet. Make or generate a mix and rate it.",
    mxHint: "Good ratings make the tobaccos and pairs of a mix a bit more likely, bad ratings a bit less likely. Mix and match and the suggestions take this into account.",
    mxUsed: "times generated", mxGone: "no longer available", pkByRating: "Rating",
    pickFirst: "Pick a tobacco to see what goes with it.",
    search: "Search …", selected: "Selection", clear: "Clear",
    srcPlaces: "Where is it", srcUpTo: "up to", srcPlaceHint: "For a compartment Larder only gives the amount of the whole area, so the grams are an upper limit.",
    pkSearch: "Name, brand or flavour …", pkAllBrands: "All brands", pkBack: "← All brands", pkBrands: "Brands",
    pkCount: "tobaccos", pkOnShelf: "on shelf", pkFilters: "Filters", pkReset: "Reset", pkShelfOnly: "Only my shelf",
    pkCat: "Category", pkBase: "Leaf", pkNote: "Flavour", pkSort: "Sort", pkAny: "All", pkByName: "Name", pkByBrand: "Brand",
    pkMore: "Show more", pkNone: "Nothing found.", pkResults: "results",
    tplLabel: "Recipe template", tplNone: "No template", tplAuto: "Let the mixer choose", tplUsed: "Template", tplOptional: "optional",
    tplDir: "Direction", dir_sweet: "sweet", dir_tart: "tart", dir_fresh: "fresh", dir_rich: "creamy and round",
    tpl_sour: "Sour", tpl_dessert: "Dessert", tpl_long_drink: "Long drink", tpl_berry_bowl: "Berry bowl",
    tplDesc_sour: "Sweet fruit as the base, citrus as the counterpart, a touch of cooling at the end.",
    tplDesc_dessert: "Creamy or bakery base, fruit with it, and if it fits a spice as the accent.",
    tplDesc_long_drink: "Tropical base, citrus and some cooling: long and refreshing.",
    tplDesc_berry_bowl: "Berries as the base with berries, stone fruit or grape, optionally a squeeze of citrus.",
    matchBtn: "Mix and match", matchSize: "Flavours", matchNone: "I found nothing that fits.",
    fitsNow: "Goes well with it", nothingFits: "Nothing left on your shelf fits.",
    onlyShelf: "My shelf only", add: "Add", remove: "Remove",
    score: "Match", mix: "Your mix", grams: "Total grams", perTobacco: "Amount per tobacco",
    share: "Share %", resetShares: "Reset shares", g: "g",
    emptyShelf: "Your shelf is empty. Tick what you own in the Shelf tab.",
    shelfHint: "Manage what you own and which notes a tobacco has.",
    have: "Own it", markAll: "Tick all", markNone: "Untick all", newTobacco: "New tobacco",
    brand: "Brand", name: "Flavour", notes: "Notes", base: "Leaf base", save: "Save", cancel: "Cancel",
    reset: "Reset", del: "Delete", edit: "Edit", own: "own entry", noNotes: "no notes",
    errorLoad: "Could not load data.", notesMissing: "Without notes I cannot rate it.",
    base_virginia: "Virginia", base_dark: "Dark blend", base_honey: "Honey blend", base_other: "Other", base_: "unknown",
    fam_citrus: "Citrus", fam_berry: "Berries", fam_stone_fruit: "Stone fruit", fam_tropical: "Tropical",
    fam_orchard: "Orchard", fam_melon: "Melon", fam_grape: "Grape", fam_fresh_cool: "Fresh",
    fam_cream: "Creamy", fam_bakery: "Bakery", fam_nut_choc: "Nuts & chocolate", fam_coffee: "Coffee",
    fam_floral: "Floral", fam_herbal: "Herbs & tea", fam_spice: "Spice", fam_beverage: "Drinks",
    fam_candy: "Candy",
    r_classic: "classic", r_cooling_lift: "cooling lifts the fruit", r_sweet_tart_balance: "sweet and tart",
    r_creamy_sweet: "creamy and sweet", r_warm_spice: "warm spice", r_floral_accent: "floral accent",
    r_good_match: "good match", r_okay: "okay", r_weak: "rather weak", r_clash: "clashes",
    r_neutral: "notes unknown", r_same_family: "similar taste",
    w_duplicate: "A tobacco is chosen twice.", w_clash: "Two flavours clash.",
    w_two_coolants: "Two cooling flavours: too much menthol quickly.",
    w_one_sided: "All flavours go the same way: feels one-sided.",
    w_too_many_flavours: "More than four flavours: the taste blurs.",
    w_strength_gap: "The strengths are far apart.",
    w_recent_repeat: "This combination came up recently.",
    role_base: "Base", role_partner: "Partner", role_accent: "Accent", role_fresh: "Fresh",
    w_too_sweet: "Too sweet: it lacks something tart or fresh to balance it.",
    w_too_sharp: "Too sharp: it lacks something sweet or round to balance it.",
    w_base_mix: "Dark blend next to a light leaf: the dark one easily covers the rest.",
    srcTitle: "Shelf source", srcLarder: "Read stock from Larder", srcAreas: "Areas", srcAll: "All",
    srcOk: "Larder connected", srcOff: "Own shelf", srcUnavailable: "Larder is not reachable, your own shelf is used.",
    srcNew: "no notes yet (from Larder)", srcNewHint: "New tobaccos from Larder have no notes yet. Tap Edit to add some.",
    srcNoGrams: "Larder has no grams for", srcNoGramsTail: "– the stock check is skipped for it.",
    srcHint: "With several areas the amounts are added up. Nothing is changed in Larder.",
    srcStock: "Stock", srcUnknown: "amount unknown", short: "Not enough in stock", shortMissing: "missing",
    imp: "Import", impTitle: "Import preview", impBack: "Cancel", impRead: "read",
    impNew: "New", impChanged: "Changed", impSame: "Unchanged (nothing to do)", impApply: "Apply",
    impAll: "All", impNone: "None", impUnknown: "not recognised", impBase: "Leaf",
    impNoNotes: "no recognised notes", impMore: "Show more", impDone: "Import done",
    impAdded: "new", impUpdated: "changed", impBad: "I cannot read this file.",
    impHint: "For changed entries the notes from the file replace your current ones (green is new, red drops out). No tobacco is ever deleted. Nothing changes without a tick.",
    impNewHint: "New tobaccos are not put on your shelf. Mark what you own there.",
    impLoading: "Comparing …", impEmptyChanged: "No changes to existing tobaccos.",
  },
};

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const CSS = `
:host { display:block; height:100%; overflow:auto; background:var(--primary-background-color); color:var(--primary-text-color);
  font-family:var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
.wrap { max-width:1100px; margin:0 auto; padding:16px; box-sizing:border-box; }
h1 { font-size:22px; font-weight:500; margin:0 0 12px; }
h2 { font-size:15px; font-weight:500; margin:0 0 8px; color:var(--secondary-text-color); text-transform:uppercase; letter-spacing:.04em; }
.tabs { display:flex; gap:4px; border-bottom:1px solid var(--divider-color); margin-bottom:16px; }
.tab { padding:10px 16px; cursor:pointer; border:none; background:none; color:var(--secondary-text-color); font-size:15px;
  border-bottom:2px solid transparent; }
.tab.on { color:var(--primary-color); border-bottom-color:var(--primary-color); }
.card { background:var(--card-background-color); border-radius:12px; padding:16px; margin-bottom:16px;
  box-shadow:var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.15)); }
.grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:start; }
@media (max-width:800px) { .grid { grid-template-columns:1fr; } }
.row { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.row.sp { justify-content:space-between; }
button.btn { background:var(--primary-color); color:var(--text-primary-color,#fff); border:none; border-radius:8px; padding:8px 14px;
  font-size:14px; cursor:pointer; }
button.btn.sec { background:transparent; color:var(--primary-color); border:1px solid var(--divider-color); }
button.btn.danger { background:transparent; color:var(--error-color); border:1px solid var(--divider-color); }
button.btn:disabled { opacity:.5; cursor:default; }
input[type=text], input[type=number], select { background:var(--secondary-background-color); color:var(--primary-text-color);
  border:1px solid var(--divider-color); border-radius:8px; padding:8px 10px; font-size:14px; box-sizing:border-box; }
input[type=text].full { width:100%; }
input[type=number] { width:80px; }
.item { display:flex; align-items:center; gap:10px; padding:8px 4px; border-bottom:1px solid var(--divider-color); }
.item:last-child { border-bottom:none; }
.item .main { flex:1; min-width:0; }
.item .t { font-size:15px; }
.item .b { color:var(--secondary-text-color); font-size:12px; }
.chips { display:flex; flex-wrap:wrap; gap:4px; margin-top:4px; }
.chip { font-size:12px; padding:2px 8px; border-radius:10px; background:var(--secondary-background-color); color:var(--secondary-text-color); }
.chip.pick { cursor:pointer; padding:4px 10px; border:1px solid var(--divider-color); }
.chip.pick.on { background:var(--primary-color); color:var(--text-primary-color,#fff); border-color:var(--primary-color); }
.sel { background:var(--primary-color); color:var(--text-primary-color,#fff); padding:6px 12px; border-radius:16px; cursor:pointer; font-size:14px; }
.score { min-width:44px; text-align:center; padding:4px 8px; border-radius:8px; font-weight:600; font-size:14px; color:#fff; }
.s-hi { background:#2e7d32; } .s-mid { background:#f9a825; color:#222; } .s-lo { background:#c62828; }
.why { color:var(--secondary-text-color); font-size:12px; margin-top:2px; }
.warn { color:var(--warning-color,#e65100); font-size:13px; margin:4px 0; }
.muted { color:var(--secondary-text-color); font-size:14px; }
table { width:100%; border-collapse:collapse; }
td, th { padding:6px 4px; text-align:left; font-size:14px; border-bottom:1px solid var(--divider-color); }
td.g { font-size:20px; font-weight:600; text-align:right; white-space:nowrap; }
.fam { margin-top:10px; font-size:12px; color:var(--secondary-text-color); }
.cursor { cursor:pointer; }
.err { color:var(--error-color); }
.stars .star { font-size:20px; cursor:pointer; color:var(--divider-color); }
.stars .star.on { color:#f9a825; }
.heart { font-size:20px; cursor:pointer; color:var(--divider-color); }
.heart.on { color:#c62828; }
.tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(120px,1fr)); gap:8px; margin:10px 0; max-height:260px; overflow:auto; }
.tile { border:1px solid var(--divider-color); border-radius:10px; padding:8px 10px; cursor:pointer; background:var(--secondary-background-color); }
.tile.on { border-color:var(--primary-color); }
.tile .n { font-size:14px; font-weight:500; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.tile .c { font-size:11px; color:var(--secondary-text-color); }
.filters { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px; margin:8px 0; }
.filters label { display:flex; flex-direction:column; gap:2px; font-size:12px; color:var(--secondary-text-color); }
.filters select { width:100%; }
.chip.add { background:#2e7d32; color:#fff; } .chip.del { background:#c62828; color:#fff; text-decoration:line-through; }
.chip.unk { opacity:.6; font-style:italic; }
`;

class HookahMixerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._s = {
      tab: "mix", data: null, error: false, selected: [], sugg: [], mix: null, total: 20, shares: null, grams: null,
      onlyShelf: true, size: 3, template: "", usedTemplate: "", editing: null, matchMsg: "", imp: null, short: [], f: this._loadFilters(),
    };
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("input", (e) => this._onInput(e));
    this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._load();
  }

  get _t() { return TEXT[(this._hass?.language || "en").startsWith("de") ? "de" : "en"]; }
  get _lang() { return (this._hass?.language || "en").startsWith("de") ? "de" : "en"; }

  async _ws(type, extra = {}) { return this._hass.callWS({ type: `hookah_mixer/${type}`, ...extra }); }

  async _load() {
    try {
      const d = await this._ws("state");
      this._s.data = d;
      this._s.error = false;
      this._by = Object.fromEntries(d.tobaccos.map((t) => [t.id, t]));
      this._note = Object.fromEntries(d.notes.map((n) => [n.key, n]));
      this._s.selected = this._s.selected.filter((id) => this._by[id]);
    } catch (err) {
      this._s.error = true;
    }
    await this._refresh(false);
    this._render();
  }

  async _refresh(render = true) {
    const s = this._s;
    s.sugg = []; s.mix = null; s.grams = null;
    if (s.selected.length) {
      try {
        const r = await this._ws("suggest", { selected: s.selected, only_shelf: s.onlyShelf });
        s.sugg = r.suggestions; s.mix = r.mix;
        if (s.mix && (!s.shares || s.shares.length !== s.selected.length)) s.shares = [...s.mix.shares];
      } catch (err) { s.error = true; }
    }
    if (s.selected.length >= 2) {
      try {
        const g = await this._ws("grams", {
          ids: s.selected, total_g: Number(s.total) || 20,
          ...(s.shares && s.shares.length === s.selected.length ? { shares: s.shares } : {}),
        });
        s.grams = g.grams;
        s.short = g.short || [];
      } catch (err) { s.grams = null; s.short = []; }
    }
    if (render) this._render();
  }

  _label(id) { const t = this._by[id]; return t ? `${t.brand ? t.brand + " " : ""}${t.name}` : id; }
  _noteName(k) { return this._note?.[k]?.[this._lang] || k; }
  _chips(notes) {
    return notes.length
      ? `<div class="chips">${notes.map((n) => `<span class="chip">${esc(this._noteName(n))}</span>`).join("")}</div>`
      : `<div class="chips"><span class="chip">${esc(this._t.noNotes)}</span></div>`;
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
    if (a === "tab") { s.tab = el.dataset.v; s.editing = null; s.impMsg = ""; this._render(); }
    else if (a === "add") { if (!s.selected.includes(id) && s.selected.length < 6) { s.selected.push(id); s.shares = null; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); } }
    else if (a === "remove") { s.selected = s.selected.filter((x) => x !== id); s.shares = null; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); }
    else if (a === "clear") { s.selected = []; s.shares = null; s.matchMsg = ""; s.usedTemplate = ""; this._refresh(); }
    else if (a === "match") this._match();
    else if (a === "resetShares") { s.shares = s.mix ? [...s.mix.shares] : null; this._refresh(); }
    else if (a === "markAll" || a === "markNone") this._markAll(a === "markAll");
    else if (a === "edit") { s.editing = this._editState(this._by[id]); this._render(); }
    else if (a === "new") { s.editing = { id: null, brand: "", name: "", notes: [], base: "virginia", own: true }; this._render(); }
    else if (a === "cancel") { s.editing = null; this._render(); }
    else if (a === "note") {
      const k = el.dataset.k, n = s.editing.notes;
      s.editing.notes = n.includes(k) ? n.filter((x) => x !== k) : [...n, k];
      this._render();
    }
    else if (a === "save") this._save();
    else if (a === "delete") this._delete();
    else if (a === "area") this._setAreas(el.dataset.id);
    else if (a === "pick") this._pickAction(el);
    else if (a === "rate" || a === "fav") this._rateClick(el);
    else if (a === "openMix") {
      const m = (s.data.mixes || []).find((x) => x.key === el.dataset.k);
      if (m) { s.selected = [...m.ids]; s.shares = m.shares ? [...m.shares] : null; if (m.total_g) s.total = m.total_g; s.tab = "mix"; s.matchMsg = ""; this._refresh(); }
    }
    else if (a === "delMix") this._ws("mix_delete", { key: el.dataset.k }).then(() => this._reloadMixes());
    else if (a === "impPick") this.shadowRoot.getElementById("impfile")?.click();
    else if (a === "impCancel") { s.imp = null; this._render(); }
    else if (a === "impAll" || a === "impNone") this._impSelect(el.dataset.v, a === "impAll");
    else if (a === "impMore") { s.imp.limit += 150; this._render(); }
    else if (a === "impApply") this._impApply();
  }

  _keyIds(key) {
    const m = (this._s.data.mixes || []).find((x) => x.key === key);
    return m ? m.ids : key === this._mixKey(this._s.selected) ? this._s.selected : [];
  }

  _rateClick(el) {
    const s = this._s, key = el.dataset.k, ids = this._keyIds(key);
    if (ids.length < 2) return;
    const cur = (s.data.mixes || []).find((x) => x.key === key);
    const fromMixer = key === this._mixKey(s.selected);
    const patch = el.dataset.a === "fav" ? { favorite: !cur?.favorite } : { rating: cur?.rating === Number(el.dataset.n) ? 0 : Number(el.dataset.n) };
    this._saveMix(fromMixer ? s.selected : ids, patch, fromMixer ? s.shares : null, fromMixer ? s.total : null);
  }

  async _reloadMixes() {
    const d = await this._ws("state");
    this._s.data.mixes = d.mixes;
    this._render();
  }

  _onInput(e) {
    const id = e.target.id, s = this._s;
    if (id === "pq-mix" || id === "pq-shelf") {
      const f = s.f[id.slice(3)]; f.q = e.target.value; f.limit = 60; this._render(id);
    }
    else if (id === "ebrand") s.editing.brand = e.target.value;
    else if (id === "ename") s.editing.name = e.target.value;
    else if (id === "iq") { s.imp.q = e.target.value; s.imp.limit = 150; this._render("iq"); }
  }

  _onChange(e) {
    const t = e.target, s = this._s;
    if (t.id === "total") { s.total = Math.max(1, Math.min(500, Number(t.value) || 20)); this._refresh(); }
    else if (t.id === "size") { s.size = Number(t.value); }
    else if (t.id === "tpl") { s.template = t.value; this._render(); }
    else if (t.id === "onlyfav") { s.onlyFav = t.checked; this._render(); }
    else if (t.id === "only") { s.onlyShelf = t.checked; this._refresh(); }
    else if (t.dataset.a === "share") {
      const v = Math.max(0, Math.min(100, Number(t.value) || 0));
      if (!s.shares) return;
      s.shares[Number(t.dataset.i)] = v;
      this._refresh();
    }
    else if (t.dataset.a === "pf") this._pickChange(t);
    else if (t.dataset.a === "owned") this._setOwned([t.dataset.id], t.checked);
    else if (t.id === "ebase") s.editing.base = t.value;
    else if (t.id === "usel") { this._ws("set_source", { use_larder: t.checked }).then(() => this._load()); }
    else if (t.id === "impfile") this._impLoad(t.files?.[0]);
    else if (t.dataset.a === "impsel") {
      if (t.checked) s.imp.sel.add(t.dataset.key); else s.imp.sel.delete(t.dataset.key);
      this._render();
    }
  }

  async _impLoad(file) {
    if (!file) return;
    const s = this._s;
    let items;
    try {
      const data = JSON.parse(await file.text());
      items = Array.isArray(data) ? data : data.tobaccos;
      if (!Array.isArray(items) || !items.length) throw new Error("empty");
      items = items.map((x) => ({
        brand: String(x.brand ?? ""), name: String(x.name ?? ""),
        aromas: (x.aromas ?? x.notes ?? []).map(String), base: String(x.base ?? ""),
      }));
    } catch (err) { s.imp = { error: this._t.impBad }; this._render(); return; }
    s.imp = { loading: true, file: file.name };
    this._render();
    try {
      const r = await this._ws("import_preview", { items });
      const sel = new Set(r.items.filter((x) => x.status === "new" && x.notes.length).map((x) => x.key));
      s.imp = { file: file.name, plan: r.items, counts: r.counts, sel, q: "", limit: 150 };
    } catch (err) { s.imp = { error: this._t.impBad }; }
    this._render();
  }

  _impVisible(status) {
    const imp = this._s.imp, q = imp.q.trim().toLowerCase();
    return imp.plan.filter((x) => x.status === status && (!q || `${x.brand} ${x.name}`.toLowerCase().includes(q)));
  }

  _impSelect(status, on) {
    const imp = this._s.imp;
    for (const x of this._impVisible(status)) { if (on) imp.sel.add(x.key); else imp.sel.delete(x.key); }
    this._render();
  }

  async _impApply() {
    const imp = this._s.imp;
    const items = imp.plan.filter((x) => imp.sel.has(x.key)).map((x) => ({ brand: x.brand, name: x.name, notes: x.notes, base: x.base }));
    if (!items.length) return;
    try {
      const r = await this._ws("import_apply", { items });
      this._s.imp = null; this._s.tab = "shelf";
      this._s.impMsg = `${this._t.impDone}: ${r.added} ${this._t.impAdded}, ${r.updated} ${this._t.impUpdated}`;
      await this._load();
    } catch (err) { this._s.imp = { error: this._t.errorLoad }; this._render(); }
  }

  async _match() {
    const s = this._s;
    try {
      const r = await this._ws("mix_and_match", {
        ...(s.template ? { template: s.template } : { size: s.size }),
        ...(s.selected[0] ? { start: s.selected[0] } : {}),
      });
      if (!r.mix) { s.matchMsg = this._t.matchNone; this._render(); return; }
      s.matchMsg = "";
      s.usedTemplate = r.template || "";
      s.selected = r.mix.ids; s.shares = r.mix.shares;
      this._refresh();
    } catch (err) { s.matchMsg = this._t.errorLoad; this._render(); }
  }

  async _setAreas(id) {
    const cur = new Set(this._s.data.larder.selected);
    if (id === "") cur.clear(); else if (cur.has(id)) cur.delete(id); else cur.add(id);
    await this._ws("set_source", { areas: [...cur] });
    await this._load();
  }

  // chips for the Larder places: an area, and below it its compartments (shelf, bag, ...)
  _placeChips() {
    const L = this._s.data.larder, t = this._t;
    if (L.status !== "ok" || !L.areas.length) return "";
    const on = (id) => (L.selected.includes(id) ? "on" : "");
    const rows = L.areas.map((a) => `<div class="row" style="margin-top:4px">
        <span class="chip pick ${on(a.area_id)}" data-a="area" data-id="${esc(a.area_id)}">${esc(a.name)}</span>
        ${a.compartments.map((c) => `<span class="chip pick ${on(`${a.area_id}|${c}`)}" data-a="area" data-id="${esc(`${a.area_id}|${c}`)}">↳ ${esc(c)}</span>`).join("")}</div>`).join("");
    const hasComp = L.selected.some((x) => x.includes("|"));
    return `<div style="margin-top:8px"><div class="row"><span class="muted">${esc(t.srcPlaces)}:</span>
        <span class="chip pick ${L.selected.length ? "" : "on"}" data-a="area" data-id="">${esc(t.srcAll)}</span></div>${rows}
      <p class="muted" style="margin:6px 0 0">${esc(t.srcHint)}${hasComp ? " " + esc(t.srcPlaceHint) : ""}</p></div>`;
  }

  _sourceCard() {
    const L = this._s.data.larder, t = this._t;
    const status = L.status === "ok" ? t.srcOk : L.status === "unavailable" ? t.srcUnavailable : t.srcOff;
    const chips = this._placeChips();
    const gaps = L.no_grams.length ? `<div class="warn">${esc(t.srcNoGrams)} ${esc(L.no_grams.map((id) => this._label(id)).join(", "))} ${esc(t.srcNoGramsTail)}</div>` : "";
    const fresh = L.new ? `<div class="muted" style="margin-top:6px">${L.new} ${esc(t.srcNew)}. ${esc(t.srcNewHint)}</div>` : "";
    return `<div class="card"><div class="row sp"><h2>${esc(t.srcTitle)}</h2>
        <label class="muted"><input type="checkbox" id="usel" ${L.enabled ? "checked" : ""}> ${esc(t.srcLarder)}</label></div>
      <div class="muted ${L.status === "unavailable" ? "err" : ""}">${esc(status)}</div>${chips}${gaps}${fresh}</div>`;
  }

  async _setOwned(ids, owned) {
    await this._ws("set_owned", { ids, owned });
    await this._load();
  }

  _markAll(owned) {
    // everything the shelf list shows right now (search, brand and filters apply)
    const ids = this._pickFilter(this._s.data.tobaccos, "shelf").map((t) => t.id);
    this._setOwned(ids, owned);
  }

  _editState(t) { return { id: t.id, brand: t.brand, name: t.name, notes: [...t.notes], base: t.base || "", own: t.custom }; }

  async _save() {
    const ed = this._s.editing;
    if (!ed.name.trim()) return;
    await this._ws("save", { ...(ed.id ? { tobacco_id: ed.id } : {}), brand: ed.brand.trim(), name: ed.name.trim(), notes: ed.notes, base: ed.base });
    this._s.editing = null;
    await this._load();
  }

  async _delete() {
    const ed = this._s.editing;
    if (!ed.id) return;
    try { await this._ws("delete", { tobacco_id: ed.id }); } catch (err) { /* nothing to reset */ }
    this._s.editing = null;
    await this._load();
  }


  _loadFilters() {
    const def = () => ({ brand: "", q: "", cat: "", base: "", note: "", sort: "name", open: false, shelfOnly: false, limit: 60 });
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem("hookah_mixer_filters") || "{}"); } catch (err) { saved = {}; }
    const mk = (k) => ({ ...def(), ...(saved[k] || {}), q: "", limit: 60 });
    return { mix: mk("mix"), shelf: mk("shelf") };
  }

  _saveFilters() {
    try {
      const keep = (f) => ({ brand: f.brand, cat: f.cat, base: f.base, note: f.note, sort: f.sort, open: f.open, shelfOnly: f.shelfOnly });
      localStorage.setItem("hookah_mixer_filters", JSON.stringify({ mix: keep(this._s.f.mix), shelf: keep(this._s.f.shelf) }));
    } catch (err) { /* storage is optional */ }
  }

  // search over name, brand and the notes in both languages (so "Pfirsich" and "peach" both work)
  _hay(t) {
    return `${t.brand} ${t.name} ${t.notes.map((n) => `${this._note?.[n]?.de || ""} ${this._note?.[n]?.en || ""} ${n}`).join(" ")}`.toLowerCase();
  }

  _cats(t) {
    return new Set(t.notes.map((n) => this._note?.[n]?.family).filter(Boolean));
  }

  _pickFilter(list, ctx, ignoreBrand = false) {
    const f = this._s.f[ctx], q = f.q.trim().toLowerCase();
    const words = q ? q.split(/\s+/) : [];
    return list.filter((x) => {
      if (f.shelfOnly && !x.owned) return false;
      if (!ignoreBrand && f.brand && x.brand !== f.brand) return false;
      if (f.base && (x.base || "other") !== f.base) return false;
      if (f.note && !x.notes.includes(f.note)) return false;
      if (f.cat && !this._cats(x).has(f.cat)) return false;
      if (words.length) { const h = this._hay(x); if (!words.every((w) => h.includes(w))) return false; }
      return true;
    });
  }

  _pickSort(list, ctx) {
    const by = this._s.f[ctx].sort, cmp = (a, b) => a.localeCompare(b, this._lang);
    if (by === "rating") return [...list].sort((a, b) => this._tobaccoRating(b.id) - this._tobaccoRating(a.id) || cmp(a.name, b.name));
    return [...list].sort((a, b) => (by === "brand" ? cmp(a.brand, b.brand) || cmp(a.name, b.name) : cmp(a.name, b.name) || cmp(a.brand, b.brand)));
  }

  // search field, brand tiles and filters; returns the controls and the filtered, sorted items
  _picker(ctx, all) {
    const t = this._t, f = this._s.f[ctx];
    const items = this._pickSort(this._pickFilter(all, ctx), ctx);
    const brandBase = this._pickFilter(all, ctx, true);
    const counts = new Map();
    for (const x of brandBase) {
      const c = counts.get(x.brand) || { n: 0, own: 0 };
      c.n += 1; if (x.owned) c.own += 1;
      counts.set(x.brand, c);
    }
    const brands = [...counts.keys()].sort((a, b) => a.localeCompare(b, this._lang));
    const tile = (name, label, c, on) => `<div class="tile ${on ? "on" : ""}" data-a="pick" data-c="${ctx}" data-k="brand" data-v="${esc(name)}">
      <div class="n">${esc(label)}</div><div class="c">${c.n} (${c.own} ${esc(t.pkOnShelf)})</div></div>`;
    const total = brandBase.reduce((a, x) => ({ n: a.n + 1, own: a.own + (x.owned ? 1 : 0) }), { n: 0, own: 0 });
    const tiles = f.brand
      ? `<div class="row" style="margin:8px 0"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="brand" data-v="">${esc(t.pkBack)}</button><strong>${esc(f.brand)}</strong></div>`
      : `<div class="tiles">${tile("", t.pkAllBrands, total, false)}${brands.map((b) => tile(b, b, counts.get(b), false)).join("")}</div>`;
    const fams = [...new Set(Object.values(this._note || {}).map((n) => n.family))].filter(Boolean);
    const sel = (key, opts, cur) => `<select data-a="pf" data-c="${ctx}" data-k="${key}"><option value="">${esc(t.pkAny)}</option>${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === cur ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    const noteOpts = Object.values(this._note || {}).map((n) => [n.key, n[this._lang] || n.key]).sort((a, b) => a[1].localeCompare(b[1], this._lang));
    const active = [f.cat, f.base, f.note, f.shelfOnly, f.brand].filter(Boolean).length;
    const panel = f.open ? `<div class="filters">
        <label>${esc(t.pkCat)}${sel("cat", fams.map((x) => [x, t["fam_" + x] || x]), f.cat)}</label>
        <label>${esc(t.pkBase)}${sel("base", ["virginia", "dark", "honey", "other"].map((x) => [x, t["base_" + x]]), f.base)}</label>
        <label>${esc(t.pkNote)}${sel("note", noteOpts, f.note)}</label>
        <label>${esc(t.pkSort)}<select data-a="pf" data-c="${ctx}" data-k="sort">
          <option value="name" ${f.sort === "name" ? "selected" : ""}>${esc(t.pkByName)}</option>
          <option value="brand" ${f.sort === "brand" ? "selected" : ""}>${esc(t.pkByBrand)}</option>
          <option value="rating" ${f.sort === "rating" ? "selected" : ""}>${esc(t.pkByRating)}</option></select></label>
        <label style="flex-direction:row;align-items:center;gap:6px"><input type="checkbox" data-a="pf" data-c="${ctx}" data-k="shelfOnly" ${f.shelfOnly ? "checked" : ""}> ${esc(t.pkShelfOnly)}</label>
      </div>` : "";
    const controls = `<div class="row">
        <input type="text" class="full" style="flex:1;min-width:160px" id="pq-${ctx}" placeholder="${esc(t.pkSearch)}" value="${esc(f.q)}">
        <button class="btn sec" data-a="pick" data-c="${ctx}" data-k="open">${esc(t.pkFilters)}${active ? ` (${active})` : ""}</button>
        ${active || f.q ? `<button class="btn sec" data-a="pick" data-c="${ctx}" data-k="reset">${esc(t.pkReset)}</button>` : ""}
      </div>${panel}${tiles}<p class="muted" style="margin:4px 0">${items.length} ${esc(t.pkResults)}</p>`;
    const shown = items.slice(0, f.limit);
    const more = items.length > shown.length ? `<div class="row" style="justify-content:center;margin-top:8px"><button class="btn sec" data-a="pick" data-c="${ctx}" data-k="more">${esc(t.pkMore)}</button></div>` : "";
    return { controls, items: shown, more, empty: items.length === 0 };
  }

  _pickAction(el) {
    const ctx = el.dataset.c, k = el.dataset.k, f = this._s.f[ctx];
    if (k === "open") f.open = !f.open;
    else if (k === "reset") Object.assign(f, { brand: "", q: "", cat: "", base: "", note: "", shelfOnly: false, limit: 60 });
    else if (k === "more") f.limit += 60;
    else if (k === "brand") { f.brand = el.dataset.v; f.limit = 60; }
    this._saveFilters();
    this._render();
  }

  _pickChange(t) {
    const f = this._s.f[t.dataset.c], k = t.dataset.k;
    if (k === "shelfOnly") f.shelfOnly = t.checked; else f[k] = t.value;
    f.limit = 60;
    this._saveFilters();
    this._render();
  }


  _mixKey(ids) { return [...ids].sort().join("|"); }
  _mixEntry(ids) { return (this._s.data.mixes || []).find((m) => m.key === this._mixKey(ids)); }

  _stars(value, attrs) {
    return `<span class="stars">${[1, 2, 3, 4, 5].map((n) =>
      `<span class="star ${n <= value ? "on" : ""}" ${attrs} data-n="${n}" data-a="rate">★</span>`).join("")}</span>`;
  }

  _rateBar(ids, key) {
    const t = this._t, m = this._mixEntry(ids);
    return `<div class="row" style="margin:6px 0"><span class="muted">${esc(t.mxRate)}</span>${this._stars(m?.rating || 0, `data-k="${esc(key)}"`)}
      <span class="heart ${m?.favorite ? "on" : ""}" data-a="fav" data-k="${esc(key)}" title="${esc(t.mxFav)}">♥</span></div>`;
  }

  async _saveMix(ids, patch, shares, total) {
    const s = this._s;
    const extra = {};
    if (shares && shares.length === ids.length) extra.shares = shares;
    if (total) extra.total_g = Number(total);
    await this._ws("mix_save", { ids, ...extra, ...patch });
    const d = await this._ws("state");
    s.data.mixes = d.mixes;
    this._render();
  }

  _tobaccoRating(id) {
    const r = (this._s.data.mixes || []).filter((m) => m.rating && m.ids.includes(id)).map((m) => m.rating);
    return r.length ? r.reduce((a, b) => a + b, 0) / r.length : 0;
  }

  _renderMixes() {
    const s = this._s, t = this._t;
    const list = (s.data.mixes || []).filter((m) => m.ids.every((id) => this._by[id]) && (!s.onlyFav || m.favorite));
    const rows = list.map((m) => `<div class="item"><div class="main">
        <div class="t">${m.ids.map((id) => esc(this._label(id))).join(" + ")}</div>
        <div class="b">${m.total_g ? esc(m.total_g.toFixed(1)) + " " + esc(t.g) + " · " : ""}${m.count} ${esc(t.mxUsed)}</div>
        <div class="row">${this._stars(m.rating || 0, `data-k="${esc(m.key)}"`)}
          <span class="heart ${m.favorite ? "on" : ""}" data-a="fav" data-k="${esc(m.key)}" title="${esc(t.mxFav)}">♥</span></div></div>
        <button class="btn sec" data-a="openMix" data-k="${esc(m.key)}">${esc(t.mxOpen)}</button>
        <button class="btn sec" data-a="delMix" data-k="${esc(m.key)}" title="${esc(t.mxDelete)}">✕</button></div>`).join("");
    return `<div class="card"><p class="muted">${esc(t.mxHint)}</p>
      <label class="muted"><input type="checkbox" id="onlyfav" ${s.onlyFav ? "checked" : ""}> ${esc(t.mxOnlyFav)}</label>
      ${rows || `<p class="muted">${esc(t.mxEmpty)}</p>`}</div>`;
  }

  _renderMix() {
    const s = this._s, t = this._t;
    const sel = s.selected.map((id) => `<span class="sel" data-a="remove" data-id="${esc(id)}" title="${esc(t.remove)}">${esc(this._label(id))} ✕</span>`).join("");
    const shelfCount = s.data.tobaccos.filter((x) => x.owned).length;

    let list = "";
    if (!shelfCount && s.onlyShelf) list = `<p class="muted">${esc(t.emptyShelf)}</p>`;
    else if (!s.selected.length) {
      const pk = this._picker("mix", s.data.tobaccos.filter((x) => !s.onlyShelf || x.owned));
      list = `${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}${pk.items.map((x) => this._tobaccoRow(x, `<button class="btn sec" data-a="add" data-id="${esc(x.id)}">${esc(t.add)}</button>`)).join("")}${pk.more}`;
    } else if (s.sugg.length) {
      list = s.sugg.map((g) => {
        const x = this._by[g.id];
        const why = g.reasons.slice(0, 2).map((r) => this._reasonText(r)).join(" · ");
        return this._tobaccoRow(x, `<span class="score ${this._scoreCls(g.score)}">${g.score.toFixed(1)}</span><button class="btn sec" data-a="add" data-id="${esc(x.id)}">${esc(t.add)}</button>`, why);
      }).join("");
    } else list = `<p class="muted">${esc(t.nothingFits)}</p>`;

    const left = `<div class="card">
      <div class="row sp"><h2>${esc(t.selected)}</h2>${s.selected.length ? `<button class="btn sec" data-a="clear">${esc(t.clear)}</button>` : ""}</div>
      <div class="row">${sel || `<span class="muted">${esc(t.pickFirst)}</span>`}</div>
      <div class="row" style="margin-top:12px">
        <button class="btn" data-a="match" ${shelfCount ? "" : "disabled"}>${esc(t.matchBtn)}</button>
        <label class="muted">${esc(t.matchSize)}
          <select id="size" ${s.template ? "disabled" : ""}>${[2, 3, 4].map((n) => `<option value="${n}" ${n === s.size ? "selected" : ""}>${n}</option>`).join("")}</select></label>
      </div>${this._templateBox()}
      ${s.matchMsg ? `<div class="warn">${esc(s.matchMsg)}</div>` : ""}
    </div>
    <div class="card">
      <div class="row sp"><h2>${esc(s.selected.length ? t.fitsNow : t.tabMix)}</h2>
        <label class="muted"><input type="checkbox" id="only" ${s.onlyShelf ? "checked" : ""}> ${esc(t.onlyShelf)}</label></div>
      ${list}
    </div>`;

    let right = "";
    if (s.selected.length >= 2 && s.mix) {
      const rows = s.selected.map((id, i) => `<tr><td>${esc(this._label(id))}<span class="chip" style="margin-left:6px">${esc(t["role_" + (s.mix.roles?.[i] || "partner")])}</span>${this._chips(this._by[id].notes)}</td>
        <td><input type="number" min="0" max="100" step="1" data-a="share" data-i="${i}" value="${esc(Math.round((s.shares?.[i] ?? s.mix.shares[i]) * 10) / 10)}"></td>
        <td class="g">${s.grams ? s.grams[i].toFixed(1) : "–"} ${esc(t.g)}</td></tr>`).join("");
      const pairs = s.mix.pairs.map((p) => {
        const why = p.reasons.map((r) => this._reasonText(r)).join(" · ");
        return `<div class="why">${esc(this._label(p.a))} + ${esc(this._label(p.b))}: ${p.score.toFixed(1)} · ${esc(why)}</div>`;
      }).join("");
      right = `<div class="card">
        <div class="row sp"><h2>${esc(t.mix)}${s.usedTemplate ? ` · ${esc(t.tplUsed)}: ${esc(t["tpl_" + s.usedTemplate] || s.usedTemplate)}` : ""}</h2><span class="score ${this._scoreCls(s.mix.score)}">${s.mix.score.toFixed(1)}</span></div>
        ${this._rateBar(s.selected, this._mixKey(s.selected))}
        ${s.mix.warnings.map((w) => `<div class="warn">⚠ ${esc(t["w_" + w] || w)}</div>`).join("")}
        <div class="row" style="margin:10px 0"><label>${esc(t.grams)} <input type="number" id="total" min="1" max="500" step="1" value="${esc(s.total)}"></label>
          <button class="btn sec" data-a="resetShares">${esc(t.resetShares)}</button></div>
        ${(s.short || []).map((x) => `<div class="warn">⚠ ${esc(t.short)}: ${esc(this._label(x.id))} (${esc(t.shortMissing)} ${x.missing_g.toFixed(1)} ${esc(t.g)})</div>`).join("")}
        <table><tr><th>${esc(t.perTobacco)}</th><th>${esc(t.share)}</th><th></th></tr>${rows}</table>
        <div style="margin-top:10px">${pairs}</div>
      </div>`;
    } else if (s.selected.length === 1) {
      const x = this._by[s.selected[0]];
      right = `<div class="card"><h2>${esc(this._label(x.id))}</h2>${this._chips(x.notes)}
        ${x.notes.length ? "" : `<div class="warn">${esc(t.notesMissing)}</div>`}</div>`;
    }
    const L = s.data.larder;
    const note = L.status === "unavailable" ? `<p class="muted err" style="margin:0 0 8px">${esc(t.srcUnavailable)}</p>` : "";
    const places = L.status === "ok" && L.areas.length
      ? `<div class="card" style="padding:10px 16px">${this._placeChips()}</div>` : "";
    return `${note}${places}<div class="grid"><div>${left}</div><div>${right}</div></div>`;
  }

  // the recipe template picker: choice, and what the chosen template asks for
  _templateBox() {
    const s = this._s, t = this._t, list = s.data.templates || [];
    if (!list.length) return "";
    const opts = [["", t.tplNone], ["auto", t.tplAuto], ...list.map((x) => [x.id, t["tpl_" + x.id] || x.id])];
    const cur = list.find((x) => x.id === s.template);
    const slots = cur ? `<div class="chips" style="margin-top:8px">${cur.slots.map((sl) => `<span class="chip">${esc(t["role_" + sl.role])}: ${esc(sl.families.map((f) => t["fam_" + f] || f).join(" / "))}${sl.optional ? ` (${esc(t.tplOptional)})` : ""}</span>`).join("")}</div>
      <p class="muted" style="margin:6px 0 0">${esc(t["tplDesc_" + cur.id] || "")} ${esc(t.tplDir)}: ${esc(t["dir_" + cur.direction] || cur.direction)}.</p>` : "";
    return `<div style="margin-top:12px"><label class="muted">${esc(t.tplLabel)}
        <select id="tpl">${opts.map(([v, l]) => `<option value="${esc(v)}" ${v === s.template ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>${slots}</div>`;
  }

  _tobaccoRow(x, action, why = "") {
    return `<div class="item"><div class="main"><div class="t">${esc(x.name)}</div>
      <div class="b">${esc(x.brand)}${x.base ? " · " + esc(this._t["base_" + x.base] || x.base) : ""}</div>
      ${this._chips(x.notes)}${why ? `<div class="why">${esc(why)}</div>` : ""}</div>${action}</div>`;
  }

  _renderShelf() {
    const s = this._s, t = this._t;
    if (s.imp) return this._renderImport();
    if (s.editing) return this._renderEditor();
    const fromLarder = s.data.larder.status === "ok";
    const pk = this._picker("shelf", s.data.tobaccos);
    const items = pk.items;
    const stock = (x) => (!fromLarder || !x.owned ? "" : ` <span class="chip">${x.stock_g === null ? esc(t.srcUnknown) : (x.stock_estimate ? esc(t.srcUpTo) + " " : "") + esc(x.stock_g.toFixed(1)) + " " + esc(t.g)}</span>`);
    const rows = items.map((x) => `<div class="item">
        <input type="checkbox" data-a="owned" data-id="${esc(x.id)}" ${x.owned ? "checked" : ""} ${fromLarder ? "disabled" : ""} title="${esc(t.have)}">
        <div class="main"><div class="t">${esc(x.name)}${x.custom ? ` <span class="chip">${esc(t.own)}</span>` : ""}${stock(x)}</div>
        <div class="b">${esc(x.brand)}${x.base ? " · " + esc(t["base_" + x.base] || x.base) : ""}</div>${this._chips(x.notes)}</div>
        <button class="btn sec" data-a="edit" data-id="${esc(x.id)}">${esc(t.edit)}</button></div>`).join("");
    return `${this._sourceCard()}<div class="card"><p class="muted">${esc(t.shelfHint)}</p>
      <div class="row" style="justify-content:flex-end">
        <div class="row">${fromLarder ? "" : `<button class="btn sec" data-a="markAll">${esc(t.markAll)}</button>
        <button class="btn sec" data-a="markNone">${esc(t.markNone)}</button>`}
        <button class="btn sec" data-a="impPick">${esc(t.imp)}</button>
        <input type="file" id="impfile" accept=".json,application/json" hidden>
        <button class="btn" data-a="new">${esc(t.newTobacco)}</button></div></div>
      ${s.impMsg ? `<div class="warn" style="color:var(--primary-color)">${esc(s.impMsg)}</div>` : ""}${pk.controls}${pk.empty ? `<p class="muted">${esc(t.pkNone)}</p>` : ""}${rows}${pk.more}</div>`;
  }

  _impRow(x) {
    const t = this._t, imp = this._s.imp;
    const chips = (list, cls) => list.map((n) => `<span class="chip ${cls}">${esc(this._noteName(n))}</span>`).join("");
    let diff = "";
    if (x.status === "changed") {
      const kept = x.old_notes.filter((n) => !x.removed.includes(n));
      diff = `<div class="chips">${chips(kept, "")}${chips(x.added, "add")}${chips(x.removed, "del")}${x.base_changed
        ? `<span class="chip">${esc(t.impBase)}: ${esc(t["base_" + x.old_base] || x.old_base)} → ${esc(t["base_" + x.base] || x.base)}</span>` : ""}</div>`;
    } else {
      diff = x.notes.length ? this._chips(x.notes) : `<div class="chips"><span class="chip">${esc(t.impNoNotes)}</span></div>`;
    }
    const unk = x.unknown.length ? `<div class="chips"><span class="muted" style="font-size:12px">${esc(t.impUnknown)}:</span>${x.unknown.map((u) => `<span class="chip unk">${esc(u)}</span>`).join("")}</div>` : "";
    const base = x.status === "new" && x.base ? ` · ${esc(t["base_" + x.base] || x.base)}` : "";
    return `<div class="item"><input type="checkbox" data-a="impsel" data-key="${esc(x.key)}" ${imp.sel.has(x.key) ? "checked" : ""}>
      <div class="main"><div class="t">${esc(x.name)}</div><div class="b">${esc(x.brand)}${base}</div>${diff}${unk}</div></div>`;
  }

  _impSection(status, title, hint = "") {
    const imp = this._s.imp, t = this._t;
    const all = this._impVisible(status);
    const rows = status === "new" ? all.slice(0, imp.limit) : all;
    const more = status === "new" && all.length > rows.length
      ? `<div class="row" style="margin-top:8px"><button class="btn sec" data-a="impMore">${esc(t.impMore)} (${all.length - rows.length})</button></div>` : "";
    return `<div class="card"><div class="row sp"><h2>${esc(title)} (${all.length})</h2>
      <div class="row"><button class="btn sec" data-a="impAll" data-v="${status}">${esc(t.impAll)}</button>
      <button class="btn sec" data-a="impNone" data-v="${status}">${esc(t.impNone)}</button></div></div>
      ${hint ? `<p class="muted">${esc(hint)}</p>` : ""}${rows.map((x) => this._impRow(x)).join("") || `<p class="muted">–</p>`}${more}</div>`;
  }

  _renderImport() {
    const imp = this._s.imp, t = this._t;
    if (imp.error) return `<div class="card err">${esc(imp.error)}<div class="row" style="margin-top:12px"><button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>`;
    if (imp.loading) return `<div class="card muted">${esc(t.impLoading)}</div>`;
    const c = imp.counts;
    const head = `<div class="card"><div class="row sp"><h2>${esc(t.impTitle)}</h2>
      <div class="row"><button class="btn" data-a="impApply" ${imp.sel.size ? "" : "disabled"}>${esc(t.impApply)} (${imp.sel.size})</button>
      <button class="btn sec" data-a="impCancel">${esc(t.impBack)}</button></div></div>
      <p class="muted">${esc(imp.file)} · ${c.new + c.changed + c.same} ${esc(t.impRead)}: ${c.changed} ${esc(t.impChanged)}, ${c.new} ${esc(t.impNew)}, ${c.same} ${esc(t.impSame.split(" (")[0])}</p>
      <p class="muted">${esc(t.impHint)}</p>
      <input type="text" class="full" id="iq" placeholder="${esc(t.search)}" value="${esc(imp.q)}"></div>`;
    const changed = c.changed ? this._impSection("changed", t.impChanged) : `<div class="card muted">${esc(t.impEmptyChanged)}</div>`;
    const added = c.new ? this._impSection("new", t.impNew, t.impNewHint) : "";
    return head + changed + added;
  }

  _renderEditor() {
    const ed = this._s.editing, t = this._t, d = this._s.data;
    const byFam = {};
    d.notes.forEach((n) => (byFam[n.family] ||= []).push(n));
    const fams = d.families.filter((f) => byFam[f]).map((f) => `<div class="fam">${esc(t["fam_" + f] || f)}</div>
      <div class="chips">${byFam[f].map((n) => `<span class="chip pick ${ed.notes.includes(n.key) ? "on" : ""}" data-a="note" data-k="${esc(n.key)}">${esc(n[this._lang])}</span>`).join("")}</div>`).join("");
    const bases = d.bases.map((b) => `<option value="${b}" ${ed.base === b ? "selected" : ""}>${esc(t["base_" + b])}</option>`).join("");
    const locked = !!ed.id && !ed.own;
    return `<div class="card"><div class="row">
        <input type="text" id="ebrand" placeholder="${esc(t.brand)}" value="${esc(ed.brand)}" ${locked ? "disabled" : ""}>
        <input type="text" id="ename" placeholder="${esc(t.name)}" value="${esc(ed.name)}" ${locked ? "disabled" : ""}>
        <label class="muted">${esc(t.base)} <select id="ebase"><option value="" ${ed.base ? "" : "selected"}>${esc(t.base_)}</option>${bases}</select></label></div>
      <h2 style="margin-top:14px">${esc(t.notes)}</h2>${fams}
      <div class="row" style="margin-top:16px"><button class="btn" data-a="save">${esc(t.save)}</button>
        <button class="btn sec" data-a="cancel">${esc(t.cancel)}</button>
        ${ed.id ? `<button class="btn danger" data-a="delete">${esc(ed.own ? t.del : t.reset)}</button>` : ""}</div></div>`;
  }

  _render(focusId) {
    const s = this._s, t = this._t;
    const active = this.shadowRoot.activeElement;
    const keep = focusId || (active && active.id && /^(pq-mix|pq-shelf|iq|ebrand|ename)$/.test(active.id) ? active.id : null);
    const caret = keep && this.shadowRoot.getElementById(keep)?.selectionStart;
    const top = this.scrollTop;
    let body;
    if (s.error && !s.data) body = `<div class="card err">${esc(t.errorLoad)}</div>`;
    else if (!s.data) body = "";
    else body = s.tab === "mix" ? this._renderMix() : s.tab === "mixes" ? this._renderMixes() : this._renderShelf();
    this.shadowRoot.innerHTML = `<style>${CSS}</style><div class="wrap">
      <h1>${esc(t.title)}</h1>
      <div class="tabs"><button class="tab ${s.tab === "mix" ? "on" : ""}" data-a="tab" data-v="mix">${esc(t.tabMix)}</button>
      <button class="tab ${s.tab === "mixes" ? "on" : ""}" data-a="tab" data-v="mixes">${esc(t.tabMixes)}</button>
      <button class="tab ${s.tab === "shelf" ? "on" : ""}" data-a="tab" data-v="shelf">${esc(t.tabShelf)}</button></div>${body}</div>`;
    this.scrollTop = top;
    if (keep) {
      const el = this.shadowRoot.getElementById(keep);
      if (el) { el.focus(); if (caret != null) el.setSelectionRange(caret, caret); }
    }
  }
}

customElements.define("hookah-mixer-panel", HookahMixerPanel);
