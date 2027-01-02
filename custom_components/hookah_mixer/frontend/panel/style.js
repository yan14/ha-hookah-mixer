// The styles of the dashboard.

export const CSS = `
:host { position:relative; display:flex; flex-direction:column; min-height:100vh; min-height:100dvh; background:var(--mx-bg); color:var(--mx-fg);
  font-family:Outfit, var(--paper-font-body1_-_font-family, Roboto), sans-serif; --mx-radius:24px; --mx-gap:14px; overflow-x:clip;
  --mx-bg:#EFEAF5; --mx-card:#FBF9FD; --mx-fg:#2A1B3D; --mx-mute:#665779; --mx-soft:#E9E2F1; --mx-line:rgba(42,27,61,.14); --mx-track:rgba(42,27,61,.13);
  --mx-accent:#7A4E0E; --mx-btn:#3B2357; --mx-btnfg:#FFFFFF; --mx-low:#B0265A;
  --primary-background-color:var(--mx-bg); --card-background-color:var(--mx-card); --primary-text-color:var(--mx-fg); --secondary-text-color:var(--mx-mute);
  --primary-color:var(--mx-btn); --text-primary-color:var(--mx-btnfg); --divider-color:var(--mx-line); --secondary-background-color:var(--mx-soft);
  --warning-color:#9A4300; --error-color:#B3261E; --success-color:#2E7D32; color-scheme:light; }
:host(.dark) { --mx-bg:#1A1026; --mx-card:#2A1D3F; --mx-fg:#F4EEFA; --mx-mute:#B9ABCB; --mx-soft:#3A2B52; --mx-line:rgba(255,255,255,.14); --mx-track:rgba(255,255,255,.15);
  --mx-accent:#EBC06E; --mx-btn:#EBC06E; --mx-btnfg:#2A1B3D; --mx-low:#FF8DB2; --warning-color:#FFB37A; --error-color:#FF9A92; --success-color:#7CCB80; color-scheme:dark; }
button, input, select, textarea { font-family:inherit; }
* { box-sizing:border-box; }
.bar { position:sticky; top:0; z-index:5; display:flex; align-items:center; gap:4px; height:56px; padding:0 12px 0 4px;
  color:var(--mx-fg); }
:host(.moved) .bar { background:color-mix(in srgb, var(--mx-bg) 82%, transparent); backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px); }
.bar.wide { padding-left:16px; }
.bar h1 { font-size:20px; font-weight:500; margin:0; flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.menu { width:48px; height:48px; border:none; background:none; border-radius:50%; cursor:pointer; color:inherit; display:flex; align-items:center; justify-content:center; }
.menu:hover { background:var(--mx-soft); }
.menu svg { width:24px; height:24px; fill:currentColor; }
.wrap { position:relative; z-index:1; max-width:1100px; width:100%; box-sizing:border-box; flex:1 0 auto; margin:0 auto; padding:var(--mx-gap); }
h2 { font-size:19px; font-weight:600; margin:0; color:var(--primary-text-color); }
h2 small { font-weight:400; color:var(--secondary-text-color); font-size:13px; }
.nav { position:sticky; bottom:0; z-index:5; display:flex; flex:none; background:color-mix(in srgb, var(--mx-card) 88%, transparent); backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px); padding-bottom:env(safe-area-inset-bottom); }
.tab { flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px; padding:8px 4px 10px; cursor:pointer;
  border:none; background:none; color:var(--secondary-text-color); font-size:12px; font-weight:500; position:relative; min-height:56px; }
.tab:hover { background:var(--mx-soft); }
.tab.on { color:var(--mx-accent); font-weight:600; }
.mgroup { padding:0; overflow:hidden; }
.mgroup h3 { margin:0; padding:10px 14px; font-size:14px; font-weight:500; color:var(--secondary-text-color); border-bottom:1px solid var(--mx-line); }
.mrow { display:flex; align-items:center; gap:12px; width:100%; box-sizing:border-box; padding:14px; background:none; border:none; border-bottom:1px solid var(--mx-line); color:var(--primary-text-color); font:inherit; font-size:15px; cursor:pointer; text-align:left; }
.mrow:last-child { border-bottom:none; }
.mrow:hover { background:var(--mx-soft); }
.mrow ha-icon { color:var(--mx-accent); }
.mrow .go { margin-left:auto; color:var(--secondary-text-color); } .mrow { text-decoration:none; } .mrow > span:not(.tin) { min-width:0; overflow-wrap:anywhere; } .mrow small { display:block; color:var(--mx-mute); font-size:13px; } .mrow .num { min-width:22px; margin-left:auto; padding:1px 6px; border-radius:11px; background:var(--mx-soft); font-size:13px; text-align:center; } .mrow .num + .go { margin-left:0; } .mrow ha-icon, .mrow .tin { flex:none; } .mrow .tin { width:24px; height:24px; }
.back { margin-bottom:8px; }
.why > b { display:block; margin-top:8px; }
.pack { margin:4px 0; display:flex; gap:10px; }
.pack img { width:48px; height:48px; object-fit:contain; border-radius:6px; background:#fff; flex:none; }
.tbar { display:flex; align-items:center; gap:10px; margin:4px 0; }
.tbar .tn { flex:none; width:150px; }
.tbar .tt { flex:1; height:10px; border-radius:6px; background:var(--mx-soft); overflow:hidden; }
.tbar .tf { display:block; height:100%; border-radius:6px; }
.tbar .tf.up { background:var(--success-color,#2e7d32); }
.tbar .tf.down { background:var(--error-color,#c62828); }
.tbar .tm { flex:none; width:32px; text-align:right; font-size:12px; }
.tab ha-icon { --mdc-icon-size:24px; width:24px; height:24px; }
.btn ha-icon { --mdc-icon-size:18px; width:18px; height:18px; }
.card { background:var(--card-background-color); border-radius:var(--mx-radius); padding:16px; margin-bottom:var(--mx-gap);
  min-width:0; }
.card > .row.sp:first-child { margin-bottom:10px; }
.grid { display:grid; grid-template-columns:minmax(0,1.1fr) minmax(0,1fr); gap:0 var(--mx-gap); align-items:start; }
.grid > div { min-width:0; }
@media (max-width:860px) { .grid { grid-template-columns:minmax(0,1fr); } .wrap { padding:12px; } }
.row { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.row.sp { justify-content:space-between; }
button.btn { display:inline-flex; align-items:center; justify-content:center; gap:6px; min-height:40px; background:var(--primary-color); color:var(--text-primary-color,#fff); border:1px solid transparent;
  border-radius:999px; padding:8px 16px; font-size:14px; font-weight:500; cursor:pointer; }
button.btn.sec { background:var(--mx-soft); color:var(--mx-fg); }
button.btn.sec:hover { background:color-mix(in srgb, var(--mx-soft) 82%, var(--mx-fg)); }
button:focus-visible, .chip:focus-visible, input[type=range]:focus-visible { outline:3px solid var(--mx-accent); outline-offset:2px; }
button.btn.danger { background:var(--mx-soft); color:var(--error-color); }
button.btn:disabled { opacity:.5; cursor:default; }
input[type=text], input[type=number], select { background:var(--mx-soft); color:var(--primary-text-color);
  border:1px solid transparent; border-radius:14px; padding:9px 12px; font-size:16px; max-width:100%; }
input:focus, select:focus { outline:2px solid var(--primary-color); outline-offset:-1px; }
input[type=text].full { width:100%; }
input[type=number] { width:76px; }
.item { display:flex; align-items:center; gap:12px; padding:10px 2px; border-bottom:1px solid var(--mx-line); }
.item.wrapit { flex-wrap:wrap; }
.item .full { flex:1 0 100%; }
.item:last-child { border-bottom:none; }
.item .main { flex:1; min-width:0; }
.item .t { font-size:15px; font-weight:500; overflow-wrap:anywhere; }
.item .b { display:flex; align-items:center; gap:6px; color:var(--secondary-text-color); font-size:12px; margin-top:1px; }
.item .act { display:flex; align-items:center; gap:8px; flex:none; }
.leaf { width:10px; height:10px; border-radius:50%; flex:none; background:var(--secondary-text-color); }
.leaf.virginia { background:#d9a520; } .leaf.dark { background:#6d4c41; } .leaf.honey { background:#f08c00; } .leaf.other { background:#90a4ae; }
.bkrow { display:grid; grid-template-columns:minmax(0,1fr) 56px 56px; gap:8px; padding:4px 0; }
.bkrow > :nth-child(n+2) { text-align:right; }
.chips { display:flex; flex-wrap:wrap; gap:4px; margin-top:6px; }
.chip { font-size:12px; line-height:18px; padding:1px 9px; border-radius:999px; background:var(--mx-soft); color:var(--secondary-text-color); }
.chip.fc { --h:0; background:color-mix(in srgb, hsl(var(--h) 65% 50%) 20%, var(--card-background-color));
  border:1px solid color-mix(in srgb, hsl(var(--h) 65% 50%) 35%, transparent); color:var(--primary-text-color); line-height:16px; }
.chip.pick { cursor:pointer; padding:7px 14px; border:none; font-size:14px; line-height:18px; background:var(--mx-soft); color:var(--mx-fg); }
.chip.pick.on { background:var(--mx-btn); color:var(--mx-btnfg); font-weight:500; }
.score { min-width:46px; text-align:center; padding:4px 10px; border-radius:999px; font-weight:600; font-size:14px; color:#fff; flex:none; }
.score.big { font-size:22px; padding:6px 16px; }
.s-hi { background:#2e7d32; } .s-mid { background:#f9a825; color:#222; } .s-lo { background:#c62828; }
.why { color:var(--secondary-text-color); font-size:12px; margin-top:4px; }
.warn { color:var(--warning-color,#e65100); font-size:13px; margin:6px 0; }
.muted { color:var(--secondary-text-color); font-size:14px; }
.ptitle { padding:10px 6px 14px; } .ptitle h1 { font-size:34px; line-height:1.1; font-weight:600; letter-spacing:-.6px; margin:0; } .sub { margin:4px 0 0; font-size:16px; }
.tin { width:50px; height:50px; border-radius:50%; flex:none; display:inline-block; background:radial-gradient(circle, var(--c) 0 58%, color-mix(in srgb, var(--c) 62%, #1A1026) 59% 63%, #D9C39A 64% 88%, #A98C58 89%); }
.tin.sm { width:36px; height:36px; }
.smokebox { position:absolute; inset:0 0 auto; height:640px; overflow:hidden; pointer-events:none; z-index:0; -webkit-mask-image:linear-gradient(#000 70%, transparent); mask-image:linear-gradient(#000 70%, transparent); }
.smoke { position:absolute; inset:-40px -40px 60px; filter:blur(38px); opacity:.72; } :host(.dark) .smoke { opacity:.5; }
.mxtop { padding:10px 8px 14px; }
input[type=text].titlein { width:100%; background:transparent; border:none; border-radius:12px; padding:2px 6px; margin:0 -6px; font-size:34px; line-height:1.15; font-weight:600; letter-spacing:-.6px; color:var(--mx-fg); text-overflow:ellipsis; }
::placeholder { color:var(--mx-mute); opacity:1; }
input[type=date], input[type=datetime-local] { font:inherit; min-height:40px; box-sizing:border-box; padding:4px 10px; border:none; border-radius:12px; background:var(--mx-soft); color:var(--mx-fg); color-scheme:light; } :host(.dark) :is(input[type=date], input[type=datetime-local]) { color-scheme:dark; }
.titlein::placeholder { color:var(--mx-fg); opacity:.72; }
.bigscore { display:flex; align-items:flex-end; gap:12px; margin:14px 0 8px; } .bigscore b { font-size:76px; line-height:.86; font-weight:300; letter-spacing:-3px; } .bigscore span { font-size:15px; line-height:1.25; } .bigscore strong { font-weight:600; font-size:17px; }
.bowl { position:relative; width:236px; height:236px; margin:14px auto 8px; } .bowl text { font:600 13px Outfit, sans-serif; } .hub { position:absolute; inset:66px; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }
.hub b { font-size:42px; line-height:1; font-weight:400; letter-spacing:-1.5px; } .hub span { font-size:13px; }
.rate { gap:14px; } .bowl + .rate { justify-content:center; }
.sheet { background:color-mix(in srgb, var(--mx-card) 86%, transparent); backdrop-filter:blur(22px); -webkit-backdrop-filter:blur(22px); }
.amount { padding:4px 0 12px; }
.ing { display:flex; gap:14px; align-items:center; padding:11px 0; } .ing .m { flex:1; min-width:0; } .ing .l { display:flex; justify-content:space-between; align-items:center; gap:10px; }
.ing .nm { display:inline-flex; align-items:center; gap:5px; min-width:0; min-height:40px; margin:-8px 0; padding:0; border:none; background:none; color:inherit; font:inherit; font-size:17px; font-weight:600; text-align:left; cursor:pointer; --mdc-icon-size:18px; } .ing .nm span { overflow-wrap:anywhere; min-width:0; } .ing .nm ha-icon { flex:none; color:var(--mx-mute); } .ing .g { font-size:19px; font-weight:600; white-space:nowrap; } .ing .lo { font-size:13.5px; color:var(--mx-mute); }
.ing .pc { white-space:nowrap; } .ing .pc input { width:58px; padding:4px 6px; font-size:14px; text-align:right; border-radius:10px; }
input[type=range].slide { -webkit-appearance:none; appearance:none; display:block; width:100%; height:32px; margin:0; background:transparent; cursor:pointer; touch-action:pan-y; border-radius:8px; }
.slide::-webkit-slider-runnable-track { height:9px; border-radius:5px; background:linear-gradient(90deg, var(--c) var(--p), var(--mx-track) var(--p)); }
.slide::-moz-range-track { height:9px; border-radius:5px; background:linear-gradient(90deg, var(--c) var(--p), var(--mx-track) var(--p)); }
.slide::-webkit-slider-thumb { -webkit-appearance:none; width:24px; height:24px; margin-top:-7.5px; border-radius:50%; background:#fff; border:1px solid rgba(42,27,61,.28); box-shadow:0 1px 5px rgba(20,8,35,.4); }
.slide::-moz-range-thumb { width:22px; height:22px; border-radius:50%; background:#fff; border:1px solid rgba(42,27,61,.28); box-shadow:0 1px 5px rgba(20,8,35,.4); }
button.btn.big { min-height:52px; font-size:17px; font-weight:600; }
.mainsteps { display:grid; grid-template-columns:repeat(auto-fit, minmax(88px, 1fr)); gap:8px; margin:14px 0 0; } .mainsteps .btn, .mainsteps .kept { flex-direction:column; justify-content:center; gap:4px; min-width:0; min-height:64px; padding:8px 6px; border-radius:18px; font-size:14.5px; line-height:1.15; text-align:center; } .mainsteps ha-icon { --mdc-icon-size:22px; }
.mixmenu { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:8px; margin:8px 0 0; } .mixmenu > .btn { justify-content:flex-start; min-width:0; min-height:48px; padding:6px 12px; line-height:1.15; text-align:left; } .mixmenu ha-icon { flex:none; } .mixmenu > label, .mixmenu > .aimix { grid-column:1 / -1; }
.ways .fold:first-child { margin-top:0; } .ways .fold > ha-icon:first-child { flex:none; color:var(--mx-accent); } .waybody { padding:12px 0 6px; } .waybody .askgrid { margin:0; } .waybody .askcard { padding:12px 14px; }
button.btn.discard { background:color-mix(in srgb, var(--error-color) 14%, var(--mx-card)); color:var(--error-color); }
.drop { flex:none; width:40px; height:40px; margin:-8px -8px -8px 0; border:none; border-radius:50%; background:none; color:var(--mx-mute); cursor:pointer; display:grid; place-items:center; --mdc-icon-size:20px; } .drop:hover { background:var(--mx-soft); color:var(--error-color); }
.ing .ge { display:inline-flex; align-items:center; gap:6px; } .selrow .drop { align-self:flex-start; margin:0 -6px 0 0; } .selrow .t { font-size:17px; font-weight:600; }
.putbtn { width:100%; max-width:520px; margin:0 0 10px; } .putnone { text-align:center; padding:14px 0; } .putother { margin-top:12px; justify-content:center; }
.kept { display:inline-flex; align-items:center; gap:4px; color:var(--mx-mute); font-size:14px; } .kept ha-icon { --mdc-icon-size:18px; }
.item.sug { flex-wrap:wrap; } .item.sug .row { margin-left:auto; } .item.sug .main { min-width:180px; }
.setrow { display:flex; align-items:center; justify-content:space-between; gap:14px; padding:12px 0; } .setrow small { display:block; color:var(--mx-mute); font-size:13px; }
.edh { margin:16px 0 8px; font-size:16px; font-weight:600; }
.famrow { display:flex; align-items:center; gap:8px; width:100%; min-height:44px; padding:4px 2px; background:none; border:none; border-bottom:1px solid var(--mx-line, rgba(128,128,128,.25)); color:inherit; font:inherit; text-align:left; cursor:pointer; } .famrow span { flex:1; } .famrow b { min-width:22px; text-align:center; border-radius:11px; background:var(--mx-soft); padding:1px 6px; font-size:13px; } .famchips { padding:10px 0; }
.okmsg > ha-icon:first-child { flex:none; } .okmsg > ha-icon:first-child + * { flex:1; } .gnew { display:inline-flex; align-items:center; gap:4px; --mdc-icon-size:16px; }
.savebar { position:sticky; bottom:var(--mx-navh, 62px); z-index:3; margin:16px -6px 0; padding:10px 6px; background:var(--mx-card); }
.okmsg { justify-content:space-between; display:flex; align-items:center; gap:8px; margin:12px 0; padding:11px 14px; border-radius:16px; background:var(--mx-soft); color:var(--mx-fg); }
.wishes { margin-top:12px; } .wishes .row { margin:6px 0; } .wish { display:inline-flex; align-items:center; gap:4px; --mdc-icon-size:16px; } .wishsel { max-width:230px; padding:7px 12px; font-size:15px; }
.link { background:none; border:none; padding:6px 2px; font-size:15px; color:var(--mx-accent); text-decoration:underline; text-underline-offset:3px; cursor:pointer; }
.glad { display:flex; align-items:center; gap:7px; margin:6px 0; font-size:14.5px; --mdc-icon-size:20px; } .glad ha-icon { color:var(--success-color); }
.tools { display:flex; flex-wrap:wrap; gap:4px 18px; margin:2px 0 0; } .tools button { display:inline-flex; align-items:center; gap:6px; min-height:40px; padding:0 2px; border:none; background:none; color:var(--mx-mute); font:inherit; font-size:14px; cursor:pointer; --mdc-icon-size:18px; } .tools button.on { color:var(--mx-fg); font-weight:600; }
.swapbox { margin:0 0 10px; padding:6px 12px 12px; border-radius:16px; background:var(--mx-soft); } .swapbox h3 { margin:10px 0 0; font-size:14px; } .swapbox button.btn { background:var(--mx-card); } .swapbox .item { flex-wrap:nowrap; align-items:center; gap:10px; } .swapbox .item .main { min-width:0; } .swapbox .btn { flex:none; padding:0 14px; } .swapbox .item:last-of-type { border-bottom:none; }
button.bigscore, button.hub { border:none; background:none; color:inherit; font-family:inherit; padding:0; cursor:pointer; text-align:left; } button.hub { text-align:center; } button.bigscore ha-icon, button.hub ha-icon { --mdc-icon-size:17px; opacity:.7; vertical-align:-3px; }
.inmix { display:inline-flex; align-items:center; gap:5px; min-height:32px; padding:0; border:none; background:none; color:var(--mx-mute); font:inherit; font-size:13px; text-decoration:underline; text-underline-offset:3px; cursor:pointer; --mdc-icon-size:16px; }
.term { padding:4px 0; border:none; background:none; color:inherit; font:inherit; cursor:pointer; text-decoration:underline dotted; text-underline-offset:3px; }
.exl { display:flex; justify-content:space-between; gap:14px; padding:6px 0; font-size:15px; } .exl b { white-space:nowrap; } .exl.sum { border-top:1px solid var(--mx-line, rgba(128,128,128,.25)); font-weight:600; } .exr { margin:6px 0; font-size:14.5px; line-height:1.45; }
.fold { display:flex; align-items:center; gap:12px; width:100%; min-height:52px; margin-top:12px; padding:8px 14px; border:none; border-radius:16px; background:var(--mx-soft); color:var(--mx-fg); font:inherit; text-align:left; cursor:pointer; } .fold span { flex:1; min-width:0; } .fold b { font-size:15px; font-weight:600; } .fold small { display:block; color:var(--mx-mute); font-size:13px; overflow-wrap:anywhere; } #opts { margin-top:14px; }
.shnote { display:flex; align-items:flex-start; gap:6px; margin:10px 0; overflow-wrap:anywhere; }
.steps { margin:10px 0; padding-left:24px; font-size:15px; line-height:1.5; } .steps li { margin:6px 0; } pre { margin:10px 0; padding:12px 14px; border-radius:14px; background:var(--mx-soft); overflow-x:auto; } code, pre { font-family:ui-monospace, Menlo, Consolas, monospace; font-size:13px; overflow-wrap:anywhere; } summary { min-height:40px; line-height:40px; color:var(--mx-accent); cursor:pointer; }
.draft { border:2px solid var(--mx-accent); } .askgrid { display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:10px; margin:12px 0; }
.askcard { display:flex; flex-direction:column; align-items:flex-start; gap:4px; padding:14px; border:none; border-radius:16px; background:var(--mx-soft); color:var(--mx-fg); text-align:left; cursor:pointer; font:inherit; } .askcard:disabled { cursor:default; background:none; box-shadow:inset 0 0 0 1px var(--mx-line); }
.askcard ha-icon { color:var(--mx-accent); } .askcard b { font-size:16px; font-weight:600; } .askcard small { color:var(--mx-mute); font-size:13.5px; line-height:1.35; } .askcard:disabled b { color:var(--mx-mute); } .askgo { margin-top:4px; }
.asksaid { display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:6px; margin-bottom:16px; } .asksaid button { display:flex; flex-direction:column; gap:2px; min-height:48px; padding:8px 10px; border:none; border-radius:12px; background:none; box-shadow:inset 0 0 0 1px var(--mx-line); color:var(--mx-fg); text-align:left; cursor:pointer; font:inherit; font-size:14px; } .asksaid button.at { background:var(--mx-soft); box-shadow:none; }
.asksaid span { color:var(--mx-mute); font-size:13px; } .asksaid b { font-weight:600; overflow-wrap:anywhere; } .asksaid b.none { font-weight:400; }
.askq { display:flex; justify-content:space-between; align-items:baseline; gap:12px; } .askq h2:focus { outline:none; } .asksplit { display:block; margin:12px 0; } .chip.pick small { opacity:.75; } .chip.pick.asknot { box-shadow:inset 0 0 0 1.5px var(--mx-low); color:var(--mx-low); }
.askmix { display:flex; gap:18px; align-items:center; margin:12px 0; } .askmix > div { flex:1; min-width:0; } .askbowl { flex:none; width:120px; } .askbowl svg { display:block; width:100%; height:auto; } .askof { white-space:nowrap; } .askmix small { display:block; color:var(--mx-mute); font-weight:400; font-size:13px; } .askmix .cl b { text-align:right; white-space:nowrap; }
.askchecks { list-style:none; margin:14px 0 0; padding:0; } .askchecks li { display:flex; gap:10px; padding:6px 0; } .askchecks ha-icon { flex:none; color:var(--mx-mute); } .askchecks .yes ha-icon { color:var(--mx-accent); } .askchecks .no ha-icon { color:var(--mx-low); } .askchecks small { display:block; color:var(--mx-mute); font-size:13.5px; } .askalso { margin:12px 6px; }
.sr { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
@media (max-width:760px) { .askgrid, .asksaid { grid-template-columns:repeat(2, minmax(0, 1fr)); } .askbowl { width:84px; } }
.swpage { display:grid; grid-template-columns:minmax(0, 400px) minmax(0, 1fr); gap:24px; align-items:start; } .swdeck { position:relative; margin-bottom:16px; overflow:visible; }
.swcard { position:relative; z-index:1; min-height:330px; border-radius:24px; overflow:hidden; background:var(--mx-card); box-shadow:0 6px 22px rgba(20,8,35,.16); touch-action:pan-y; user-select:none; -webkit-user-select:none; cursor:grab; transform:translateX(var(--dx, 0px)) rotate(var(--tilt, 0deg)); transition:transform .19s ease-out; } .swcard.drag { transition:none; cursor:grabbing; } .swcard:focus-visible { outline:3px solid var(--mx-accent); outline-offset:3px; }
.swcard.under { position:absolute; inset:10px 10px -8px; z-index:0; min-height:0; opacity:.55; box-shadow:none; }
.swtop { position:relative; display:block; height:104px; background:radial-gradient(120% 90% at 82% 0, color-mix(in srgb, var(--c) 55%, #fff) 0, transparent 60%), var(--c); }
.swsay { position:absolute; top:20px; padding:6px 14px; border-radius:14px; background:var(--mx-card); color:var(--mx-fg); font-size:17px; opacity:0; } .swsay.yes { left:18px; } .swsay.no { right:18px; } .swcard.yes .swsay.yes, .swcard.no .swsay.no { opacity:1; }
.swin { padding:18px 20px 20px; } .swin h2 { margin:2px 0 12px; font-size:26px; line-height:1.15; overflow-wrap:anywhere; } .swin p { margin:12px 0 0; } .swfit { display:flex; align-items:center; gap:10px; }
.swpage .askmix { flex-wrap:wrap; } .swpage .askmix > div { flex:1 1 200px; } .swpage .askbowl { width:96px; }
.ailist { margin:6px 0 12px; padding-left:20px; } .ailist li { margin:4px 0; } #aitext { display:block; width:100%; box-sizing:border-box; margin-top:10px; font-size:16px; line-height:1.4; resize:vertical; padding:10px 14px; border:none; border-radius:14px; background:var(--mx-soft); color:var(--mx-fg); } #aitext::placeholder { color:var(--mx-mute); opacity:1; } #aitext:focus-visible { outline:2px solid var(--mx-accent); outline-offset:1px; } .aitext { margin:8px 0 4px; font-size:16px; line-height:1.45; } .aimix { margin-top:12px; }
.swbtns { display:grid; grid-template-columns:1fr 1fr; gap:10px; } .swbtns .btn { min-height:56px; font-size:17px; } .swfoot { margin-top:12px; gap:8px 14px; } .swend { min-height:120px; } .dot { display:inline-block; width:10px; height:10px; margin-right:6px; border-radius:50%; }
@media (max-width:760px) { .swpage { grid-template-columns:minmax(0, 1fr); gap:14px; } .wrap:has(.swpage) { overflow-x:clip; } .swcard { min-height:300px; } }
.gedit { padding:12px 0; }
.bxlist { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap:var(--mx-gap); margin-bottom:var(--mx-gap); } .bxlist > .card { margin:0; display:flex; flex-direction:column; } .bx.on { outline:3px solid var(--mx-accent); outline-offset:-3px; } .bx p { margin:8px 0; } .bx .cl { font-size:15px; } .bxmix { font-size:17px; line-height:1.3; margin:8px 0 4px; overflow-wrap:anywhere; }
.bxtop { display:flex; align-items:center; gap:12px; } .bxtop h2 { margin:0; overflow-wrap:anywhere; } .bxtop .muted ha-icon { --mdc-icon-size:16px; vertical-align:-3px; margin-right:2px; } .bxpic { flex:none; width:44px; height:44px; border-radius:14px; display:grid; place-items:center; background:var(--mx-soft); color:var(--mx-mute); } .bxpic.full { background:var(--mx-btn); color:var(--mx-btnfg); }
.bxacts { margin-top:auto; padding-top:8px; } .bxput strong { font-size:17px; } .bxput input { width:84px; } .bxhow { margin:4px 0 0; padding-left:22px; line-height:1.45; } .bxhow li { margin:6px 0; } .tinbox { text-align:left; margin-top:12px; padding:12px 14px; border-radius:18px; background:var(--mx-soft); } .tinbox > p { margin:0 0 8px; } .tinbox .setrow { flex-wrap:wrap; padding:4px 0; gap:4px 12px; } .tinbox select { flex:1 1 100%; max-width:100%; background-color:var(--mx-card); } .tinbox input { width:84px; background:var(--mx-card); } .bx .okmsg span, .tinbox .okmsg span { flex:1; } .tinbox .okmsg { margin:0; padding:0 0 8px; } #bxform input[type=text] { flex:1; min-width:0; max-width:62%; }
.dshort { align-items:flex-end; } .dres { flex:1 1 200px; } .dres input { display:block; width:100%; box-sizing:border-box; margin-top:4px; } .dshort input[type=number] { display:block; width:84px; margin-top:4px; } .dmore { padding:4px 2px 0; } .dmore > .row { margin:6px 0 10px; } .how { margin-top:10px; } .how h3 { margin:0 0 6px; }
.cmps { display:grid; grid-auto-flow:column; grid-auto-columns:minmax(164px, 1fr); gap:10px; overflow-x:auto; align-items:start; padding-bottom:6px; } .cmp { margin:0; padding:14px; border:3px solid transparent; display:flex; flex-direction:column; align-items:center; text-align:center; height:100%; } .cmp.win { border-color:var(--mx-accent); }
.cmp .tag { display:flex; align-items:center; gap:4px; min-height:26px; font-size:14px; color:var(--mx-mute); --mdc-icon-size:20px; } .cmp.win .tag { color:var(--mx-accent); font-weight:600; } .cmp h2 { font-size:17px; margin:8px 0 2px; overflow-wrap:anywhere; } .mini.big { width:110px; height:110px; }
.cl { display:flex; align-items:flex-start; gap:7px; width:100%; padding:5px 0; font-size:14px; text-align:left; } .cl i { flex:none; width:14px; height:14px; border-radius:50%; margin-top:3px; } .cl span { flex:1; min-width:0; overflow-wrap:anywhere; hyphens:auto; } .cl b { white-space:nowrap; font-weight:600; text-align:right; } .cl em { display:block; font-style:normal; font-weight:500; color:var(--mx-accent); } .cmp .btn { margin-top:auto; } .cmp .stars .star { padding:4px 0; }
.qrbox { margin:12px 0; } .qrbox img { display:block; width:min(100%, 320px); height:auto; margin:10px 0; border-radius:16px; }
input[type=checkbox] { -webkit-appearance:none; appearance:none; box-sizing:border-box; width:22px; height:22px; margin:0 4px 0 0; vertical-align:-5px; flex:none; border-radius:7px; border:2px solid var(--mx-mute); background:var(--mx-card); cursor:pointer; }
input[type=checkbox]:checked { border-color:var(--mx-btn); background:var(--mx-btn); } input[type=checkbox]:checked::after { content:""; display:block; width:5px; height:10px; margin:1px auto 0; border:solid var(--mx-btnfg); border-width:0 2.5px 2.5px 0; transform:rotate(45deg); }
input[type=checkbox]:focus-visible { outline:3px solid var(--mx-accent); outline-offset:2px; } input[type=checkbox]:disabled { opacity:.5; }
.facts { margin-top:10px; }
.quicks { margin:16px 0 12px; }
.tcard, button, input, select, [role=button] { scroll-margin:70px 0 96px; }
.tcards { grid-auto-flow:dense; display:grid; grid-template-columns:repeat(auto-fill, minmax(160px, 1fr)); gap:10px; margin:12px 0; }
.tcard { background:var(--mx-card); border-radius:var(--mx-radius); display:flex; flex-direction:column; min-width:0; } .tcard.open { grid-column:span 2; grid-row:span 2; }
.tcard .face { flex:1; display:flex; flex-direction:column; align-items:center; gap:2px; padding:14px 8px 12px; background:none; border:none; border-radius:var(--mx-radius); color:inherit; cursor:pointer; text-align:center; font-size:14px; }
.tcard .face strong { font-size:17px; font-weight:600; margin-top:6px; overflow-wrap:anywhere; } .tcard .face > span:not(.ring), .tcard small { color:var(--mx-mute); font-size:13.5px; } .tcard small.low { color:var(--mx-low); font-weight:600; }
.ring { position:relative; width:92px; height:92px; } .ring b { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; font-size:17px; font-weight:600; } .ring b small { font-size:11px; line-height:1; }
.tcard small em, .cost em { font-style:normal; color:var(--mx-low); }
.cost { margin:12px 0 4px; font-size:15px; } .cost b { font-weight:600; font-size:17px; } .cost .muted { font-size:13px; margin-top:2px; } .tcard .cost { margin:6px 0; }
.cost .link { padding:4px 0; margin:-4px 0; color:inherit; font:inherit; text-align:left; }
.placepick { display:inline-flex; align-items:center; gap:4px; max-width:100%; padding-left:10px; border-radius:16px; background:var(--mx-soft); color:var(--mx-fg); } .placepick.on { box-shadow:inset 0 0 0 1.5px var(--mx-accent); } .placepick ha-icon { flex:none; --mdc-icon-size:18px; color:var(--mx-accent); } .placepick select { min-width:0; min-height:32px; padding-top:4px; padding-bottom:4px; background-color:transparent; font-size:14px; }
.placeline { font-size:13px; margin:2px 0; } .placeline ha-icon { --mdc-icon-size:16px; margin-right:4px; vertical-align:-3px; }
.cardmore { text-align:left; } .cardmore h2 { font-size:16px; } .cardmore.solo { margin-top:10px; } .cardmore.solo h2 { display:none; } .tcard .fold { margin-top:12px; }
.tcard .have { display:flex; justify-content:center; align-items:center; gap:6px; padding:0 8px 14px; font-size:14px; } .tcard .more { padding:0 14px 16px; text-align:center; } .tcard .more .b, .tcard .more .chips { justify-content:center; display:flex; gap:6px; }
.mini { flex:none; width:60px; height:60px; }
.views { display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:12px; margin-top:12px; }
.view { display:flex; align-items:center; gap:14px; text-align:left; padding:14px; border-radius:20px; border:3px solid transparent; background:var(--mx-soft); color:var(--mx-fg); font-size:14px; cursor:pointer; } .view.on { border-color:var(--mx-btn); } .view strong { font-size:17px; font-weight:600; }
.vpic { flex:none; width:92px; height:92px; border-radius:20px; display:grid; place-items:center; } .vpic b { font-size:30px; font-weight:300; }
.fam { margin-top:12px; font-size:12px; color:var(--secondary-text-color); }
.err { color:var(--error-color); }
.stars { display:inline-flex; } .stars .star { background:none; border:none; padding:7px; cursor:pointer; color:var(--mx-mute); --mdc-icon-size:26px; line-height:0; border-radius:8px; }
.stars .star.on { color:var(--mx-accent); }
.heart { display:inline-flex; cursor:pointer; color:var(--mx-mute); --mdc-icon-size:26px; }
.heart.on { color:var(--mx-low); }
.statrow { display:flex; align-items:center; gap:8px; margin:3px 0; }
.statrow .n { flex:1; min-width:0; }
.statrow.wrapit { flex-wrap:wrap; gap:0 8px; } .statrow.wrapit .n { flex:1 1 200px; }
.mbar { display:grid; grid-template-columns:58px minmax(40px,1fr) 112px; gap:10px; align-items:center; margin:5px 0; font-size:14px; }
.mbar .tt { height:12px; border-radius:6px; background:var(--mx-soft); overflow:hidden; } .mbar .tf { display:block; height:100%; border-radius:6px; background:var(--mx-accent); }
.shbox { width:100%; box-sizing:border-box; min-height:120px; font-family:inherit; font-size:14px; padding:8px; border-radius:8px; border:1px solid var(--mx-line); background:var(--card-background-color); color:var(--primary-text-color); }
.hist { font-size:13px; margin:2px 0; }
.tiles { display:grid; grid-template-columns:repeat(auto-fill,minmax(130px,1fr)); gap:8px; margin:12px 0; }
.tile { border:1px solid transparent; border-radius:18px; padding:10px 14px; cursor:pointer; background:var(--mx-card); min-width:0; }
.tile:hover { border-color:var(--primary-color); }
.tile.on { border-color:var(--primary-color); background:color-mix(in srgb, var(--primary-color) 14%, var(--card-background-color)); }
.tile .n { font-size:14px; font-weight:500; line-height:1.25; overflow-wrap:anywhere; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; min-height:2.5em; }
.tile .c { font-size:11px; color:var(--secondary-text-color); margin-top:2px; }
.filters { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; margin:10px 0; }
.filters label { display:flex; flex-direction:column; gap:3px; font-size:12px; color:var(--secondary-text-color); }
.filters select { width:100%; }
.chip.add { background:#2e7d32; color:#fff; border-color:transparent; } .chip.del { background:#c62828; color:#fff; text-decoration:line-through; border-color:transparent; }
.chip.unk { opacity:.6; font-style:italic; }
.card .tile, .card .tcard { background:var(--mx-soft); }
@media (prefers-reduced-motion: reduce) { * { transition:none !important; animation:none !important; scroll-behavior:auto !important; } }
@media (max-width:480px) {
  .item { align-items:flex-start; flex-wrap:wrap; } .item .act { margin-left:auto; flex:0 1 auto; flex-wrap:wrap; justify-content:flex-end; } .item .main { min-width:190px; }
  .tcards { grid-template-columns:repeat(2, minmax(0, 1fr)); } .tcard.open { grid-column:1 / -1; grid-row:auto; }
  .ing .wide { display:none; }
}
.tmbar { position:sticky; bottom:var(--mx-navh, 62px); z-index:4; display:flex; align-items:center; gap:10px; width:calc(100% - 24px); max-width:680px; min-height:48px; margin:0 auto 8px; padding:6px 16px; border:none; border-radius:999px; background:var(--mx-btn); color:var(--mx-btnfg); font:inherit; font-size:15px; text-align:left; cursor:pointer; box-shadow:0 4px 16px rgba(20,8,35,.28); --mdc-icon-size:20px; } .tmbar .x { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .tmbar b, .tmbig, .tmfacts, .tmsteps .w { font-variant-numeric:tabular-nums; }
.tmbig { font-size:clamp(64px, 22vw, 104px); line-height:1; font-weight:300; letter-spacing:-3px; margin:10px 0 6px; } .tmnext { margin:8px 0; font-size:18px; line-height:1.35; } .tmnext b { font-weight:600; } .tmfacts { display:flex; flex-wrap:wrap; gap:6px 18px; margin:10px 0 14px; color:var(--mx-mute); font-size:15px; } .tmtemp { display:inline-flex; align-items:center; gap:4px; color:var(--mx-accent); font-weight:600; --mdc-icon-size:18px; }
.tmbtns .btn { min-height:48px; } .tmsteps { list-style:none; margin:16px 0 8px; padding:0; font-size:15px; line-height:1.4; } .tmsteps li { display:flex; gap:12px; padding:9px 0; border-bottom:1px solid var(--mx-line); } .tmsteps li:last-child { border-bottom:none; } .tmsteps .w { flex:none; width:86px; color:var(--mx-mute); --mdc-icon-size:18px; } .tmsteps .on { font-weight:600; } .tmsteps .on .w { color:var(--mx-accent); } .tmsteps .gone { color:var(--mx-mute); }
.tmedit { padding:12px 0; border-bottom:1px solid var(--mx-line); } .drop:disabled { opacity:.4; } input[type=time] { font:inherit; min-height:40px; padding:4px 10px; border:none; border-radius:12px; background:var(--mx-soft); color:var(--mx-fg); }
.setrow select { min-width:0; max-width:62%; text-overflow:ellipsis; } .tmbetter { font-size:14px; }
.opbox { text-align:left; margin-top:12px; } .oprow { display:flex; align-items:center; flex-wrap:wrap; gap:4px 10px; margin:4px 0; } .oplab { min-width:108px; font-size:14px; } .oprow small { color:var(--mx-mute); font-size:13px; } .opbox .full { margin-top:8px; } .opmine { margin:6px 0 0; font-size:13px; } .opline .low { color:inherit; font-weight:600; }
.blbox { text-align:left; margin-top:10px; } .blrow { justify-content:space-between; } .blrow span { flex:1; min-width:160px; } .blrow ha-icon { --mdc-icon-size:18px; margin-right:6px; vertical-align:-3px; } .blopts { display:flex; flex-direction:column; align-items:stretch; gap:8px; margin:8px 0; } .blopts .btn { justify-content:center; white-space:normal; height:auto; }
.mdheard { margin-top:10px; } .mdun { margin:6px 0 0; font-size:13px; } .classic { display:inline-flex; align-items:center; gap:8px; } .cldots { display:inline-flex; flex:none; } .cldots i { width:14px; height:14px; border-radius:50%; border:1.5px solid var(--mx-card); margin-left:-5px; } .cldots i:first-child { margin-left:0; } .clist { gap:8px; margin-top:8px; }
.clrow { display:flex; align-items:center; gap:10px; padding:8px 0; border-top:1px solid var(--mx-line); } .clrow small { display:block; color:var(--mx-mute); font-size:13px; } #way-mood .link { margin-top:8px; }
.evplan { scroll-margin-top:70px; } .evplan > .row.sp { padding:6px 6px 0; } .evplan > .muted, .evplan > .warn { padding:0 6px; } .evlist { list-style:none; margin:12px 0 0; padding:0; display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap:0 var(--mx-gap); } .evb { display:flex; flex-direction:column; }
.wisay { font-size:16px; } .yrgrid { columns:2 420px; column-gap:var(--mx-gap); } .yrgrid > .card { break-inside:avoid; } .yrmix { display:flex; align-items:center; gap:16px; margin-top:10px; } .yrmix .main { flex:1; min-width:0; } .yrmix strong { font-size:20px; font-weight:600; overflow-wrap:anywhere; } .yrmix p { margin:4px 0 8px; }
.nmpick { width:100%; margin:0 0 10px; }
.yrbars { display:grid; grid-template-columns:repeat(12, minmax(0, 1fr)); gap:4px; align-items:end; margin:12px 0 4px; } .yrbars > div { display:flex; flex-direction:column; align-items:center; justify-content:flex-end; font-size:11px; color:var(--mx-mute); min-height:120px; } .yrbars b { color:var(--mx-fg); font-size:13px; font-weight:600; } .yrbars i { width:100%; max-width:26px; border-radius:6px 6px 2px 2px; background:var(--mx-accent); min-height:2px; margin:3px 0 5px; } .yrbars span { max-width:100%; overflow:hidden; } .yrimg { display:block; width:min(100%, 360px); height:auto; margin:12px 0; border-radius:16px; }
.mxtop { display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; } .mxfilter { margin:8px 0 6px; } .mxfilter select { flex:1 1 150px; min-width:0; max-width:320px; } .mxhint { margin:14px 0 0; }
.mxr { border-bottom:1px solid var(--mx-line); } .mxline { display:flex; align-items:center; gap:8px; } .mxhead { flex:1; min-width:0; display:flex; align-items:center; gap:12px; padding:10px 0; background:none; border:none; border-radius:12px; color:inherit; font:inherit; text-align:left; cursor:pointer; } .mxhead .mini { width:52px; height:52px; } .mxhead .mini svg { width:100%; height:100%; }
.mxtext { flex:1; min-width:0; display:flex; flex-direction:column; gap:2px; } .mxtext strong { font-size:17px; font-weight:600; line-height:1.25; overflow-wrap:anywhere; } .mxsub { color:var(--mx-mute); font-size:13.5px; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; } .mxmarks { display:flex; flex-wrap:wrap; align-items:center; gap:2px 8px; font-size:13.5px; } .mxst { color:var(--mx-accent); letter-spacing:1px; } .mxheart { color:var(--mx-low); --mdc-icon-size:16px; } .mxgone { color:var(--mx-low); }
.mxturn { flex:none; color:var(--mx-mute); transition:transform .15s; } .mxr.open .mxturn { transform:rotate(180deg); } .mxgo { flex:none; padding:0 14px; } .mxmore { padding:2px 0 16px; } .mxmore > p { margin:6px 0; } .mxmore .cost { margin:4px 0; font-size:14px; } .mxmore .cost b { font-size:14px; } .mxacts { margin-top:12px; } button.heart { background:none; border:none; padding:7px; line-height:0; }
.evtop { display:flex; align-items:center; gap:12px; margin-bottom:8px; } .evh { flex:1; min-width:0; } .evb .cl { font-size:15px; } .evacts { margin-top:auto; padding-top:12px; }
.row.mxhead { flex:none; gap:6px; margin:0 0 0 auto; flex-wrap:nowrap; } .nextmix { width:100%; justify-content:center; margin-top:8px; }
.undo { display:flex; align-items:center; justify-content:space-between; gap:12px; margin:0 0 var(--mx-gap); padding:8px 8px 8px 18px; border-radius:18px; background:var(--mx-card); }
.smokedline { display:flex; align-items:center; justify-content:center; gap:4px; font-size:13px; } .smokedline ha-icon { --mdc-icon-size:16px; }
.cal { width:100%; border-collapse:collapse; table-layout:fixed; margin-top:10px; text-align:center; } .cal th { font-weight:500; font-size:13px; color:var(--mx-mute); padding:4px 0; } .cal td { padding:2px 0; }
.cday { display:inline-flex; position:relative; align-items:center; justify-content:center; width:44px; max-width:100%; height:44px; border:0; border-radius:50%; background:none; color:var(--mx-mute); font:inherit; } .cday[aria-current] { box-shadow:inset 0 0 0 1.5px var(--mx-mute); }
.cday.has { background:var(--mx-soft); color:var(--mx-fg); font-weight:600; cursor:pointer; } .cday.has.on { background:var(--mx-btn); color:var(--mx-btnfg); } .cday i { position:absolute; top:-1px; right:-1px; min-width:16px; font-size:11px; font-style:normal; line-height:16px; } .cday i:not(:empty) { border-radius:8px; background:var(--mx-accent); color:var(--mx-card); }
.calmix { display:flex; align-items:center; gap:2px; min-height:36px; max-width:100%; padding:0; border:0; background:none; color:var(--mx-fg); font:inherit; font-weight:600; text-align:left; cursor:pointer; --mdc-icon-size:18px; }
.owbox { margin-top:12px; text-align:left; } .owbox > .btn { width:100%; justify-content:center; margin-top:6px; } .owbox .undo { padding-left:12px; margin-bottom:6px; }
.owrow { display:flex; align-items:center; gap:6px; padding:6px 0; } .owrow > span { flex:1; min-width:0; } .owrow small { display:block; color:var(--mx-mute); overflow-wrap:anywhere; } .owrow .btn { flex:none; width:44px; padding:0; justify-content:center; }
.owform { margin-top:8px; text-align:left; } .owform h3 { margin:0 0 6px; } .owform .row { margin-top:10px; } .owgrid { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:8px 10px; margin-top:6px; } .owgrid label { display:flex; flex-direction:column; justify-content:flex-end; gap:4px; font-size:13px; color:var(--mx-mute); } .owgrid input { width:100%; box-sizing:border-box; min-width:0; } .owopen { display:block; margin:10px 0 4px; }
.cntacts { display:grid; grid-template-columns:2fr 1fr; gap:8px; margin:12px 0 18px; } .cntacts .btn { justify-content:center; } .cnt h2 { margin-top:12px; }
.rdrow { border-top:1px solid var(--mx-line); padding:4px 0; } #ready h2 + .rdrow { border-top:none; } .rdhead { width:100%; min-height:52px; display:flex; align-items:center; gap:12px; padding:8px 0; background:none; border:none; border-radius:12px; color:inherit; font:inherit; text-align:left; cursor:pointer; } .rdhead small { color:var(--mx-mute); font-size:13.5px; }
.rddots { flex:none; display:flex; flex-direction:column; gap:3px; } .rddots i { width:14px; height:7px; border-radius:4px; } .rdacts { margin:4px 0 10px; } .rdline { display:block; margin:8px auto 0; } .link { text-align:left; }
.lntaste .row { justify-content:space-between; margin:6px 0; } .tmwhat { display:block; margin:14px 0 8px; } .tmwhat select { display:block; width:100%; margin-top:6px; font-weight:600; text-overflow:ellipsis; }
.lntab { width:100%; table-layout:fixed; border-collapse:collapse; font-size:14px; margin:6px 0; } .lntab th, .lntab td { text-align:left; padding:6px 8px 6px 0; border-top:1px solid var(--mx-line); vertical-align:top; overflow-wrap:anywhere; } .lntab th:first-child { width:31%; hyphens:auto; } .lntab thead th { border-top:none; color:var(--mx-mute); font-weight:500; } .lnbox h3 { margin:16px 0 4px; } .lnpick select { flex:1 1 130px; min-width:0; } .lnbox .btn { margin-top:6px; }
.mnlist { list-style:none; margin:10px 0 0; padding:0; } .mnrow { padding:10px 0; border-top:1px solid var(--mx-line); } .mnrow .row { flex-wrap:nowrap; } .mnrow input { flex:1; min-width:0; } .lbpic { display:block; width:min(100%, 420px); height:auto; margin:6px 0 12px; border:1px solid var(--mx-line); background:#fff; }
.tibox dl { margin:0; } .tirow { display:grid; grid-template-columns:minmax(84px, 24%) 1fr; gap:4px 12px; padding:7px 0; border-top:1px solid var(--mx-line); } .tirow dt { color:var(--mx-mute); } .tirow dd { margin:0; } .tibox { font-size:15px; } .tirow:first-child dd { font-weight:600; } .tibox .btn { margin:6px 0; }
.crrow { padding:6px 0 12px; border-top:1px solid var(--mx-line); } .crrow:first-child { border-top:none; } .crrow .setrow { padding:8px 0; } .crrow.due .setrow:first-child small { color:var(--mx-fg); font-weight:600; } .crform { margin-top:8px; } .crform input[type=number] { width:84px; } #careline { margin:0 auto 14px; }
.suline { margin:0 auto 14px; } .suopen { padding:10px 0 14px; } .suopen + .suopen { border-top:1px solid var(--mx-line); } .suopen input { width:76px; } .sunew { display:flex; flex-wrap:wrap; gap:8px; } .sunew input { flex:1 1 240px; min-width:0; } .suneeds { margin-top:14px; } .crform input[data-f=price] { width:84px; }
.gsrow { display:flex; flex-wrap:wrap; align-items:center; gap:2px 16px; margin-top:4px; }
.cppick { display:grid; grid-template-columns:repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap:10px 16px; } .cppick select { min-width:0; } .cptable { width:100%; table-layout:fixed; border-collapse:collapse; font-size:15px; } .cptable .sr { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
.cptable th, .cptable td { text-align:left; vertical-align:top; padding:2px 8px 10px 0; overflow-wrap:anywhere; hyphens:auto; font-weight:400; } .cptable td + td, .cptable thead th + th { padding-left:12px; border-left:1px solid var(--mx-line); } .cptable thead th { padding-bottom:14px; } .cptable thead b { display:block; margin:6px 0 8px; font-weight:600; line-height:1.25; } .cptable .mini { display:block; width:84px; height:84px; }
.cptable .cplabel th { color:var(--mx-mute); font-size:14px; padding:10px 0 2px; border-top:1px solid var(--mx-line); } .cptable .cpdiff td { font-weight:600; } .cptable .cpsec th { font-size:18px; font-weight:600; padding:22px 0 8px; } .cptable .cpsec + .cplabel th { border-top:none; padding-top:0; }
.tunew { padding:10px 0 14px; } .tunew + .tunew { border-top:1px solid var(--mx-line); } .tunew p { margin:6px 0; } .tunew .row { margin-top:12px; }
.odsets { margin:0 0 12px; gap:6px; } .odcols { margin-top:10px; flex-wrap:nowrap; } .odcol { flex:1 1 0; min-width:0; max-width:320px; } .odcol .muted { display:block; margin:0 0 4px 4px; } .odcol select { width:100%; text-overflow:ellipsis; } .odn { margin:8px 0; } .odmix { margin-top:14px; } .odmix .chips, .odfield { margin-top:6px; } .odfield input { flex:1 1 160px; min-width:0; } .odbody { padding:0 16px 14px; } .odacts { margin-top:8px; } .odgone { position:sticky; bottom:calc(var(--mx-navh, 62px) + 14px); z-index:4; display:flex; align-items:center; justify-content:space-between; gap:14px; margin:12px 0; padding:10px 10px 10px 18px; border-radius:24px; background:var(--mx-btn); color:var(--mx-btnfg); } .odgone.up { bottom:calc(var(--mx-navh, 62px) + 72px); } .odgone span { min-width:0; overflow-wrap:anywhere; }
.btinfo { margin:4px 0; } .btinfo::first-letter { text-transform:uppercase; } .btlinks { gap:18px; margin-top:6px; } .btask { margin-top:10px; align-items:center; } .btask input, .btform input[type=number], #batch input[type=number] { width:84px; } .btform { margin-top:10px; } .btrest { flex-wrap:wrap; gap:8px 14px; } .btrest > span:first-child { flex:1 1 220px; } .btrows { margin:10px 0; } .btrows small { display:block; } .evjar { margin-top:8px; }
.gzday { flex-wrap:wrap; } .gzday > span { flex:1 1 200px; }
.vtm { display:flex; align-items:center; gap:5px; font-size:13px; color:var(--mx-mute); --mdc-icon-size:16px; margin-top:3px; }
.vtwho > div + div { margin-top:3px; }
.vtrow { padding:9px 0; border-top:1px solid var(--mx-soft); } .vtrow label { display:flex; gap:10px; align-items:flex-start; } .vtrow label input { margin-top:3px; flex:none; } .vtrow b { font-weight:500; overflow-wrap:anywhere; } .vtrow small { display:block; color:var(--mx-mute); font-size:13px; } .vtrow > input { margin-top:6px; }
.vtnew { display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:8px; margin-top:12px; } .vtnew input { width:100%; box-sizing:border-box; }
`;
