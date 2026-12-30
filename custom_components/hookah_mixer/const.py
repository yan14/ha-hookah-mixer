"""Constants for Hookah Mixer."""

DOMAIN = "hookah_mixer"
PANEL_URL_PATH = "hookah-mixer"
STATIC_URL = "/hookah_mixer_static"
SHARE_URL = "https://yan14.github.io/ha-hookah-mixer/mix.html"  # shows a shared mix; the mix is only after the "#"
MENU_URL = "https://yan14.github.io/ha-hookah-mixer/menu.html"  # shows a menu to a guest, in the same way
EVENT_SESSION = f"{DOMAIN}_session"  # for automations: what the timers of a session do
SIGNAL_TIMER = f"{DOMAIN}_timer"  # the session with timers moved on
SIGNAL_STOCK = f"{DOMAIN}_stock"  # the stock in Larder changed
SIGNAL_TAG = f"{DOMAIN}_tag"  # an NFC tag was scanned: which one, and which container it belongs to
