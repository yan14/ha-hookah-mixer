// Small things every part needs.

// a value inside a quoted attribute selector
export const attrEsc = (v) => String(v).replace(/["\\]/g, "\\$&");
export const PHONE_BRAND_TILES = 12; // brand tiles on narrow screens (3 columns or fewer); wider screens show two rows
export const FRESH_DAYS = 60; // a pack open for this long gets a hint
export const ICON = { mix: "mdi:shuffle-variant", mixes: "mdi:star-outline", shelf: "mdi:format-list-checks", more: "mdi:dots-horizontal", guests: "mdi:account-heart-outline", menu: "mdi:book-open-variant", care: "mdi:spray-bottle", limit: "mdi:hand-back-right-outline", visit: "mdi:account-multiple-plus-outline", supplies: "mdi:cube-outline", compare: "mdi:scale-balance", labels: "mdi:label-outline", kinds: "mdi:leaf", profiles: "mdi:account-cog-outline", stats: "mdi:chart-box-outline", shopping: "mdi:cart-outline", bag: "mdi:bag-suitcase-outline", templates: "mdi:playlist-edit", backup: "mdi:backup-restore", view: "mdi:palette-outline", settings: "mdi:cog-outline", home: "mdi:view-dashboard-outline", timer: "mdi:timer-outline", evening: "mdi:weather-night", boxes: "mdi:archive-outline", year: "mdi:calendar-heart", whatif: "mdi:crystal-ball", blocked: "mdi:cancel", gaps: "mdi:clipboard-check-outline", days: "mdi:calendar-month-outline", count: "mdi:clipboard-list-outline" };
export const MORE_TABS = ["timer", "evening", "visit", "boxes", "menu", "care", "limit", "supplies", "compare", "labels", "home", "settings", "guests", "blocked", "gaps", "count", "kinds", "view", "profiles", "stats", "days", "year", "whatif", "shopping", "bag", "templates", "backup"];

export const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
