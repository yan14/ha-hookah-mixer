"""Use the dashboard in a real browser: the online demo with made-up data, no Home Assistant needed.

    python scripts/build_demo.py _site
    python scripts/browser_test.py _site            # or only some steps: _site editor

Needs ``playwright``. ``CHROME=/path/to/chrome`` uses an installed browser. When a step fails, its picture and
what the browser said are in ``browser-test/``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sys
from threading import Thread
import traceback
from typing import Any

from playwright.sync_api import Browser, Locator, Page, sync_playwright

OUT = Path("browser-test")
# width, height, language, dark, touch
SCREENS = {
    "phone-de-dark": (390, 844, "de", True, True),
    "phone-en-light": (375, 700, "en", False, True),
    "desktop-de-light": (1280, 850, "de", False, False),
    "desktop-en-dark": (1280, 850, "en", True, False),
}
PAGES = (
    "compare",
    "supplies",
    "care",
    "limit",
    "visit",
    "menu",
    "timer",
    "evening",
    "home",
    "settings",
    "guests",
    "kinds",
    "gaps",
    "days",
    "profiles",
    "blocked",
    "stats",
    "year",
    "shopping",
    "bag",
    "templates",
    "backup",
)


class Quiet(SimpleHTTPRequestHandler):
    """The files of the demo, without a line per request."""

    def log_message(self, *args: Any) -> None:
        """Say nothing."""


@contextmanager
def served(site: Path) -> Iterator[str]:
    """The demo at a local address."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(site)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()


class Dashboard:
    """The dashboard in a page, with short words for what a user does."""

    def __init__(self, page: Page, url: str) -> None:
        self.page, self.url = page, url
        self.errors: list[str] = []
        self.foreign: list[str] = []
        self.asked: list[str] = []
        self.answer = True  # to questions such as "Really delete?"
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        page.on("request", lambda r: None if r.url.startswith((url, "data:", "blob:")) else self.foreign.append(r.url))
        page.on("dialog", self._dialog)

    def _dialog(self, dialog: Any) -> None:
        self.asked.append(dialog.message)
        if self.answer:
            dialog.accept()
        else:
            dialog.dismiss()

    def open(self) -> None:
        """Say yes to the age and wait for the dashboard."""
        self.page.goto(self.url)
        self.page.click("#yes")
        self.page.wait_for_selector("hookah-mixer-panel .nav", timeout=90_000)
        self.until("e._s.data")

    def el(self, selector: str) -> Locator:
        """Something in the dashboard."""
        return self.page.locator("hookah-mixer-panel").locator(selector)

    def click(self, action: str, more: str = "") -> None:
        """The first button with this action."""
        self.el(f"[data-a={action}]{more}").first.click()

    def ask(self, code: str, arg: Any = None) -> Any:
        """Look into the dashboard ``e``."""
        return self.page.evaluate(
            f"(a) => {{ const e = document.querySelector('hookah-mixer-panel'); return {code} }}", arg
        )

    def back(self) -> None:
        """The Back button, as soon as the page of now is in the history: it gets there after it was drawn."""
        self.until("history.state?.mixmaker?.view === e._viewKey()")
        self.page.go_back()

    def until(self, code: str, arg: Any = None) -> None:
        """Wait until something is true in the dashboard ``e``."""
        self.page.wait_for_function(
            f"(a) => {{ const e = document.querySelector('hookah-mixer-panel'); return !!({code}) }}",
            arg=arg,
            timeout=15_000,
        )

    def tab(self, name: str) -> None:
        """One of the entries of the bar."""
        self.click("tab", f"[data-v={name}]")
        self.until("e._s.tab === a", name)

    def more(self, name: str) -> None:
        """A page under "More"."""
        self.click("more")
        self.click("moreItem", f"[data-v={name}]")
        self.until("e._s.tab === a", name)

    def menu(self, action: str, more: str = "") -> None:
        """Something from the menu below a mix."""
        if not self.el("#mixmenu").count():
            self.click("mixMenu")
        self.click(action, more)

    def row(self, tobacco: str | None = None) -> None:
        """Open a tobacco of the mix, the first one without an id: its share as a number, hold on to it, replace it."""
        tobacco = tobacco or self.ask("e._s.selected[0]")
        if self.ask("e._s.ingOpen") != tobacco:
            self.click("ingOpen", f"[data-id='{tobacco}']")

    def way(self, name: str) -> None:
        """One of the other ways to a mix, on the start page or next to a mix."""
        if self.el("[data-a=waysToggle][aria-expanded=false]").count():
            self.click("waysToggle")
        if self.el(f"[data-a=wayOpen][data-v={name}][aria-expanded=false]").count():
            self.click("wayOpen", f"[data-v={name}]")

    def details(self, key: str | None = None) -> None:
        """Open the details of a saved mix, the first one without a key."""
        self.click("mixRow", f"[data-k='{key}'][aria-expanded=false]" if key else "[aria-expanded=false]")
        self.until("e.shadowRoot.querySelector('.mxmore') && (!a || e._s.mixOpen === a)", key)

    def mix(self) -> str:
        """Let Mixmaker make a mix; its key. Not one that waits to be smoked: "Smoked" would take that one."""
        self.tab("mix")
        for _ in range(12):
            turn = self.ask("e._turn || 0")
            self.click("match")
            self.until("e._turn > a && e._s.mix && e._s.grams && e._mixEntry(e._s.selected)", turn)
            if not self.ask("e._readyOf(e._curKey())"):
                return self.ask("e._curKey()")
            self.ask("(e._s.selected = [], e._s.locks = null, e._refresh(), 1)")
        raise AssertionError("only mixes that are ready")

    def suggestion(self) -> str:
        """A mix that is not among the saved ones; now and then Mixmaker draws one of those again."""
        for _ in range(8):
            key = self.mix()
            if self.ask("e._mixEntry(e._s.selected).suggested"):
                return key
            self.ask("(e._s.selected = [], e._refresh(), 1)")
        raise AssertionError("only saved mixes")


def rate_save_discard(d: Dashboard) -> None:
    """A mix is a suggestion until it is kept; deleting can be undone."""
    key = d.suggestion()
    d.click("keepMix")
    d.until("!e._s.data.mixes.find((m) => m.key === a).suggested", key)
    assert d.el(".kept").count() == 1
    d.click("rate", "[data-n='4']")
    d.until("e._s.data.mixes.find((m) => m.key === a).rating === 4", key)
    d.tab("mixes")
    d.details(key)
    d.click("delMix", f"[data-k='{key}']")
    d.until("!e._s.data.mixes.some((m) => m.key === a)", key)
    d.click("odUndo")
    d.until("e._s.data.mixes.find((m) => m.key === a)?.rating === 4 && !e._s.data.bin.length", key)
    d.click("delMix", f"[data-k='{key}']")
    d.until("!e._s.data.mixes.some((m) => m.key === a)", key)
    count = d.ask("e._s.data.mixes.length")
    d.suggestion()
    d.menu("discard")
    d.until("e._s.data.mixes.length === a", count)


def better_mixing(d: Dashboard) -> None:
    """Locks, another tobacco in place of one, a wish, and what the score is made of."""
    # mix() starts all over when it draws the mix that is ready, and then nothing is held any more
    d.ask("e._boxDo('ready_drop', { ready_id: 'r1' }).then(() => 1)")
    d.mix()
    first, second = d.ask("[e._baseId(), e._s.selected.find((id) => id !== e._baseId())]")
    assert d.el(".nm[data-held]").count() == 1, "the base is held, nothing else"
    d.row(first)
    d.click("lock", f"[data-id='{first}']")
    d.row(second)
    d.click("lock", f"[data-id='{second}']")
    d.mix()
    assert second in d.ask("e._s.selected"), "what is held stays"
    d.click("explain")
    d.until("e.shadowRoot.getElementById('explain')")
    parts = d.ask("e._s.mix.parts.reduce((n, p) => n + p.points, 0) - e._s.mix.score")
    assert abs(parts) < 0.01, "the points add up to the score"
    old, shares = d.ask("[e._s.selected[0], e._s.shares.join()]")
    d.row(old)
    d.click("swap", f"[data-id='{old}']")
    d.until("e._s.swap?.list")
    new = d.el("[data-a=swapTake]").first.get_attribute("data-id")
    turn = d.ask("e._turn")
    d.click("swapTake")
    d.until("e._turn > a && e._s.grams", turn)
    assert d.ask("[e._s.selected[0], e._s.shares.join()]") == [new, shares]
    d.ask("(e._s.selected = [], e._s.locks = null, e._refresh(), 1)")
    if not d.el("#opts").count():
        d.click("optsToggle")
    d.el(".wishsel[data-f=wanted]").select_option("fam:fruit")
    d.until("e._s.today.wanted.length === 1")
    d.mix()
    assert d.el(".glad").count() == 1, "the wish is in it"
    assert d.ask("document.documentElement.scrollWidth <= innerWidth"), "wider than the screen"


def tidy_mixer(d: Dashboard) -> None:
    """What is needed now is there, the rest one tap away; the way to a mix used last comes first."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    phone = d.ask("innerWidth < 861")
    count = "[...e.shadowRoot.querySelectorAll('main button, main input, main select')].filter((x) => x.getClientRects().length).length"
    if d.el("main").count() == 0:
        count = count.replace("main ", ".wrap ")
    # on the start page the cards are open, everything else is a line that says when to use it
    ways = "[...e.shadowRoot.querySelectorAll('#ways > .fold b')].map((x) => x.textContent)"
    first = d.ask(ways)
    assert len(first) == 6 and d.el(".askcard").count() == 4 and d.el("#pq-mix").count() == 0
    d.way("pick")
    d.el("#pq-mix").fill("a")
    d.click("add")
    d.until("e._s.selected.length === 1 && e._s.sugg.length")
    assert d.el("#fits [data-a=add]").count(), "what goes with the first tobacco is shown at once"
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.until("e.shadowRoot.getElementById('way-pick')")
    now = d.ask(ways)
    assert now[0] == first[4] and sorted(now) == sorted(first)
    # with a mix: three steps, the score once, "Mix again" once
    d.mix()
    assert d.el("#way-pick").count() == 0 and d.el(".mainsteps > *").count() == 3
    assert d.el("[data-a=match]").count() == 1 and d.el(".bigscore, .hub").count() == 1
    assert d.el("[data-a=lock]").count() == 0 and d.el("#mixmenu").count() == 0
    if phone:
        assert d.ask("document.documentElement.scrollHeight / innerHeight") < 3.2
        assert d.ask(count) < 40, d.ask(count)
        assert d.el("#pq-mix").count() == 0
        d.click("addToggle")
    assert d.el("#fits [data-a=add]").count()
    d.click("mixMenu")
    for action in (
        "matchNew",
        "resetShares",
        "bxMix",
        "takeGrams",
        "shareMix",
        "tplFromMix",
        "varTry",
        "blAsk",
        "discard",
    ):
        assert d.el(f"#mixmenu [data-a={action}]").count() == 1, action
    d.row()
    assert d.el("[data-a=lock]").count() == d.el("[data-a=swap]").count() == d.el("input[data-a=share]").count() == 1
    d.row(d.ask("e._s.selected[1]"))
    assert d.el("[data-a=lock]").count() == 1
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def number_fields(d: Dashboard) -> None:
    """Tab to the next number and type at once: the new number replaces the old one."""
    d.mix()
    d.click("roundsToggle")
    d.click("addRound")
    d.until("e._s.rounds.length === 2")
    first = d.el("[data-a=rg]").nth(0)
    first.click()
    d.page.keyboard.press("Control+A")
    d.page.keyboard.type("13")
    for _ in range(8):
        d.page.keyboard.press("Tab")
        if d.ask("e.shadowRoot.activeElement?.dataset.a === 'rg'"):
            break
    d.page.wait_for_timeout(150)  # the page is drawn anew meanwhile
    d.page.keyboard.type("11")
    d.page.keyboard.press("Tab")
    d.until("e._s.rounds.map((r) => r.g).join() === '13,11'")
    d.row()
    d.el("#sh-0").fill("50")
    d.el("#sh-0").press("Tab")
    d.until("e._s.shares?.[0] === 50 && Math.abs(e._s.shares.reduce((x, y) => x + y) - 100) < 0.01")


def quick_choice(d: Dashboard) -> None:
    """Two tobaccos chosen right after another: both are in the mix and the numbers belong to it."""
    d.tab("mix")
    d.ask("(e._s.selected = e._s.data.tobaccos.filter((x) => x.owned).slice(0, 1).map((x) => x.id), e._refresh(), 1)")
    d.ask("(e._s.selected = e._s.data.tobaccos.filter((x) => x.owned).slice(0, 2).map((x) => x.id), e._refresh(), 1)")
    d.until("e._s.grams?.length === 2 && e._s.mix?.shares.length === 2")
    d.page.wait_for_timeout(300)
    assert d.ask("e._s.grams.length === 2 && e._s.selected.length === 2 && !e._s.error")


def editor(d: Dashboard) -> None:
    """Price and size, the question about an odd price, the search for a flavour, Back with changes."""
    d.tab("shelf")
    one = d.ask("e._s.data.tobaccos.find((x) => !x.owned && x.name === 'Polarminze').id")
    d.more("kinds")
    d.el("#pq-kinds").fill("Polarminze")
    d.until("e.shadowRoot.querySelectorAll('[data-a=edit]').length === 1")
    d.click("edit", f"[data-id='{one}']")
    d.until("e._s.editing")
    d.el("#nq").click()
    d.page.keyboard.type("ban")
    d.until("e.shadowRoot.querySelectorAll('.editor [data-a=note]').length > 0")
    assert d.el("#nq").input_value() == "ban"
    d.el("[data-f=price]").fill("1890")
    d.el("[data-f=pack_g]").fill("200")
    d.asked.clear()
    d.answer = False
    d.click("save")
    d.page.wait_for_timeout(200)
    assert len(d.asked) == 1 and d.ask("!!e._s.editing"), d.asked
    d.answer = True
    d.el("[data-f=price]").fill("18.9")
    d.click("save")
    d.until("!e._s.editing && e._extra(a).price === 18.9 && e._extra(a).pack_g === 200", one)


def several_kinds(d: Dashboard) -> None:
    """Save and next: the brand stays, the rest is empty, and a kind cannot be added twice."""
    d.more("kinds")
    count = d.ask("e._s.data.tobaccos.length")
    d.click("new")
    d.el("#ebrand").fill("Testmarke")
    d.el("#ename").fill("Erste")
    d.el("#nq").fill("ban")
    d.until("e.shadowRoot.querySelectorAll('.editor [data-a=note]').length > 0")
    d.el(".editor [data-a=note]").first.click()
    d.click("saveNext")
    d.until("e._s.editing?.done?.length === 1 && e._s.data.tobaccos.length === a + 1", count)
    assert d.ask("[e._s.editing.brand, e._s.editing.name, e._s.editing.notes.length]") == ["Testmarke", "", 0]
    assert d.ask("e.shadowRoot.activeElement?.id") == "ename"
    assert not d.ask("e._edited()")  # the brand alone is nothing to lose
    d.page.keyboard.type("erste")
    d.click("saveNext")
    d.until("e._s.edMsg === e._t.edTwice")
    d.el("#ename").fill("Zweite")
    d.click("saveNext")
    d.until("e._s.editing?.done?.length === 2")
    d.click("cancel")
    d.until("!e._s.editing && e._s.impMsg.includes('Testmarke Erste, Testmarke Zweite')")
    assert d.ask("e._s.data.tobaccos.length") == count + 2


def guest_in_the_mixer(d: Dashboard) -> None:
    """A guest is added without leaving the mixer, and is there at once; the mix stays."""
    d.mix()
    chosen = d.ask("e._s.selected.join()")
    if not d.el("[data-a=guestNew]").count():
        d.click("optsToggle")
    d.click("guestNew")
    d.el("#gname").fill("Testgast")
    d.el(".gedit [data-f=likes]").last.select_option("mint")
    d.until("e._s.gd.likes.length === 1")
    assert d.el("#gname").input_value() == "Testgast"
    d.click("guestSave")
    d.until("!e._s.gd && e._here().some((g) => g.name === 'Testgast')")
    assert d.ask("e._s.tab === 'mix' && e._s.selected.join() === a", chosen)
    d.click("guestNew")
    d.el("#gname").fill("Testgast")
    d.click("guestSave")
    d.until("e._s.gMsg")
    d.click("guestCancel")
    d.until("!e._s.gd")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def back_button(d: Dashboard) -> None:
    """Back goes through the pages and the mix stays."""
    d.mix()
    chosen = d.ask("e._s.selected.join()")
    d.tab("mixes")
    d.tab("shelf")
    for page in ("mixes", "mix"):
        d.back()
        d.until("e._s.tab === a", page)
    assert d.ask("e._s.selected.join()") == chosen


def share_and_read(d: Dashboard) -> None:
    """A mix as a QR code; the code brings the same mix back, also on its own page."""
    d.tab("mixes")
    d.click("openMix")
    d.until("e._s.tab === 'mix' && e._s.mix")
    name = d.ask("e._mixEntry(e._s.selected).name")
    d.menu("shareMix")
    d.until("e._s.sharing")
    d.click("qrMake")
    d.until("e._s.sharing.qr")
    link = d.ask("e._s.sharing.qr_link")
    read = d.ask(
        """(async () => { const { qr_link } = e._s.sharing, img = new Image(); img.src = e._s.sharing.qr.url;
        await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const x = c.getContext('2d'); x.drawImage(img, 0, 0); await import(e._static + '/qr/jsQR.js');
        return jsQR(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height)?.data === qr_link })()"""
    )
    assert read, "the QR code cannot be read"
    code = link.split("#", 1)[1]
    d.tab("mixes")
    d.click("imToggle")
    d.el("#shin").fill(code)
    d.click("shRead")
    d.until("e._s.shPrev?.items.length > 1")
    page = d.page.context.new_page()
    page.goto(f"{d.url}mix.html#{code}")
    page.click("button")  # yes, old enough
    page.wait_for_selector(".mix")
    assert page.inner_text("h1") == name, page.inner_text("h1")
    page.close()


def share_the_note(d: Dashboard) -> None:
    """The note goes along only when it is ticked, and then everywhere."""
    d.mix()
    d.el("#mnote").fill("mehr Eis beim nächsten Mal")
    d.el("#mnote").press("Tab")
    d.until("e._mixEntry(e._s.selected)?.note")
    d.menu("shareMix")
    d.until("e._s.sharing")
    d.click("qrMake")
    d.until("e._s.sharing.qr")
    short = d.ask("[e._s.sharing.text.includes('mehr Eis'), e._s.sharing.qr_code.length]")
    d.el("#shnote").check()
    d.until("e._s.sharing.text.includes('mehr Eis') && e._s.sharing.qr")
    assert not short[0] and d.ask("e._s.sharing.qr_code.length") > short[1]
    page = d.page.context.new_page()
    page.goto(f"{d.url}mix.html#{d.ask('e._s.sharing.qr_code')}")
    page.click("button")
    page.wait_for_selector(".mix")
    assert "mehr Eis" in page.inner_text(".mix")
    page.close()


def saved_stays_saved(d: Dashboard) -> None:
    """Moved sliders of a saved mix are offered for saving; a suggestion leaves it alone; the way out of a dead end."""
    d.tab("mixes")
    d.click("openMix")
    d.until("e._s.tab === 'mix' && e._s.mix && e._s.shares")
    key = d.ask("e._curKey()")
    d.until("e.shadowRoot.querySelector('.kept')")
    d.row()
    d.el("#sh-0").fill("33")
    d.el("#sh-0").press("Tab")
    d.until("e._s.shares[0] === 33")
    d.el(".mainsteps [data-a=keepMix]").click()
    d.until(
        "(() => { const m = e._mixEntry(e._s.selected); return m.shares[m.ids.indexOf(e._s.selected[0])] === 33 })()"
    )
    d.until("e.shadowRoot.querySelector('.kept') && e._curKey() === a", key)
    for _ in range(8):  # now and then a saved mix is drawn again: discarding that one would ask first
        d.menu("matchNew")
        d.until("e._mixEntry(e._s.selected) && e._s.mix && e._s.grams")
        d.page.wait_for_timeout(300)
        if d.ask("e._curKey() !== a && e._mixEntry(e._s.selected)?.suggested", key):
            break
    d.row(d.ask("e._locks()[0]"))
    d.click("lock", "[aria-pressed=true]")
    d.menu("discard")
    d.until("!e._s.selected.length")  # every lock was open: nothing stays
    d.ask(
        "(e._s.today.without = e._s.data.families.map((f) => `fam:${f}`), e._s.locks = null, e._s.selected = [], "
        "e._refresh(), 1)"
    )
    d.click("match")
    d.until("e._s.matchMsg")
    d.click("wishClear")
    d.until("!e._s.matchMsg && !e._s.today.without.length")


def diary_and_folds(d: Dashboard) -> None:
    """A diary entry of another day can be corrected; reasons are folded; fruit as a whole in a template; taste."""
    d.tab("mixes")
    d.details()
    d.click("diaryToggle")
    field = d.el("#dform [data-f=result]")
    field.fill("rund")
    assert d.el("#dform input").count() == 2  # result and minutes, the rest is folded
    d.click("dMore")
    d.el("#dform [data-f=day]").fill("2026-01-05")
    n = d.ask("e._s.data.mixes.flatMap((m) => m.diary || []).length")
    d.click("diaryAdd")
    d.until("e._s.data.mixes.flatMap((m) => m.diary || []).length === a", n + 1)
    d.until("e.shadowRoot.querySelector('#dform .okmsg')")
    ts = d.ask("e._s.data.mixes.flatMap((m) => m.diary || []).find((x) => x.result === 'rund').ts")
    assert ts.startswith("2026-01-05"), ts
    d.click("diaryEdit", f"[data-ts='{ts}']")
    assert d.el("#dform [data-f=result]").input_value() == "rund"
    d.el("#dform [data-f=result]").fill("cremig")
    d.click("diaryAdd")
    d.until("e._s.data.mixes.flatMap((m) => m.diary || []).some((x) => x.result === 'cremig')")
    assert d.ask("e._s.data.mixes.flatMap((m) => m.diary || []).length") == n + 1
    d.more("stats")
    d.until("e._s.stats && e.shadowRoot.querySelector('.tbar')")
    d.more("templates")
    d.click("tplNew")
    d.click("tplFam", "[data-v=fruit]")
    assert d.ask("e._s.td.slots[0].families.length") == 7
    d.mix()
    assert d.ask("e.shadowRoot.querySelector('[data-a=whyToggle]').getAttribute('aria-expanded')") == "false"
    d.click("whyToggle")
    assert d.ask("e.shadowRoot.querySelector('[data-a=whyToggle]').nextElementSibling.className") == "why"


def calm_start(d: Dashboard) -> None:
    """Options are folded on the phone and say what counts; a mix shows its tobaccos once; typed grams are one bowl."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    phone = d.ask("innerWidth < 861")
    assert d.el("#opts").count() == (0 if phone else 1)
    if phone:
        d.click("optsToggle")
    d.el("#useup").check()
    d.click("optsToggle")
    assert d.el("#opts").count() == 0
    assert d.el("[data-a=optsToggle] small").inner_text() == d.ask("e._t.useUp")
    d.mix()
    assert d.el(".selrow").count() == 0 and d.el("[data-a=clear]").count() == 1
    d.ask("(e._s.data.heads = [{ id: 'h', name: 'Pod', grams: 12, count: 2 }], e._s.roundsOpen = true, e._render(), 1)")
    d.el("[data-a=rhead]").select_option("h")
    d.until("e._s.rounds[0].count === 2 && e._s.rounds[0].g === 24 && e._s.grams")
    bowl = d.ask("e._t.costBowl")
    assert bowl in d.el(".cost").first.inner_text()
    d.el("[data-a=rg]").fill("12")
    d.el("[data-a=rg]").press("Tab")
    d.until("e._s.rounds[0].g === 12 && e._s.grams")
    d.page.wait_for_timeout(100)
    assert bowl not in d.el(".cost").first.inner_text(), "12 g typed by hand are one bowl"


def open_ones(d: Dashboard) -> None:
    """The tobacco that has been open the longest comes first; an opened card is no wider than it needs to be."""
    d.tab("shelf")
    d.click("quick", "[data-v=open]")
    days = d.ask("[...e.shadowRoot.querySelectorAll('.tcard .face')].map((x) => e._daysOpen(x.dataset.id) ?? -1)")
    assert len(days) > 1 and days == sorted(days, reverse=True), days
    d.click("card")
    assert d.ask("e.shadowRoot.querySelector('.tcard.open').offsetWidth") < 560


def shelf_extras(d: Dashboard) -> None:
    """Sort by what is left; packs and history on the card; a mix with one tobacco from its card."""
    d.tab("shelf")
    d.click("quick", "[data-v=own]")
    if not d.el("[data-c=shelf][data-k=sort]").count():
        d.click("pick", "[data-c=shelf][data-k=open]")
    for order, last in (("least", 1e9), ("most", -1)):
        d.el("[data-c=shelf][data-k=sort]").select_option(order)
        d.page.wait_for_timeout(300)
        left = d.ask(
            "[...e.shadowRoot.querySelectorAll('.tcard .face')].map((x) => e._by[x.dataset.id].stock_g ?? a)", last
        )
        assert len(set(left)) > 1 and left == sorted(left, reverse=order == "most"), left
    d.el("[data-c=shelf][data-k=sort]").select_option("name")
    d.click("pick", "[data-c=shelf][data-k=open]")
    d.click("card")
    d.click("cardMore")
    d.until("e.shadowRoot.querySelector('.cardmore .pack') && e._s.hist?.id === e._s.cardOpen")
    assert d.el(".cardmore h2").count() >= 2 and d.ask("!e._s.editing")
    d.click("cardMore")
    assert d.el(".cardmore").count() == 0
    one = d.ask("e._s.cardOpen")
    d.click("mixWith")
    d.until("e._s.tab === 'mix' && e._s.selected.length > 1 && e._s.mix && e._s.selected.includes(a)", one)
    d.until("e._s.data.mixes.some((m) => m.key === e._curKey())")  # like every mix it is remembered


def shelf_by_place(d: Dashboard) -> None:
    """Only what lies in one place, with the amount there; the card says where a tobacco is."""
    d.tab("shelf")
    d.click("quick", "[data-v=own]")
    ids = "[...e.shadowRoot.querySelectorAll('.tcard .face')].map((x) => x.dataset.id).sort()"
    everything = d.ask(ids)
    place = d.ask("Object.values(e._s.data.places).flatMap((p) => Object.keys(p)).find((k) => k.includes('|'))")
    d.el("[data-c=shelf][data-k=place]").select_option(place)
    d.until(f"{ids}.length < a", len(everything))
    there = d.ask(
        "Object.keys(e._s.data.places).filter((id) => e._s.data.places[id][a] && e._by[id].owned).sort()", place
    )
    assert d.ask(ids) == there and there
    d.click("card")
    assert place.split("|")[1] in d.el(".placeline").inner_text()
    d.click("pick", "[data-c=shelf][data-k=reset]")
    d.until(f"{ids}.length === a", len(everything))


def ask_with_one_tap(d: Dashboard) -> None:
    """The cards on the start page: a mix, another one, and on to the mixer; a card that cannot work says why."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.until("e.shadowRoot.querySelectorAll('.askcard').length === 4")
    assert d.el(".askcard:disabled").count() == d.ask(
        "Object.values(e._s.data.cards).filter((c) => c.missing && c.missing !== 'no_guests').length"
    )
    d.click("askCard", "[data-v=proven]")
    d.until("e._s.ask.res && !e._s.askBusy")
    assert d.el("#askres .cl").count() == d.ask("e._s.ask.res.mix.ids.length") > 1
    d.click("askGo")
    d.until("!e._s.askBusy")
    key = d.ask("e._mixKey(e._s.ask.res.mix.ids)")
    d.click("askTake")
    d.until("e._s.tab === 'mix' && e._s.mix && e._mixEntry(e._s.selected)")
    assert d.ask("e._curKey()") == key


def four_questions(d: Dashboard) -> None:
    """Two kinds of leaf with the slider, strength, no cooling, a flavour that must not be in it; then change an answer."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.click("askOpen")
    d.click("askLeaf", "[data-v=virginia]")
    d.click("askLeaf", "[data-v=dark]")
    d.el("#askleaf").evaluate(
        "(x) => { x.value = 60; x.dispatchEvent(new Event('input', { bubbles: true, composed: true })); }"
    )
    assert "60 %" in d.el("#asksplit").inner_text() and d.ask("e._s.ask.split") == 60
    d.click("askStep", ":not([aria-current])[data-v='1'].btn")
    d.click("askDir", "[data-v=fruity]")
    d.click("askStep", "[data-v='2'].btn")
    d.click("askIce", "[data-v=none]")
    d.click("askStep", "[data-v='3'].btn")
    note = d.ask(
        "e._s.data.tobaccos.find((x) => x.owned && x.notes.length && !e._wishHits(x.notes, ['fam:fresh_cool']).length).notes[0]"
    )
    if not d.el(f"[data-a=askNote][data-v='{note}']").count():
        d.click("askAll")
    d.click("askNote", f"[data-v='{note}']")
    d.click("askNote", f"[data-v='{note}']")
    d.click("askGo")
    d.until("e._s.ask.res && !e._s.askBusy")
    checks = d.ask("e._s.ask.res.checks.map((c) => [c.kind, c.ok])")
    assert [k for k, _ in checks] == ["leaf", "ice", "direction", "without"], checks
    assert ["ice", True] in checks and ["without", True] in checks
    assert d.ask(
        "e._s.ask.res.mix.ids.every((id) => !e._wishHits(e._by[id].notes, ['fam:fresh_cool', a]).length)", note
    )
    assert d.el(".askchecks li").count() == 4
    d.click("askStep", "[data-v='2']")
    d.click("askIce", "[data-v=cold]")
    d.click("askGo")
    d.until("!e._s.askBusy && e._s.ask.res.checks.some((c) => c.goal === 'cold')")
    d.click("askReset")
    assert d.el("#askres").count() == 0 and d.ask("!e._askAny()")


def swipe_a_mix(d: Dashboard) -> None:
    """Finger, buttons and keys: left is not today, right goes into the mix, back undoes, then on to the mixer."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._s.today.passed = [], e._saveToday(), e._refresh(), 1)")
    d.click("swOpen")
    top, idle = "e._s.sw.cards[0].id", "e._s.sw?.cards?.length && !e._s.sw.busy && !e._swFly"
    d.until(idle)
    total, first = d.ask("e._s.sw.cards.length"), d.ask(top)
    d.page.wait_for_timeout(200)
    assert d.ask("e._by[e._s.sw.cards[0].id].name") in d.el("#swlive").inner_text()  # for a screen reader

    def drag(way: int, up: bool = True) -> None:
        d.el("#swcard").scroll_into_view_if_needed()
        box = d.ask("e.shadowRoot.getElementById('swcard').getBoundingClientRect().toJSON()")
        x, y = box["x"] + box["width"] / 2, box["y"] + 150
        d.page.mouse.move(x, y)
        d.page.mouse.down()
        d.page.mouse.move(x + way / 2, y, steps=4)
        d.page.mouse.move(x + way, y, steps=4)
        if up:
            d.page.mouse.up()

    drag(20)  # not far enough: nothing happens
    d.page.wait_for_timeout(300)
    assert d.ask(top) == first
    drag(-150)
    d.until(f"{idle} && {top} !== a", first)
    assert d.ask("e._s.today.passed") == [first] and d.ask("e._s.sw.cards.length") == total - 1
    d.click("swUndo")
    d.until(f"{idle} && {top} === a", first)
    assert d.ask("e._s.today.passed.length") == 0
    drag(150)
    d.until(f"{idle} && e._s.sw.hits.length === 1")
    scores = d.ask("e._s.sw.cards.map((c) => c.score)")
    assert scores and None not in scores and d.el("#swmix .askmix").count() == 0
    d.el("#swcard").focus()
    d.page.keyboard.press("ArrowRight")
    d.until("e._s.sw.hits.length === 2 && !e._s.sw.busy && e._s.sw.mix")
    d.page.keyboard.press("ArrowLeft")
    d.until("e._s.today.passed.length === 1 && !e._swFly")
    assert d.el("#swmix .askmix").count() == 1
    hits = d.ask("e._s.sw.hits")
    d.click("swTake")
    d.until("e._s.tab === 'mix' && e._s.mix && e._mixEntry(e._s.selected)")
    assert d.ask("e._s.selected") == hits


def mix_of_five(d: Dashboard) -> None:
    """Mix and match with five tobaccos."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.el("#size").select_option("5")
    d.click("match")
    d.until("e._s.mix && e._s.selected.length > 2")
    assert d.ask("e._s.size") == 5


def own_words(d: Dashboard) -> None:
    """Hidden without an AI Task entity; with a made-up one: switch on, a sentence, a description, a name."""
    assert d.ask("e._s.data.ai.entities.length") == 0
    d.more("settings")
    assert d.el("#aicard").count() == 0
    d.ask(
        """(() => {
          const real = e._ws.bind(e), ai = { entities: [{ id: "ai_task.demo", name: "Hausmodell" }], on: "" };
          e._ws = async (type, extra) => {
            if (type === "state") return { ...(await real(type, extra)), ai: { ...ai } };
            if (type === "set_ai") { ai.on = extra.entity_id; return { ...ai }; }
            if (type === "say") return extra.text === "?" ? { answers: null, error: "failed" } : { ai: true, guests: [], answers: { leaf: { virginia: 60, dark: 40 }, strength: "", ice: "none", directions: ["fruity"], wanted: [], unwanted: ["mint"] } };
            if (type === "ai_mix") return { text: extra.kind === "name" ? "Roter <Mond>" : "Fruchtig und rund." };
            return real(type, extra);
          };
          e._s.data.ai = { ...ai }; e._render(); return 1; })()"""
    )
    assert d.el("#aicard li").count() == 4  # what is sent and what never is stands above the switch
    d.click("aiOn")
    d.until("e._s.data.ai.on")
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.click("askOpen")
    d.el("#aitext").fill("?")
    d.click("aiSay")
    d.until("e._s.aiSay.msg && !e._s.aiSay.good")
    d.el("#aitext").fill("Ich hätte Lust auf was Fruchtiges mit dunklem Tabak")
    d.click("aiSay")
    d.until("e._s.aiSay.good")
    assert d.ask("[e._s.ask.leaf, e._s.ask.split, e._s.ask.ice, e._s.ask.dirs, e._s.ask.no]") == [
        ["virginia", "dark"],
        60,
        "none",
        ["fruity"],
        ["mint"],
    ]
    assert d.el("#askres").count() == 0  # shown first, mixed only when asked to
    d.click("askGo")
    d.until("e._s.ask.res && !e._s.askBusy")
    d.click("askTake")
    d.until("e._s.tab === 'mix' && e._s.mix && e._mixEntry(e._s.selected)")
    d.menu("aiMix", "[data-v=text]")
    d.until("e._s.aiMix.text")
    d.menu("aiMix", "[data-v=name]")
    d.until("e._s.aiMix.kind === 'name' && e._s.aiMix.text")
    d.click("aiTake")
    d.until("e._s.aiMix.done && e._mixEntry(e._s.selected).name === 'Roter <Mond>'")
    d.more("settings")
    d.click("aiOff")
    d.until("!e._s.data.ai.on")
    d.tab("mix")
    assert d.el(".aimix").count() == 0


def find_things(d: Dashboard) -> None:
    """The search on every page: functions, tobaccos, mixes and guests; the page More is in order."""
    german = d.ask("e._lang") == "de"

    def search(text: str) -> None:
        if d.ask("e._s.tab") != "find":
            d.click("fiOpen")
        d.el("#fiq").fill(text)

    d.click("more")
    spots = "[...e.shadowRoot.querySelectorAll('[data-spot]')].map((x) => x.dataset.spot)"
    listed = d.ask(spots)
    assert d.el(".mgroup h3").count() == 4 and len(set(listed)) == len(listed) >= 20
    assert listed[0] == "timer" and listed[-1] == "backup"
    # a function by its name or by another word for it; back leads to the page before
    d.tab("mixes")
    search("sicherung" if german else "save file")
    assert d.ask(spots) == ["backup"]
    d.el("#fiq").press("Enter")
    d.until("e._s.tab === 'backup'")
    d.back()
    d.until("e._s.tab === 'find'")
    d.click("fiClose")
    d.until("e._s.tab === 'mixes'")
    # every function can be reached from here
    for spot, seen in (("source", "#source #usel"), ("mixIn", "#shin"), ("codes", "#codesfile"), ("view", "#viewcard"), ("newKind", "#ename"), ("mood", "#mood"), ("put", ".putnone, #pq-add, [data-a=putClose]")):  # fmt: skip
        search(d.ask("e._spots().find((x) => x[1] === a)[2]", spot))
        d.el(f"[data-spot={spot}]").click()
        d.until("e.shadowRoot.querySelector(a)", seen)
    # a tobacco of the shelf opens its card, another one the list of all kinds
    own = d.ask("e._s.data.tobaccos.find((x) => x.owned && x.notes.length).name")
    search(own)
    d.el("[data-a=fiTob]").first.click()
    d.until("e._s.tab === 'shelf' && e.shadowRoot.querySelector('.tcard.open')")
    assert own in d.el(".tcard.open").inner_text()
    d.click("pick", "[data-c=shelf][data-k=reset]")
    # a mix, a guest, and nothing
    name = d.ask("e._s.data.mixes.find((m) => m.name && !m.suggested).name")
    search(name)
    d.el("[data-a=openMix]").first.click()
    d.until("e._s.tab === 'mix' && e._mixEntry(e._s.selected)?.name === a", name)
    search("anna")
    d.el("[data-a=fiGuest]").first.click()
    d.until("e._s.tab === 'guests' && e._s.gd")
    search("xyzzy")
    d.until("e.shadowRoot.querySelector('.wrap [role=status]').textContent.trim() === e._t.fnNone")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def what_is_missing(d: Dashboard) -> None:
    """One page with every gap: filled in, the tobacco is gone from it; a mix with a deleted tobacco shows up."""
    d.tab("shelf")
    bare = d.ask("e._s.data.tobaccos.find((x) => x.owned && x.notes.length && !x.from_larder).id")
    d.ask(
        """(async () => { const x = e._by[a];
          await e._ws("save", { tobacco_id: a, brand: x.brand, name: x.name, notes: [], base: x.base || "", strength: x.strength || "", origin: x.origin || "" });
          await e._load(); return 1; })()""",
        bare,
    )
    d.click("shelfMenu")
    assert d.el("#shelfmenu button").count() == 3 and d.el("#source").count() == 0
    d.click("moreItem", "[data-v=gaps]")
    d.until("e._s.tab === 'gaps'")
    before = d.ask("e._gaps().tobaccos.length")
    rows = d.el("[data-a=edit]")
    assert before and rows.count() == d.ask("e._gaps().tobaccos.filter((g) => g.own.length).length")
    first = rows.first.get_attribute("data-id")
    assert first == bare
    rows.first.click()
    d.until("e._s.editing?.id === a", first)
    d.ask("(e._s.editing.notes = ['mint'], e._render(), 1)")
    d.click("save")
    d.until(
        "e._s.tab === 'gaps' && !e._s.editing && !e._gaps().tobaccos.some((g) => g.x.id === a && g.own.length)", first
    )
    # a mix whose tobacco was deleted: the rest goes into the mixer
    d.ask(
        """(() => { const m = structuredClone(e._s.data.mixes.find((x) => !x.suggested && x.ids.length > 2));
          m.key = "gone"; m.name = "Alter Mix"; m.ids[0] = "not-there"; e._s.data.mixes.push(m); e._render(); return 1; })()"""
    )
    left = d.ask("e._s.data.mixes.find((m) => m.key === 'gone').ids.slice(1)")
    d.click("gpOpen")
    d.until("e._s.tab === 'mix' && e._s.selected.join() === a", ",".join(left))


def barcodes(d: Dashboard) -> None:
    """A pack with an odd name is recognised by its barcode, confirmed once; a list is previewed before it counts."""
    d.tab("shelf")
    assert d.el("#unknown").count() == 0  # one line with the number, a tap opens it
    d.click("bcOpen")
    assert "Mitternachtsminze" in d.el("#unknown").inner_text()
    count = d.ask("e._s.data.tobaccos.filter((x) => x.owned).length")
    d.click("bcOk")
    d.until("e._s.data.unknown_packs.length === 0")
    assert d.ask("e._s.data.tobaccos.filter((x) => x.owned).length") == count
    tid = d.ask("e._s.data.tobaccos.find((x) => x.name === 'Mitternachtsminze').id")
    assert d.ask("[e._by[a].owned, e._extra(a).pack_g, e._codesOf(a).length]", tid) == [True, 200, 1]
    # a wrong barcode keeps the editor open and says why
    d.click("card", f'[data-id="{tid}"]')
    d.click("edit", f'[data-id="{tid}"]')
    good = d.el("#eeans").input_value()
    d.el("#eeans").fill(f"{good}, 2000000001013")
    d.click("save")
    d.until("e._s.editing?.codeErr")
    d.el("#eeans").fill(f"{good}, 2000000001043")
    d.click("save")
    d.until("!e._s.editing && e._codesOf(a).length === 2", tid)
    # the list
    d.more("kinds")
    d.click("codesToggle")
    known = d.ask("e._s.data.codes.count")
    text = (
        'ean,brand,name,pack_grams,aromas\n036000291452,Nordlicht,Neuling,25,"Mint,Lemon"\n123,Nordlicht,Falsch,25,\n'
    )
    d.el("#codesfile").set_input_files({"name": "list.csv", "mimeType": "text/csv", "buffer": text.encode()})
    d.until("e._s.codes?.plan")
    assert d.ask("[e._s.codes.plan.new, e._s.codes.plan.bad_count, e._s.data.codes.count]") == [1, 1, known]
    d.click("codesApply")
    d.until("e._s.data.codes.count === a", known + 1)
    d.click("codesLarder")
    d.until("e._s.codes?.plan")
    d.click("codesCancel")


def barcode_on_the_own_shelf(d: Dashboard) -> None:
    """Without Larder: the barcode in the search finds the tobacco of the list."""
    d.ask("e._change('set_source', { use_larder: false })")
    d.until("e._s.data.larder.status !== 'ok'")
    d.tab("shelf")
    d.click("put")
    d.el("#pq-add").fill("2000000001036")
    d.until("e.shadowRoot.getElementById('codehit')")
    d.click("bcPut")
    d.until("e._s.data.tobaccos.some((x) => x.name === 'Sonnendeck' && x.owned)")
    d.el("#pq-add").fill("2000000001050")
    d.until("e._s.codeFind['2000000001050']")
    d.click("new")
    assert d.el("#eeans").input_value() == "2000000001050" and d.el("#ename").input_value() == ""


# draws a barcode: `a` = [code, pixels per stripe, noise, angle]
DRAW_EAN = """
  const draw = ([code, px, noise, angle]) => {
    const L = ['0001101','0011001','0010011','0111101','0100011','0110001','0101111','0111011','0110111','0001011'];
    const P = ['LLLLLL','LLGLGG','LLGGLG','LLGGGL','LGLLGG','LGGLLG','LGGGLL','LGLGLG','LGLGGL','LGGLGL'];
    const neg = (x) => [...x].map((b) => 1 - b).join(''), rev = (x) => [...x].reverse().join('');
    const long = code.length === 13, all = long ? code.slice(1) : code, half = all.length / 2;
    const bars = '101' + [...all.slice(0, half)].map((d, i) => (long && P[code[0]][i] === 'G' ? rev(neg(L[d])) : L[d])).join('')
      + '01010' + [...all.slice(half)].map((d) => neg(L[d])).join('') + '101';
    const c = document.createElement('canvas'); c.width = 900; c.height = 700;
    const x = c.getContext('2d'); x.fillStyle = '#9a8f80'; x.fillRect(0, 0, 900, 700);
    x.translate(450, 350); x.rotate(angle * Math.PI / 180);
    const w = bars.length * px; x.fillStyle = '#eee'; x.fillRect(-w / 2 - 12 * px, -150, w + 24 * px, 300);
    x.fillStyle = '#222'; [...bars].forEach((b, i) => { if (b === '1') x.fillRect(i * px - w / 2, -120, px, 240); });
    const im = x.getImageData(0, 0, 900, 700); let r = 7;
    for (let i = 0; i < im.data.length; i += 4) { r = (r * 16807) % 2147483647; const n = (r / 2147483647 - 0.5) * noise; for (let k = 0; k < 3; k++) im.data[i + k] += n; }
    x.putImageData(im, 0, 0); x.resetTransform();
    return c;
  };
"""


def barcode_scanner(d: Dashboard) -> None:
    """The reader finds barcodes in pictures; camera, photo and the app of Home Assistant lead to the tobacco."""
    read = f"""(async () => {{ {DRAW_EAN}
        const m = await import(e._static + '/panel/scanner.js'), c = draw(a);
        return m.eanText(c.getContext('2d').getImageData(0, 0, 900, 700).data, 900, 700); }})()"""
    for code in ("2000000001036", "4006381333931", "0036000291452", "9780201379624", "40170725"):
        for px, noise, angle in ((5, 0, 0), (3, 40, 4), (2.4, 20, 0), (4, 30, 180), (4, 30, 90), (4, 30, -8)):
            assert d.ask(read, [code, px, noise, angle]) == code, (code, px, noise, angle)
    assert (
        d.ask(
            read.replace("draw(a)", "draw(a.concat(0)); c.getContext('2d').fillRect(0, 0, 900, 700)"),
            ["40170725", 4, 0],
        )
        == ""
    )
    # with Larder the packs are put away there: its own scanner opens
    d.tab("shelf")
    d.ask(
        "(() => { e._hass.panels = { ...e._hass.panels, larder: {} }; window.went = []; history.pushState = (x, y, url) => went.push(url); })()"
    )
    d.click("put")
    d.click("openLarder", '[data-v="putaway"]')
    assert "/larder?scan=putaway" in d.ask("went")
    d.ask("e._change('set_source', { use_larder: false })")
    d.until("e._s.data.larder.status !== 'ok'")
    d.tab("shelf")
    d.click("put")
    # the camera shows a pack of the list
    d.ask(f"""(() => {{ {DRAW_EAN}
        delete globalThis.BarcodeDetector;
        const c = draw(['2000000001036', 4, 20, 3]), x = c.getContext('2d');
        setInterval(() => x.fillRect(0, 0, 1, 1), 40);
        navigator.mediaDevices.getUserMedia = async () => c.captureStream(20); }})()""")
    d.click("eanScan")
    d.until("e.shadowRoot.getElementById('codehit')")
    assert d.ask("!e._scanStop && !document.querySelector('video')")
    d.click("bcPut")
    d.until("e._s.data.tobaccos.some((x) => x.name === 'Sonnendeck' && x.owned) && !e._s.f.add.q")
    # a photo of the same pack: it is there already
    d.ask(f"""new Promise((ok) => {{ {DRAW_EAN}
        draw(['2000000001036', 4, 20, 0]).toBlob((b) => ok(e._eanFile(b))); }})""")
    d.until("e._s.f.add.q === '2000000001036'")
    assert d.ask("e.shadowRoot.querySelectorAll('[data-a=putGo]').length") == 0
    # the scanner of the app: something else first, then an unknown pack
    d.ask("""(() => { const app = { sent: [], config: { hasBarCodeScanner: 1 }, addCommandHandler(f) { this._commandHandler = f; }, fireMessage(m) { this.sent.push(m.type); }, _commandHandler: () => true };
        app.first = app._commandHandler; window.app = app; const auth = e._hass.auth || {}; auth.external = app; e._hass.auth = auth; e._render(); })()""")
    d.click("eanScan")
    d.ask("app._commandHandler({ command: 'bar_code/scan_result', payload: { rawValue: 'https://example.com' } })")
    d.ask("app._commandHandler({ command: 'bar_code/scan_result', payload: { rawValue: '2000000001050' } })")
    assert d.ask("[app.sent.join(), app._commandHandler === app.first]") == [
        "bar_code/scan,bar_code/notify,bar_code/close",
        True,
    ]
    d.until("e._s.codeFind['2000000001050']")
    d.click("new")
    d.click("eanScan")
    d.ask("app._commandHandler({ command: 'bar_code/scan_result', payload: { rawValue: '40170725' } })")
    assert d.el("#eeans").input_value() == "2000000001050, 40170725"
    d.click("eanScan")
    d.ask("app._commandHandler({ command: 'bar_code/aborted' })")
    assert d.ask("app._commandHandler === app.first && !e._scanStop")


def session_timer(d: Dashboard) -> None:
    """A heat plan from the start to the end, seen from every page; the clock of the browser is moved."""
    # the engine keeps the real time, so the steps are made due by taking minutes away
    d.mix()
    d.menu("moreItem", "[data-v=timer]")
    d.until("e._s.tm && e._s.tmc")
    d.click("tmPick", "[data-id=ehmd]")
    d.click("tmEdit")
    d.el("#tm-minutes-0").fill("9")
    d.el("#tm-minutes-0").press("Tab")
    d.until("e._s.tmd.steps[0].minutes === 9")
    d.click("tmStepAdd")
    d.click("tmStepDel", '[data-i="3"]')
    d.click("tmEdit")
    d.until("!e._s.tmEdit && e._tmChanged()")
    d.click("tmStart")
    d.until("e._session()?.temp === 310")
    assert d.ask("e._session().mix.ids.length") >= 2
    first = d.el(".tmbig").inner_text()
    d.until("e.shadowRoot.querySelector('.tmbig').textContent.trim() !== a", first)
    # the line on the other pages
    d.tab("shelf")
    assert "9:0" in first or "8:5" in first
    d.el(".tmbar").click()
    d.click("tmDo", "[data-v=pause]")
    d.until("e._session().state === 'paused'")
    d.click("tmDo", "[data-v=resume]")
    d.until("e._session().state === 'running'")
    for index, temp in ((1, 310), (2, 285)):
        d.ask("e._tmDo('timer_do', { what: 'extend', minutes: -60 })")
        d.until("e._session().index === a[0] && e._session().temp === a[1]", [index, temp])
    d.click("tmDo", "[data-v=skip]")
    d.until("e._session().state === 'smoking' && e._session().temp === 265")
    d.click("tmEndAsk")
    d.click("tmDo", "[data-v=end]")
    d.until("!e._session() && e._s.tm.last")
    assert d.ask("!e.shadowRoot.getElementById('tmoffer')")  # over after a moment: nothing to note
    # a session that seems to have started an hour ago is offered for the diary, once
    d.ask("""(() => { const ws = e._ws.bind(e); e._ws = async (type, extra) => {
        const r = await ws(type, extra);
        if (r?.last && !r.last.noted) r.last.started -= 3600;
        return r; }; })()""")
    d.click("tmPick", "[data-id=ehmd]")
    d.click("tmStart")
    d.until("e._session()")
    assert d.ask("e._session().mix") is None, "nothing is chosen by itself"
    count = d.ask("e._s.data.mixes.reduce((n, m) => n + m.diary.length, 0)")
    d.ask("e._tmDo('timer_do', { what: 'end' })")
    d.until("e.shadowRoot.getElementById('tmoffer')")
    assert d.el("#tmoffer #tmmix").input_value() == "" and d.el("[data-a=tmNote][data-v=yes]").is_disabled()
    d.el("#tmoffer #tmmix").select_option("now")
    d.until("e._s.data.timer.last.mix")
    d.tab("shelf")
    d.el(".tmbar").click()
    d.el("#tmresult").fill("Rund")
    d.click("tmNote", "[data-v=yes]")
    d.until("e._s.tmNoted && e._s.data.mixes.reduce((n, m) => n + m.diary.length, 0) === a", count + 1)
    # coals wait for "Done"; the plan is saved under a new name
    d.click("tmPick", "[data-id=coal-quick]")
    d.click("tmEdit")
    d.click("tmSave", "[data-v=new]")
    d.until("e._s.tm.plans.length === 5 && e._s.tmd.name")
    d.click("tmStart")
    d.until("e._session()")
    d.ask("e._tmDo('timer_do', { what: 'extend', minutes: -60 })")
    d.until("e._session().state === 'waiting'")
    d.click("tmDo", "[data-v=done]")
    d.until("e._session().index === 1")
    d.click("tmEndAsk")
    d.click("tmDo", "[data-v=end]")
    d.until("!e._session()")


def automatic_heat(d: Dashboard) -> None:
    """The programme of the Xkah: it stops by itself, another round counts from the start again."""
    d.mix()
    d.menu("moreItem", "[data-v=timer]")
    d.until("e._s.tm && e._s.tmc")
    d.click("tmPick", "[data-id=xkah-auto]")
    times = "[...e.shadowRoot.querySelectorAll('.tmsteps .w')].map((x) => x.textContent.match(/[0-9]+/)[0]).join()"
    assert d.ask(times) == "8,55,58"
    d.click("tmStart")
    d.until("e._session() && !e._session().temp")
    for index in (1, 2):
        d.ask("e._tmDo('timer_do', { what: 'extend', minutes: -60 })")
        d.until("e._session().index === a", index)
    d.ask("e._tmDo('timer_do', { what: 'extend', minutes: -60 })")
    d.until("e._session().state === 'waiting'")
    d.click("tmDo", "[data-v=done]")
    d.until("e._session().state === 'running' && e._session().index === 0")
    d.click("tmEndAsk")
    d.click("tmDo", "[data-v=end]")
    d.until("!e._session()")


def mood_and_classics(d: Dashboard) -> None:
    """A few words make a mix and find saved ones; a classic is filled from the shelf."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.until("e.shadowRoot.getElementById('ways')")
    german = d.ask("e._lang") == "de"
    d.way("mood")
    d.el("#mood").fill("fruchtig ohne Minze, Blubb" if german else "fruity without mint, blubb")
    d.el("#mood").press("Enter")
    d.until("e._s.today.mood && e._s.selected.length >= 2 && e._s.mix")
    d.until("e.shadowRoot.querySelector('.mainsteps')")
    assert d.ask("e._s.today.mood.words.map((w) => (w.no ? '-' : '') + (w.mood || w.note)).join()") == "fruity,-mint"
    assert d.ask("e._s.today.mood.unknown.length") == 1
    notes = "e._s.selected.flatMap((id) => e._by[id].notes)"
    assert not d.ask(f"{notes}.some((n) => /mint|menthol/.test(n))")
    d.way("mood")
    assert "lubb" in d.el(".mdun").first.inner_text()
    d.click("moodClear")
    d.until("!e._s.today.mood")
    # nothing understood: it says so and mixes nothing
    before = d.ask("e._s.selected.join()")
    d.el("#mood").fill("xyz")
    d.click("moodGo")
    d.until("e._s.moodMsg")
    assert d.ask("e._s.selected.join()") == before
    # a classic: every flavour is in it
    d.click("classicAll")
    d.until("e.shadowRoot.querySelector('.clrow')")
    name = d.el(".classic").first.get_attribute("data-id")
    d.click("classicGo")
    d.until("e._s.usedTemplate === a", name)
    wanted = d.ask("e._s.data.classics.find((c) => c.id === a).notes", name)
    assert d.ask(f"a.every((w) => e._wishHits({notes}, [w]).length)", wanted), (name, wanted)
    # the same words among the saved mixes
    d.tab("mixes")
    d.el("#mq").fill("frisch" if german else "fresh")
    d.until("e._s.mixMood && e.shadowRoot.querySelector('.mdheard')")
    keys = d.ask("e._s.mixMood.words[0].keys.filter((k) => !e._s.data.mixes.find((m) => m.key === k).suggested)")
    assert keys and d.el("[data-a=mixRow]").count() >= len(keys)
    d.el("#mq").fill("frisch ohne Mango" if german else "fresh without mango")
    d.until("e._s.mixMood?.words.length === 2")
    assert 0 < d.el("[data-a=mixRow]").count() < 5


def learned_shares(d: Dashboard) -> None:
    """Four kept mixes with less mint: the next one starts with less, says so, and it can be forgotten."""
    d.tab("mix")
    pairs = d.ask("""(() => { const own = e._s.data.tobaccos.filter((x) => x.owned);
        const mint = own.find((x) => x.notes.length && x.notes.every((n) => /mint|ice/.test(n)));
        const rest = own.filter((x) => x.notes.length && !x.notes.some((n) => /mint|ice|menthol/.test(n)));
        return rest.slice(0, 5).map((x) => [x.id, mint.id]); })()""")
    assert len(pairs) == 5
    d.ask("e._ws('habits_set', { forget: true }).then(() => 1)")  # the mixes of the demo say something else
    start = "e._ws('suggest', { selected: a, limit: 1 }).then((r) => r.mix)"
    before = d.ask(start, pairs[4])
    for pair in pairs[:4]:
        d.ask("e._ws('mix_save', { ids: a, shares: [97, 3], rating: 5 }).then(() => 1)", pair)
    after = d.ask(start, pairs[4])
    assert after["shares"][1] < before["shares"][1] and after["habits"][0]["less"], (before, after)
    d.ask(
        "e._load().then(() => { e._s.selected = a; e._s.shares = null; return e._refresh(); }).then(() => 1)", pairs[4]
    )
    d.until("e.shadowRoot.querySelector('.glad [data-v=stats]')")
    d.el(".glad [data-v=stats]").click()
    d.until("e.shadowRoot.querySelector('#habits .statrow')")
    d.el("#habiton").uncheck()
    d.until("e._s.data.habits.on === false")
    assert d.ask(start, pairs[4])["shares"] == before["shares"]
    d.el("#habiton").check()
    d.until("e._s.data.habits.on")
    d.click("habitForget")
    d.until("!e._s.data.habits.learned.length")
    assert d.ask(start, pairs[4])["shares"] == before["shares"]


def correct_an_estimate(d: Dashboard) -> None:
    """The diary says mint is too much: look at it, take it, undo it, take it back; the saved mixes stay."""
    saved = d.ask("JSON.stringify(e._s.data.mixes.map((m) => m.shares))")
    assert d.ask("e._s.data.tuning_open") == 1
    d.more("stats")
    d.el("#tuning .tunew[data-note=mint]").wait_for()
    one = d.ask("e._s.tuning.suggest[0]")
    at = [i for i, (x, y) in enumerate(zip(one["before"], one["after"], strict=True)) if y < x]
    assert at and one["agree"] == 4 and one["mixes"] == 2, one
    start = "e._ws('suggest', { selected: a, limit: 1 }).then((r) => r.mix)"
    assert d.ask(start, one["ids"])["shares"] == one["before"]
    d.click("tuYes")
    d.until("e._s.tuning.active.length === 1 && !e._s.tuning.suggest.length")
    got = d.ask(start, one["ids"])
    assert got["shares"] == one["after"] and got["habits"][0]["tuned"], got
    d.click("tuUndo")
    d.until("e._s.tuning.suggest.length === 1")
    d.click("tuYes")
    d.until("e._s.tuning.active.length === 1")
    d.ask("e._s.selected = a, e._s.shares = null, e._refresh().then(() => 1)", one["ids"])
    d.tab("mix")
    d.el(".glad [data-v=stats]").click()
    d.click("tuBack")
    d.until("!e._s.tuning.active.length && !e._s.tuning.suggest.length")
    assert d.ask(start, one["ids"])["shares"] == one["before"]
    assert d.ask("JSON.stringify(e._s.data.mixes.map((m) => m.shares))") == saved


def rate_a_tobacco(d: Dashboard) -> None:
    """Taste, tolerability, heat and a note on the shelf card and in the editor; filters, and hints in the mixer."""
    d.tab("shelf")
    first, second = d.ask("e._s.data.tobaccos.filter((x) => x.owned && !e._s.data.opinions[x.id]).map((x) => x.id)")[:2]
    d.click("card", f"[data-id='{first}']")
    d.click("op", "[data-f=taste][data-v='1']")
    d.until("e._s.data.opinions[a]?.taste === 1", first)
    d.click("op", "[data-f=tolerate][data-v='2']")
    d.until("e._s.data.opinions[a]?.tolerate === 2", first)
    d.click("op", "[data-f=heat][data-v=much]")
    d.until("e._s.data.opinions[a]?.heat === 'much'", first)
    d.el("[data-a=opNote]").fill("Nur abends")
    d.el("[data-a=opNote]").press("Tab")
    d.until("e._s.data.opinions[a]?.note === 'Nur abends'", first)
    d.click("op", "[data-f=heat][data-v=much]")  # a second tap takes it back
    d.until("!e._s.data.opinions[a].heat", first)
    d.click("op", "[data-f=heat][data-v=much]")
    d.until("e._s.data.opinions[a].heat === 'much'", first)
    d.click("pick", "[data-k=open]")
    d.el("[data-a=pf][data-k=tolerate]").select_option("bad")
    d.until("e.shadowRoot.querySelectorAll('.tcard').length === 1")
    d.click("pick", "[data-k=reset]")
    d.el("[data-a=pf][data-k=sort]").select_option("taste")
    d.until("e.shadowRoot.querySelector('.tcard .face').dataset.id === a", d.ask(TOP))
    # in the editor it is saved together with the rest
    d.click("card", f"[data-id='{second}']")
    d.click("edit", f"[data-id='{second}']")
    d.click("op", "[data-f=heat][data-v=little]")
    assert not d.ask("e._s.data.opinions[a]", second)
    d.click("save")
    d.until("e._s.data.opinions[a]?.heat === 'little' && !e._s.editing", second)
    d.ask("(e._s.selected = a, e._s.shares = null, e._s.tab = 'mix', e._refresh(), 1)", [first, second])
    d.until("e.shadowRoot.querySelectorAll('.sheet .warn').length >= 3")


TOP = """e._s.data.tobaccos.filter((x) => x.owned).sort((x, y) => (e._s.data.opinions[y.id]?.taste || 0)
    - (e._s.data.opinions[x.id]?.taste || 0))[0].id"""


def never_again(d: Dashboard) -> None:
    """A mix and a pair are blocked in the mixer, listed under "More" and allowed again."""
    ids = d.suggestion().split("|")
    d.menu("blAsk")
    d.click("blMix")
    d.until("e._s.data.blocked.length === 1 && e.shadowRoot.querySelector('.blbox [data-a=blUndo]')")
    assert d.ask("e._mixEntry(e._s.selected) != null"), "the mix itself stays"
    d.menu("blAsk")
    d.click("blPair")
    d.until("e._s.data.blocked.length === 2")
    pair = d.ask("e._s.data.blocked.find((b) => b.pair).ids")
    assert set(pair) <= set(ids)
    fits = d.ask("e._ws('suggest', { selected: [a[0]], limit: 50 }).then((r) => r.suggestions.map((x) => x.id))", pair)
    assert fits and pair[1] not in fits
    d.more("blocked")
    assert d.el(".item [data-a=blUndo]").count() == 2
    d.click("blUndo")
    d.until("e._s.data.blocked.length === 1")
    d.click("blUndo")
    d.until("e._s.data.blocked.length === 0")
    # a bad rating offers it, the lists have a button
    key = d.suggestion()
    d.click("rate", "[data-n='2']")
    d.until("e._s.data.mixes.find((m) => m.key === a).rating === 2", key)
    d.until("e.shadowRoot.querySelector('.blbox [data-a=blAsk]')")
    d.tab("mixes")
    d.details(key)
    d.click("blMix", f"[data-k='{key}']")
    d.until("e._s.data.blocked.length === 1 && e._s.data.mixes.some((m) => m.key === a)", key)


def order_in_the_mixes(d: Dashboard) -> None:
    """Collections, sorting and filters that stay on the device, and the bin."""
    d.tab("mixes")
    assert not d.el("#odsort, .odsets, #odfoot").count()  # a short list looks as before
    d.details()
    first = d.ask("e._s.mixOpen")
    d.click("odNew")
    d.el("#odname").fill("Sommer")
    d.el("#odname").press("Enter")
    d.until("e._s.data.mixes.find((m) => m.key === a).sets.length === 1", first)
    d.el(".odsets [data-a=odSet]").nth(1).click()
    d.until("e.shadowRoot.querySelectorAll('.mxr').length === 1")
    assert d.ask("e.shadowRoot.querySelector('.odn').innerText").strip()
    make = "(async () => { const L = e._s.data.tobaccos.filter((x) => x.notes.length).map((x) => x.id); for (let i = 1; i < 7; i++) await e._ws('mix_save', { ids: [L[0], L[i]], shares: [50, 50], rating: i % 5 + 1, name: `Mix ${9 - i}` }); await e._reloadMixes(); })()"
    d.ask(make)
    d.click("odClear")
    d.el("#odsort").select_option("name")
    d.until("e._s.od.sort === 'name' && e._s.mixOrder")
    names = d.ask("[...e.shadowRoot.querySelectorAll('.mxr strong')].map((x) => x.innerText)")
    assert len(names) >= 8 and [n for n in names if n.startswith("Mix ")] == [f"Mix {i}" for i in range(3, 9)]
    d.el("#odsort").select_option("stars")
    d.until("e._s.od.sort === 'stars' && e._s.mixOrder")
    stars = d.ask(
        "e._s.mixOrder.map((k) => e._s.data.mixes.find((m) => m.key === k)).filter((m) => !m.suggested).map((m) => m.rating)"
    )
    assert stars == sorted(stars, reverse=True)
    d.el("#odstock").check()
    d.until("e._s.od.stock")
    d.until(
        "[...e.shadowRoot.querySelectorAll('.mxhead')].every((x) => e._enough(e._s.data.mixes.find((m) => m.key === x.dataset.k)))"
    )
    assert d.ask("JSON.parse(localStorage.getItem('hookah_mixer_mixlist')).sort") == "stars"
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    d.click("odClear")
    if not d.ask("e._s.mixOpen"):
        d.details(first)
    key = d.ask("e._s.mixOpen")
    was = d.ask("JSON.stringify(e._s.data.mixes.find((m) => m.key === a).diary)", key)
    d.click("delMix", f"[data-k='{key}']")
    d.until("e._s.data.bin.length === 1")
    d.click("odOpen", "[data-v=bin]")
    d.click("odBack")
    d.until("!e._s.data.bin.length")
    assert d.ask("JSON.stringify(e._s.data.mixes.find((m) => m.key === a).diary)", key) == was
    d.click("delMix", f"[data-k='{key}']")
    d.until("e._s.data.bin.length === 1")
    if not d.el("[data-a=odKill]").count():
        d.click("odOpen", "[data-v=bin]")
    d.answer = False
    d.click("odKill")
    assert d.asked and d.ask("e._s.data.bin.length") == 1
    d.answer = True
    d.click("odKill")
    d.until("!e._s.data.bin.length")
    d.click("odOpen", "[data-v=sets]")
    count = d.ask("e._s.data.mixes.length")
    d.click("odDel")
    d.until("!e._s.data.collections.length")
    assert d.ask("e._s.data.mixes.length") == count
    d.click("odUndo")
    d.until("e._s.data.collections.length === 1")


def compact_mixes(d: Dashboard) -> None:
    """A short line per saved mix; the rest opens with a tap, one at a time, and reading a mix is on top."""
    d.tab("mixes")
    count = d.ask("e._s.data.mixes.filter((m) => !m.suggested).length")
    assert d.el("[data-a=mixRow]").count() == count
    heights = d.ask("[...e.shadowRoot.querySelectorAll('.mxr')].map((x) => x.offsetHeight)")
    assert max(heights) < 135, heights
    assert not d.el(".cost, [data-a=diaryToggle], .mxr [data-a=delMix]").count()
    # measured in the page: the dashboard may draw itself anew between two calls from here
    top = d.ask("e.shadowRoot.querySelector('[data-a=imToggle]').getBoundingClientRect().top")
    assert top < 300, top
    d.details()
    first = d.ask("e._s.mixOpen")
    was = d.ask("!!e._s.data.mixes.find((m) => m.key === a).favorite", first)
    d.click("fav", f"[data-k='{first}']")
    d.until("!!e._s.data.mixes.find((m) => m.key === a[0]).favorite !== a[1]", [first, was])
    assert d.ask("e._s.mixOpen") == first and d.el(".mxmore").count() == 1
    d.details()  # another one closes the first
    assert d.ask("e._s.mixOpen") != first and d.el(".mxmore").count() == 1
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    d.click("mixRow", "[aria-expanded=true]")
    d.until("!e.shadowRoot.querySelector('.mxmore')")
    d.click("imToggle")
    assert d.el("#shin").is_visible()
    d.tab("shelf")
    d.tab("mixes")
    assert not d.el("#shin").count()


def evening(d: Dashboard) -> None:
    """Plan three bowls, replace one, open one in the mixer, and pack them all."""
    d.more("evening")
    saved = d.ask("e._s.data.mixes.length")
    d.click("evPlan")
    d.until("!e._s.evBusy && e._s.ev.bowls.length === 3")
    levels = d.ask("e._s.ev.bowls.map((b) => b.level)")
    assert levels == sorted(levels)
    assert d.el(".evb").count() == 3
    assert d.ask("e._s.data.mixes.length") == saved
    short = "e._s.ev.bowls.flatMap((b) => b.ids).every((id) => { const x = e._by[id]; return x.stock_g == null || e._s.ev.bowls.reduce((n, b) => n + (b.ids.includes(id) ? e._evGrams(b)[b.ids.indexOf(id)] : 0), 0) <= x.stock_g + 0.2 })"
    assert d.ask(short)
    before = d.ask("e._s.ev.bowls.map((b) => b.ids.join())")
    d.click("evOther", "[data-i='1']")
    d.until("!e._s.evBusy && e._s.ev.bowls[1].ids.join() !== a", before[1])
    now = d.ask("e._s.ev.bowls.map((b) => b.ids.join())")
    assert [now[0], now[2]] == [before[0], before[2]]
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    # the plan survives a new start of the page
    d.ask("(e._s.ev = null, e._render(), 1)")
    assert d.ask("e._s.ev.bowls.map((b) => b.ids.join())") == now
    d.click("evOpen", "[data-i='1']")
    d.until("e._s.tab === 'mix' && e._s.selected.join() === a && e._s.mix", now[1])
    d.more("evening")
    d.click("evBagAll")
    d.until("!e._s.evBusy && e._s.ev.bowls.every((b) => b.bag)")
    assert d.ask("e._s.ev.bowls.every((b) => e._s.data.bag.bowls[e._mixKey(b.ids)] === 1)")
    d.click("evClear")
    d.until("!e._s.ev.bowls.length")


def what_if(d: Dashboard) -> None:
    """Look at a tobacco before buying it: from the shopping page and from the kinds, and open one of its mixes."""
    d.more("shopping")
    d.until("e._s.buy && !e._s.buy.error")
    saved = d.ask("e._s.data.mixes.length")
    d.click("wiOpen")
    d.until("e._s.tab === 'whatif' && e._s.wi?.res?.mixes?.length")
    first = d.ask("e._s.wi.id")
    assert not d.ask("e._by[e._s.wi.id].owned")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    d.back()
    d.until("e._s.tab === 'shopping'")
    d.click("wiPick")
    d.el("#pq-whatif").fill("kirsch")
    d.click("wiOpen")
    d.until("e._s.wi?.res && e._s.wi.id !== a", first)
    d.back()
    d.until("e._s.tab === 'whatif' && !e._s.wi")
    d.click("wiBack")
    d.until("e._s.tab === 'shopping'")
    d.more("kinds")
    d.click("wiOpen")
    d.until("e._s.wi?.res?.mixes?.length")
    ids = d.ask("e._s.wi.res.mixes[0].ids.join()")
    d.click("wiMix")
    d.until("e._s.tab === 'mix' && e._s.selected.join() === a && e._s.mix", ids)
    assert d.ask("e._s.data.mixes.length") == saved


def year_in_review(d: Dashboard) -> None:
    """The year with its favourite, and the picture without guests."""
    d.more("year")
    d.until("e._s.yr")
    assert d.ask("e._s.yr.favorite && e._s.yr.tobaccos.length && e._s.yr.sessions > 0")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    text = d.el(".wrap").inner_text()
    for bad in ("undefined", "NaN", "Invalid", "{y}", "{g}"):
        assert bad not in text, bad
    # the name of a guest in the name of a mix does not get into the picture
    assert "Anna" not in d.ask("e._yrMixName({ name: 'Mix for Anna', ids: e._s.yr.favorite.ids })")
    d.click("yrPic")
    d.until("e._s.yrPic?.blob.size > 20000")
    with d.page.expect_download() as file:
        d.click("yrSave")
    assert file.value.suggested_filename.endswith(".png")


def name_of_an_old_pack(d: Dashboard) -> None:
    """A tobacco of Larder's history that nobody knows has a circle, too, and the user can say which one it is."""
    d.more("year")
    d.until("e._s.yr")
    rows = "e.shadowRoot.querySelectorAll('.yrgrid .statrow .tin').length"
    before = d.ask(rows)
    row = "{ id: '', label: 'Nordlicht Alte Dose', product: 'Alte Dose', brand: 'Nordlicht', grams: 5 }"
    d.ask(f"(e._s.yr.tobaccos.push({row}), e._render(), 1)")
    assert d.ask(rows) == before + 1
    d.click("nmAsk")
    tid = d.ask("e._s.data.tobaccos.find((x) => x.name === 'Mango Tango').id")
    d.el(".nmpick").select_option(tid)
    d.until("e._s.nmDone?.id === a && e.shadowRoot.querySelector('[data-a=nmUndo]')", tid)
    d.click("nmUndo")
    d.until("!e._s.nmDone")


def diary_by_date(d: Dashboard) -> None:
    """All sessions month by month: a marked day shows its entries, which can be changed, deleted and opened."""
    entries = "e._s.data.mixes.flatMap((m) => m.diary || [])"
    d.more("days")
    d.page.wait_for_timeout(300)
    n, shown, months = d.ask(f"{entries}.length"), 0, 0
    d.ask("(e._s.calMonth = e._calEntries().at(-1).day.slice(0, 7), e._render(), 1)")
    assert d.el("[data-a=calStep][data-v='-1']").is_disabled()
    while True:
        assert d.el(".cday").count() == d.ask("(([y, m]) => new Date(y, m, 0).getDate())(e._calMonth().split('-'))")
        shown += d.el("#callist .statrow").count()
        months += 1
        if d.el("[data-a=calStep][data-v='1']").is_disabled():
            break
        d.click("calStep", "[data-v='1']")
    assert shown == n > 3 and months > 1, (shown, n, months)
    # with the keyboard as well: a day, then its entry
    d.ask("(e._s.calMonth = e._calEntries().at(-1).day.slice(0, 7), e._render(), 1)")
    day = d.el(".cday.has").first
    day.focus()
    day.press("Enter")
    d.until("e._s.calDay && e.shadowRoot.querySelector('.cday.on')")
    assert d.el(".cday.on").get_attribute("aria-pressed") == "true" and ":" in d.el(".cday.on").get_attribute(
        "aria-label"
    )
    d.click("diaryEdit")
    d.el("#dform [data-f=result]").fill("aus dem Kalender")
    d.el("#dform [data-f=day]").fill("2026-02-03")
    d.click("diaryAdd")
    d.until("e._s.calDay === '2026-02-03' && e.shadowRoot.querySelector('#callist .okmsg')")
    assert "aus dem Kalender" in d.el("#callist").inner_text() and d.ask(f"{entries}.length") == n
    d.click("calStep", "[data-v='1']")
    assert d.el("#callist .statrow").count() == 0 and d.el("[data-a=calGo]").count() == 2
    d.click("calGo", "[data-v='2026-02']")
    d.click("openMix")
    d.until("e._s.tab === 'mix' && e._s.mix")
    d.back()
    d.until("e._s.tab === 'days' && e._calMonth() === '2026-02'")
    d.click("diaryDel")
    d.until(f"{entries}.length === a", n - 1)
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def one_mix_after_the_other(d: Dashboard) -> None:
    """Clear at the top with a way back; smoked, next mix, smoked: each has its own entry, nothing is deducted twice."""
    grams = "e._s.data.tobaccos.reduce((n, x) => n + (x.stock_g || 0), 0)"
    entries = "e._s.data.mixes.flatMap((m) => m.diary || [])"
    d.ask("e._boxDo('ready_drop', { ready_id: 'r1' }).then(() => 1)")  # "Next mix" could draw this one
    d.mix()
    d.click("ingOpen", f"[data-id='{d.ask('e._s.selected[1]')}']")
    d.click("lock")
    now = "JSON.stringify([e._s.selected, e._s.shares, e._locks()])"
    was = d.ask(now)
    d.ask("(e._s.rounds = [{ headId: null, count: 1, g: 123.5 }], e._refresh(), 1)")
    d.until("e._s.grams")
    d.ask("scrollTo(0, 0)")
    assert d.el("[data-a=clear]").count() == 1
    box, amount = d.el("[data-a=clear]").bounding_box(), d.el("[data-a=roundsToggle]").bounding_box()
    assert box["y"] + box["height"] < d.ask("innerHeight") and box["y"] == amount["y"], "in sight, in one line"
    d.click("clear")
    d.until("!e._s.selected.length && e.shadowRoot.getElementById('cleared')")
    box = d.el("[data-a=match]").first.bounding_box()
    assert box["y"] + box["height"] < d.ask("innerHeight")
    d.click("clearUndo")
    d.until("e._s.mix && e._s.grams")
    assert d.ask(now) == was
    d.ask("(e._s.rounds = [{ headId: null, count: 1, g: 10 }], e._refresh(), 1)")
    d.until("e._s.grams")
    for _ in range(2):
        before, n, turn = d.ask(grams), d.ask(f"{entries}.length"), d.ask("e._turn")
        d.menu("smoke")
        d.until("e._s.took?.booked && !e._s.taking")
        d.until(f"Math.abs(a - {grams} - 10) < 0.05", before)
        assert d.ask(f"{entries}.length") == n + 1
        turn = d.ask("e._turn")
        d.click("nextMix")
        d.until("e._turn > a && e._s.mix && e._s.grams", turn)
        d.until("e._mixEntry(e._s.selected)")
        assert d.ask("e._s.rounds[0].g") == 10 and d.ask("scrollY") == 0
        assert abs(before - d.ask(grams) - 10) < 0.05 and d.ask(f"{entries}.length") == n + 1


def the_whole_rest(d: Dashboard) -> None:
    """What is nearly empty is used up to the last gram; without Larder the option says why it is missing."""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    if not d.ask("e._optsOpen()"):
        d.click("optsToggle")
    d.el("#userest").check()
    low = d.ask("e._restIds(e._s.data.tobaccos.map((x) => x.id))")
    assert low
    for _ in range(12):
        d.mix()
        if d.ask("e._restIds(e._s.selected).length"):
            break
        d.ask("(e._s.selected = [], e._refresh(), 1)")
    note = d.el("#restnote").inner_text()
    assert "{" not in note and note.strip()
    # typed by hand it is gone, one tap fits it again
    fit = "e._restIds(e._s.selected).map((id) => e._by[id].stock_g - e._s.grams[e._s.selected.indexOf(id)])"
    left = d.ask(fit)
    assert min(left) >= 0, left
    d.ask("(e._s.shares = [...e._s.mix.shares], e._refresh(), 1)")
    d.until("e._s.grams")
    if d.el("[data-a=restFit]").count():
        d.click("restFit")
        d.until("e._s.grams && !e.shadowRoot.querySelector('[data-a=restFit]')")
        assert min(d.ask(fit)) >= -0.05 or d.ask("e._t.reShort").split("{")[-1][-5:] in d.el("#restnote").inner_text()
    d.ask("(e._s.data.larder.status = 'missing', e._render(), 1)")
    assert d.el("#userest").is_disabled() and d.el("#restwhy").inner_text() == d.ask("e._t.reNoGrams")
    assert d.el("#restnote").count() == 0


def not_smoked_lately(d: Dashboard) -> None:
    """The shelf says when a tobacco was smoked last, and what waits the longest comes first."""
    d.tab("shelf")
    d.click("pick", "[data-c=shelf][data-k=open]")
    d.el("select[data-a=pf][data-k=sort]").select_option("smoked")
    d.until("e.shadowRoot.querySelectorAll('.tcard .face small').length && e._pickSort([], 'shelf')")
    d.page.wait_for_timeout(200)
    ids = d.ask("[...e.shadowRoot.querySelectorAll('.tcard .face')].map((x) => e._s.data.smoked[x.dataset.id] ?? '~')")
    assert ids == sorted(ids) and len({x for x in ids if x != "~"}) > 2 and "~" in ids, ids
    d.click("card")
    assert d.el(".tcard.open .smokedline").inner_text().strip() == d.ask("e._smokedText(e._s.cardOpen)")
    assert d.ask("(e._s.data.smoked.x = '', e._smokedText('x') === e._t.lsNever)")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def _own_shelf(d: Dashboard) -> None:
    """The stock is no longer read from Larder: the own packs count."""
    d.ask("(e._change('set_source', { use_larder: false }), 1)")
    d.until("e._s.data.larder.own")


def own_packs(d: Dashboard) -> None:
    """Grams without Larder: add a pack, change it, move a part, take a mix out of the packs and put it back."""
    grams = "e._s.data.tobaccos.reduce((n, x) => n + (x.stock_g || 0), 0)"
    d.tab("shelf")
    kept = d.ask("e._ownKept()")
    d.click("shelfMenu")
    d.click("srcToggle")
    assert str(kept) in d.el("#source").inner_text(), "the own packs are kept, and it says so"
    d.el("#usel").uncheck()
    d.until("e._s.data.larder.own")
    assert "Larder" not in d.ask("e._t.tkAsk + e._sourceWords()")
    d.click("card")
    tid, before = d.ask("e._s.cardOpen"), d.ask(grams)
    d.click("owAdd")
    d.el("#owsize").fill("")
    d.click("owSave")
    d.el("#owform [role=alert]").wait_for()
    d.el("#owsize").fill("100")
    d.el("#owgrams").fill("40,5")
    d.click("owMore")
    d.el("#owplace").fill("Keller")
    d.click("owSave")
    d.until(f"Math.abs({grams} - a - 40.5) < 0.05", before)
    pack = d.ask("e._ownPacks(a).find((p) => p.place === 'Keller').id", tid)
    d.click("owMove", f"[data-p='{pack}']")
    d.el("#owgrams").fill("500")
    d.el("#owplace").fill("Tasche")
    d.click("owSave")
    d.el("#owform [role=alert]").wait_for()
    d.el("#owgrams").fill("10")
    d.click("owSave")
    d.until("e._ownPacks(a).some((p) => p.place === 'Tasche' && p.grams === 10)", tid)
    assert abs(d.ask(grams) - before - 40.5) < 0.05, "moving uses nothing up"
    assert d.el("select[data-k=place] option").count() >= 4
    d.click("owDel", f"[data-p='{pack}']")
    d.until("!e._ownPacks(a).some((p) => p.id === b)".replace("b)", f"'{pack}')"), tid)
    d.click("owUndo")
    d.until(f"Math.abs({grams} - a - 40.5) < 0.05", before)
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")

    # a mix is deducted from the packs, once
    d.mix()
    d.until("e._s.grams")
    total, there = d.ask("e._s.grams.reduce((a, b) => a + b, 0)"), d.ask(grams)
    d.menu("smoke")
    d.until("e._s.took?.booked && !e._s.taking")
    assert "Larder" not in d.el("#took").inner_text()
    d.until(f"Math.abs(a - {grams} - {total}) < 0.05", there)
    d.click("undoTake")
    d.until(f"Math.abs({grams} - a) < 0.05", there)
    # off the shelf with all its packs, and back
    d.tab("shelf")
    d.ask("(e._owOff(a), 1)", tid)
    d.until("!e._by[a].owned && e.shadowRoot.querySelector('[data-a=owUndo]')", tid)
    d.click("owUndo")
    d.until(f"Math.abs({grams} - a) < 0.05", there)
    # a new tobacco: the amount can be given at once or not at all
    d.ask("(e._change('set_owned', { ids: [a], owned: false }), 1)", tid)
    d.until("!e._by[a].owned", tid)
    d.click("put")
    d.click("putGo", f"[data-id='{tid}']")
    d.el("#owform").wait_for()
    d.click("owStop")
    d.until("e._by[a].owned && e._by[a].stock_g == null", tid)


def count_the_stock(d: Dashboard) -> None:
    """Counting can be interrupted, is booked at the end and can be taken back; the difference is not smoked."""
    _own_shelf(d)
    d.more("count")
    rows = d.ask("e._countRows().map((r) => [r.key, r.p?.grams])")
    d.click("owcSame")
    d.click("owcEmpty")
    d.el("#cntt").fill("30")
    d.el("#cntg").fill("x")
    d.click("owcOther")
    d.el("#cnt [role=alert]").wait_for()
    d.el("#cntg").fill("77,5")
    d.el("#cntt").fill("30")
    d.click("owcOther")
    d.tab("mix")
    d.ask("(e._s.cnt = null, 1)")  # as after loading the page again
    d.more("count")
    assert d.ask("e._countNow().key") == rows[3][0]
    d.click("owcBack")
    assert d.ask("e._countNow().key") == rows[2][0]
    d.el("#cntg").fill("47.5")
    d.el("#cntt").fill("")
    d.click("owcOther")
    d.click("owcEnd")
    assert d.el("#cntend .statrow").count() == 2
    smoked = d.ask("e._s.data.smoked")
    d.click("owcBook")
    d.until("!e._countRows().some((r) => r.key === a)", rows[1][0])
    assert d.ask("e._countRows().find((r) => r.key === a).p.grams", rows[2][0]) == 47.5
    assert d.ask("e._s.data.smoked") == smoked
    d.click("owUndo")
    d.until("e._countRows().find((r) => r.key === a)?.p.grams", rows[1][0])
    assert d.ask("e._countRows().map((r) => [r.key, r.p?.grams])") == rows
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def dashboard_card(d: Dashboard) -> None:
    """The card for dashboards follows a session: time left and buttons, for administrators only."""
    d.ask("""(async () => {
        customElements.define('home-assistant', class extends HTMLElement {});
        customElements.define('ha-card', class extends HTMLElement {});
        await import(e._static + '/mixmaker-card.js');
        await customElements.whenDefined('mixmaker-card');
        const entity = (k) => ({ platform: 'hookah_mixer', translation_key: k, entity_id: `sensor.${k}` });
        window.called = [];
        window.show = (state, attributes, admin = true) => {
          window.card ||= document.body.appendChild(document.createElement('mixmaker-card'));
          card.setConfig({ show: 'timer' });
          card.hass = { language: 'en', user: { is_admin: admin }, callService: (...x) => called.push(x),
            entities: { a: entity('session_step'), b: entity('session_end') },
            states: { 'sensor.session_step': { state, attributes }, 'sensor.session_end': { state: new Date(Date.now() + 65000).toISOString() } } };
          return card.shadowRoot.textContent;
        };
    })()""")
    base = {"text": "Turn it down", "temperature": 310}
    text = d.ask("show('lower', a)", {**base, "state": "running"})
    assert "1:05" in text and "Turn it down" in text and "310 degrees" in text and "Pause" in text, text
    d.until("!card.shadowRoot.textContent.includes('1:05')")  # it counts
    d.ask("card.shadowRoot.querySelectorAll('button')[1].click()")
    d.ask("[1, 2].forEach(() => card.shadowRoot.querySelectorAll('button')[2].click())")
    assert d.ask("called") == [["hookah_mixer", "extend_step", {"minutes": 5}], ["hookah_mixer", "end_session", {}]]
    assert "Done" in d.ask("show('ready', a)", {**base, "state": "waiting"})
    assert "2:05" in d.ask("show('ready', a)", {**base, "state": "paused", "seconds_left": 125})
    assert (
        d.ask(
            "show('ready', a, false) && card.shadowRoot.querySelectorAll('button').length", {**base, "state": "waiting"}
        )
        == 0
    )
    assert "No session" in d.ask("show('idle', {})")
    # the menu for guests: the same for everybody, nothing to press
    text = d.ask(
        """(() => { card.setConfig({ show: 'menu' });
        card.hass = { language: 'en', user: { is_admin: true }, entities: { a: { platform: 'hookah_mixer', translation_key: 'guest_menu', entity_id: 'sensor.m' } },
          states: { 'sensor.m': { state: '1', attributes: { title: 'Tonight', mixes: a } } } };
        return card.shadowRoot.textContent; })()""",
        [{"name": "", "notes": ["mango", "mint"], "flavours": ["Mango", "Mint"], "strength": "light"}],
    )
    assert "Tonight" in text and "Mango + Mint" in text and "light" in text and "adults" in text, text
    assert d.ask("card.shadowRoot.querySelectorAll('button').length") == 0
    d.ask("card.remove()")


def every_page(d: Dashboard) -> None:
    """Every page opens, fits the width of the screen and has no texts or numbers that are missing."""
    for name in ("mix", "mixes", "shelf", *PAGES):
        (d.more if name in PAGES else d.tab)(name)
        d.page.wait_for_timeout(150)
        assert d.el(".err").count() == 0, f"{name}: error message"
        assert d.ask("document.documentElement.scrollWidth <= innerWidth"), f"{name}: wider than the screen"
        text = d.el(".wrap").inner_text()
        assert len(text) > 40, f"{name}: empty"
        for bad in ("undefined", "NaN", "[object", "{x}", "{n}"):
            assert bad not in text, f"{name}: {bad}"


def stock(d: Dashboard) -> None:
    """Deduct the grams of a mix and take it back."""
    grams = "e._s.data.tobaccos.reduce((n, x) => n + (x.stock_g || 0), 0)"
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.mix()
    before = d.ask(grams)
    d.menu("takeGrams")
    d.until(f"{grams} < a", before)
    d.click("undoTake")
    d.until(f"Math.abs({grams} - a) < 0.01", before)


def smoked_button(d: Dashboard) -> None:
    """One tap deducts after the question and writes the diary; the result is added to the same entry."""
    grams = "e._s.data.tobaccos.reduce((n, x) => n + (x.stock_g || 0), 0)"
    entries = "e._s.data.mixes.flatMap((m) => m.diary || [])"
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.mix()
    before, n = d.ask(grams), d.ask(f"{entries}.length")
    d.menu("smoke")
    d.until(f"{grams} < a && !e._s.taking", before)
    assert d.ask(f"{entries}.length") == n + 1
    d.el("#took [data-f=result]").fill("Einfach rund")
    d.el("#took input[type=number]").fill("45")
    d.click("diaryAdd")
    d.until(f"{entries}.some((x) => x.result === 'Einfach rund' && x.booked)")
    assert d.ask(f"{entries}.length") == n + 1
    assert d.el("#took .okmsg").count() == 1 and d.el("#took input").count() == 0
    d.click("undoTake")
    d.until(f"Math.abs({grams} - a) < 0.01", before)
    # without Larder only the diary is written, and that can be taken back
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.mix()
    n = d.ask(f"{entries}.length")
    d.ask("e._smokeMix(true).then(() => 1)")
    d.until(f"{entries}.length === a", n + 1)
    d.el("#took [data-a=dMore]").click()
    d.el("#took [data-f=day]").fill("2026-02-03")
    d.el("#took [data-f=result]").fill("Verspätet")
    d.click("diaryAdd")
    d.until(f"{entries}.some((x) => x.result === 'Verspätet' && x.ts.startsWith('2026-02-03'))")
    assert d.ask(f"{entries}.length") == n + 1  # the entry moved, there is no second one
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.mix()
    n = d.ask(f"{entries}.length")
    d.ask("e._smokeMix(true).then(() => 1)")
    d.until(f"{entries}.length === a", n + 1)
    assert abs(d.ask(grams) - before) < 0.01
    d.click("smokeUndo")
    d.until(f"{entries}.length === a", n)


def containers(d: Dashboard) -> None:
    """A mix goes into a container, is deducted there once and becomes a session when it is smoked."""
    find = "e._s.data.boxes.find((b) => b.id === a)"
    total = "e._s.data.tobaccos.filter((x) => x.owned).reduce((n, x) => n + (x.stock_g || 0), 0)"
    d.mix()
    before = d.ask(total)
    d.menu("bxMix")
    d.click("bxFill", "[data-id=pod2]")
    d.until(f"!!{find}.content", "pod2")
    assert d.ask(total) == before and d.ask(f"{find}.content.booked", "pod2") is None
    d.click("bxTake")
    d.until(f"{find}.content.booked?.grams > 0", "pod2")
    d.until(f"{total} < a", before)
    grams = d.ask(f"{find}.content.booked.grams", "pod2")
    assert abs(before - d.ask(total) - grams) < 0.5
    d.until("!e.shadowRoot.querySelector('[data-a=bxTake]')")
    # smoked: the diary says from which container, and nothing is deducted again
    key, after = d.ask(f"{find}.content.key", "pod2"), d.ask(total)
    entries = d.ask("e._s.data.mixes.find((m) => m.key === a)?.diary.length || 0", key)
    d.click("bxSmoke", "[data-id=pod2]")
    d.until(f"!{find}.content", "pod2")
    mix = "e._s.data.mixes.find((m) => m.key === a)"
    assert d.ask(f"{mix}.diary.at(-1).box", key) == d.ask(f"{find}.name", "pod2")
    assert d.ask(total) == after
    d.click("bxUndo")
    d.until(f"!!{find}.content", "pod2")
    assert d.ask(f"{mix}.diary.length", key) == entries
    # a full one is not overwritten without a question, a new one is quickly made
    d.click("bxNew")
    d.el("#bxname").fill("Balkon")
    d.click("bxSave")
    d.until("e._s.data.boxes.length === 3")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def mixed_not_smoked(d: Dashboard) -> None:
    """ "Mixed" deducts and remembers; several can wait, the same mix twice too; smoking deducts nothing again."""
    grams = "e._s.data.tobaccos.reduce((n, x) => n + (x.stock_g || 0), 0)"
    entries = "e._s.data.mixes.flatMap((m) => m.diary || []).length"
    ready = "e._ready()"
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    before, n, waiting = d.ask(grams), d.ask(entries), d.ask(f"{ready}.length")
    assert waiting == 1 and d.el("#ready .rdrow").count() == 2, "one in the list and one in a container"
    d.mix()
    d.ask("(e._s.rounds = [{ headId: null, count: 1, g: 6 }], e._refresh(), 1)")
    d.until("e._s.grams")
    for i in (1, 2):
        d.click("rdMix")
        d.until(f"{ready}.length === a && !e._s.taking && e._s.took?.ready", waiting + i)
    after = d.ask(grams)
    assert after < before and d.ask(entries) == n
    key = d.ask("e._curKey()")
    # undo right there takes the last one back
    d.click("undoTake")
    d.until(f"{ready}.length === a && !e._s.taking", waiting + 1)
    half = d.ask(grams)
    assert abs((before - half) * 2 - (before - after)) < 0.1
    # "Smoked" in the menu uses the one that waits
    d.menu("smoke")
    d.until(f"{ready}.length === a && !e._s.bxBusy", waiting)
    assert d.ask(entries) == n + 1 and abs(d.ask(grams) - half) < 0.01
    d.until("e.shadowRoot.querySelector('#bxnote')")
    d.click("bxUndo")
    d.until(f"{ready}.length === a", waiting + 1)
    assert d.ask(entries) == n
    # from the list: into a container, out of the list with the grams
    d.ask("(e._clearMix(), 1)")
    d.until("e.shadowRoot.querySelectorAll('#ready .rdrow').length === 3")
    own = d.ask("e._readyOf(a).id", key)
    d.click("rdOpen", f"[data-id='{own}']")
    d.click("rdBox", f"[data-id='{own}']")
    d.el("#bxg").fill("2")
    d.el("#bxg").press("Tab")
    d.until("e._s.bxPut.grams === 2")
    d.click("bxFill", "[data-id=pod2]")
    d.until("e._box('pod2').content?.grams === 2")
    assert d.ask("e._box(a).content.grams", own) > 1 and abs(d.ask(grams) - half) < 0.01
    d.click("rdAsk", f"[data-id='{own}']")
    assert d.el("[data-a=rdGrams]").count() == 0, "a part of it is somewhere else"
    d.click("rdDrop", f"[data-id='{own}']")
    d.until("!e._box(a).content", own)
    d.click("bxUndo", f"[data-id='{own}']")
    d.until("!!e._box(a).content", own)
    assert d.ask(entries) == n and abs(d.ask(grams) - half) < 0.01
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def timer_without_a_guess(d: Dashboard) -> None:
    """Opened from "More" no mix is chosen; from a certain mix it is that one, and it can be changed any time."""
    entries = "e._s.data.mixes.flatMap((m) => m.diary || []).length"
    d.mix()
    d.more("timer")
    d.until("e._s.tm && e._s.tmc")
    assert d.el("#tmmix").input_value() == ""
    d.tab("mix")
    d.ask("(e._s.selected = [], e._refresh(), 1)")
    d.click("rdOpen", "[data-id=r1]")
    d.click("rdTimer", "[data-id=r1]")
    d.until("e._s.tab === 'timer' && e.shadowRoot.querySelector('#tmmix')?.value === 'box:r1'")
    d.click("tmStart")
    d.until("e._session()?.mix?.box === 'r1'")
    d.el("#tmmix").select_option("")
    d.until("e._session() && !e._session().mix")
    d.el("#tmmix").select_option("box:pod1")
    d.until("e._session().mix?.box === 'pod1'")
    d.el("#tmmix").select_option("box:r1")
    d.until("e._session().mix?.box === 'r1'")
    d.ask("""(() => { const ws = e._ws.bind(e); e._ws = async (type, extra) => {
        const r = await ws(type, extra);
        if (r?.last && !r.last.noted) r.last.started -= 3600;
        return r; }; })()""")
    n = d.ask(entries)
    d.ask("e._tmDo('timer_do', { what: 'end' })")
    d.until("e.shadowRoot.getElementById('tmoffer')")
    assert d.el("#tmoffer #tmmix").input_value() == "box:r1"
    d.click("tmStar", "[data-n='4']")
    d.click("tmNote", "[data-v=yes]")
    d.until("e._s.tmNoted && !e._box('r1')?.content")
    assert d.ask(entries) == n + 1
    assert d.ask("e._s.data.mixes.flatMap((m) => m.diary || []).filter((x) => x.later && x.stars === 4).length") == 1


def learn_from_the_diary(d: Dashboard) -> None:
    """What worked best, again like that, two sessions side by side, and other shares only as something to look at."""
    key = d.ask("e._s.data.mixes.find((m) => m.diary.filter((x) => x.stars).length === 3).key")
    shares = d.ask("e._s.data.mixes.find((m) => m.key === a).shares", key)
    d.tab("mixes")
    d.details(key)
    d.click("lnOpen")
    d.until("e._s.learn?.data?.verdict === 'clear'")
    text = d.el("#learn").inner_text()
    assert "undefined" not in text and "{" not in text and d.el("#lncmp tr").count() > 2
    d.click("lnShares")
    d.until("e._s.tab === 'mix' && e._s.grams")
    assert d.ask("e._s.shares") != shares
    assert d.ask("e._s.data.mixes.find((m) => m.key === a).shares", key) == shares, "nothing changes by itself"
    text = d.ask("e._lnText(e._s.data.mixes.find((m) => m.key === a), e._s.learn.data)", key)
    assert d.ask("e._s.data.mixes.find((m) => m.key === a).name", key) not in text and "%" in text
    # stars and flavours of an entry
    d.tab("mixes")
    if not d.el("#learn").count():
        d.details(key)
    d.click("diaryToggle")
    d.el("#dform [data-a=diaryEdit]").first.click()
    d.click("lnTaste")
    d.el("#dform [data-a=lnNote][data-v=little]").first.click()
    d.el("#dform [data-a=lnStar][data-n='2']").click()
    d.click("diaryAdd")
    d.until(
        "e._s.data.mixes.find((m) => m.key === a).diary.some((x) => x.stars === 2 && Object.values(x.taste).includes('little'))",
        key,
    )
    d.el("[data-a=lnAgain]").first.click()
    d.until("e._s.tab === 'timer' && e._s.tmd && e.shadowRoot.querySelector('#tmagain')")
    assert not d.ask("e._session()"), "it starts only when tapped"
    assert d.ask("e._s.tmd.coals") and d.el("#tmcool").count() == 1
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def menu_for_guests(d: Dashboard) -> None:
    """Chosen mixes on this device, on a phone and on paper; guests see nothing private, and the wish arrives."""
    d.more("menu")
    names = d.ask("e._mn().shown.map((x) => e._mnTitle(x))")
    assert len(names) == 3 and d.el(".mnlist li").count() == 3
    d.click("mnMake")
    d.until("e._s.mnNew?.length && !e._s.mnBusy")
    d.click("mnAdd", "[data-v=new]")
    d.until("e._mn().items.length === 4")
    d.el(".mnlist input").nth(3).fill("Überraschung")
    d.el(".mnlist input").nth(3).press("Tab")
    d.until("e._mn().shown[3]?.name === 'Überraschung'")
    d.click("mnUp", f"[data-id='{d.ask('e._mn().items[3].id')}']")
    d.until("e._mn().shown[2].name === 'Überraschung'")
    # what goes out: no tobacco, brand, gram, price, note or guest
    secret = d.ask("""e._s.data.tobaccos.flatMap((x) => [x.name, x.brand]).concat(e._s.data.guests.map((x) => x.name),
        e._s.data.mixes.map((m) => m.note)).filter(Boolean)""")
    code = d.ask("e._mn().link").split("#", 1)[1]
    d.click("mnQr")
    d.until("e._s.mnQr")
    read = d.ask(
        """(async () => { const img = new Image(); img.src = e._s.mnQr.url; await img.decode();
        const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const x = c.getContext('2d'); x.drawImage(img, 0, 0); await import(e._static + '/qr/jsQR.js');
        return jsQR(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height)?.data === e._mn().link })()"""
    )
    assert read, "the QR code of the menu cannot be read"
    page = d.page.context.new_page()
    page.on("pageerror", lambda err: d.errors.append(str(err)))
    page.goto(f"{d.url}menu.html#{code}")
    assert "Überraschung" not in page.inner_text("body"), "the question for the age comes first"
    page.click("button")
    page.wait_for_selector(".menulist li")
    text = page.inner_text("body")
    assert "Überraschung" in text and not [x for x in secret if x in text]
    page.click(".menulist li:nth-child(3) button")
    assert page.inner_text(".number") == "3" and page.inner_text("h1") == "Überraschung"
    page.close()
    # on this device: the question, the list, the wish; Back does not leave it
    host = d.page.locator("body > div .all")
    d.click("mnShow")
    host.locator(".btn").first.click()
    text = host.inner_text()
    assert "Überraschung" in text and not [x for x in secret if x in text]
    d.page.go_back()
    d.page.wait_for_timeout(300)
    assert host.count() == 1 and d.ask("e._s.tab") == "menu"
    host.locator(".mix").nth(2).click()
    d.until("e._mn().wished.length === 1")
    host.locator(".btn").click()
    assert host.locator(".mix").count() == 0, "the next guest starts with the question"
    host.locator(".end").click()
    assert host.count() == 1, "a short tap does not leave it"
    box = host.locator(".end").bounding_box()
    d.page.mouse.move(box["x"] + 20, box["y"] + 20)
    d.page.mouse.down()
    d.until("!e._mnBox")
    d.page.mouse.up()
    d.until("e.shadowRoot.querySelector('#wished')")
    d.click("mnOpen")
    d.until("e._s.tab === 'mix' && e._s.grams && e.shadowRoot.querySelector('.rdline')")
    d.more("menu")
    d.click("mnDone")
    d.until("!e._mn().wished.length && !e.shadowRoot.querySelector('#wished')")
    assert d.ask("e._mnPages()[0].canvas.height") > 3000
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def own_limit(d: Dashboard) -> None:
    """Off at first; then one line in the mixer, and nothing is locked."""
    d.tab("mix")
    d.ask("(e._clearMix(), 1)")
    assert not d.el("#gzline").count() and d.ask("e._s.data.limit.sessions") is None
    d.more("limit")
    assert d.ask("e.shadowRoot.getElementById('gzn').value") == "", "no number is suggested"
    d.el("#gzn").fill("1")
    d.el("#gzn").press("Tab")
    d.until("e._s.data.limit.sessions === 1")
    key = d.ask("e._s.data.mixes[0].key")
    d.ask("e._ws('diary_add', { key: a, smoked: true }).then(() => e._reloadMixes()).then(() => 1)", key)
    d.until("e._s.data.limit.state === 'reached'")
    d.tab("mix")
    d.ask("(e._clearMix(), 1)")
    d.el("#gzline").wait_for()
    d.mix()
    d.until("e._s.grams && e.shadowRoot.getElementById('gzline')")
    assert d.el("[data-a=mixedBtn], [data-a=rdMix]").count() or d.el(".nm").count(), "the mixer works as always"
    d.el("#gzline").click()
    d.until("e._s.tab === 'limit'")
    day = d.ask(
        "(() => { const x = new Date(Date.now() + 5 * 864e5); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; })()"
    )
    d.el("#gzd").fill(day)
    d.el("#gzd").press("Tab")
    d.until("e._s.data.limit.state === 'break' && e._s.data.limit.until === a", day)
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    d.click("gzStop")
    d.until("e._s.data.limit.state === 'free' && !e._s.data.limit.sessions")
    d.tab("mix")
    assert not d.el("#gzline").count()


def two_shelves(d: Dashboard) -> None:
    """A friend brings tobacco along: preview, a mix of both, only the own part is taken, and it is over again."""
    owned = d.ask("e._s.data.tobaccos.filter((x) => x.owned).length")
    d.more("visit")
    d.el("#vttext").fill("Nebelkind Plum Night (Pflaume, Vanille)\nNebelkind Ice Cap (mint)")
    d.click("vtRead")
    d.el("#vtpre").wait_for()
    assert d.ask("e._s.data.visit") is None, "only looked at"
    d.el("#vtname").fill("Goldregen")
    d.el("#vtaromas").fill("lemon")
    d.click("vtNew")
    d.until("e._s.vt.pre.length === 3 && e._s.vt.pre[2].aromas === 'lemon'")
    d.el("#vtwhoin").fill("Mia")
    d.click("vtTake")
    d.until("e._s.data.visit?.ids.length === 3 && e._s.data.visit.name === 'Mia'")
    assert d.ask("e._s.data.tobaccos.filter((x) => x.owned).length") == owned
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    d.click("vtMix")
    d.until("e._s.tab === 'mix' && e._s.grams && e.shadowRoot.getElementById('vtwho')")
    assert d.ask("new Set(e._s.selected.map((i) => !!e._by[i].brought)).size") == 2, "from both shelves"
    mine = d.ask("e._s.selected.filter((i) => !e._by[i].brought)")
    d.ask(
        "(e._asked58 = '', e._confirm58 = window.confirm, window.confirm = (q) => { e._asked58 = q; return true; }, 1)"
    )
    d.ask("e._takeGrams(true).then(() => 1)")
    d.until("e._s.took?.booked")
    assert "Mia" in d.ask("(window.confirm = e._confirm58, e._asked58)")
    assert sorted(d.ask("e._booking(e._curKey()).items.map((x) => x.id)")) == sorted(mine)
    assert d.ask("e._mixEntry(e._s.selected).diary.at(-1).brought.length") >= 1
    d.ask("e._undoBooking(e._booking(e._curKey())).then(() => 1)")
    d.more("visit")
    d.click("vtEnd")
    d.until("!e._s.data.visit && !e._s.data.tobaccos.some((x) => x.brought)")
    d.click("vtBack")
    d.until("e._s.data.visit?.ids.length === 3")
    d.click("vtEnd")
    d.until("!e._s.data.visit")
    # the own list: read again from its picture by the code of the dashboard itself
    d.click("vtList")
    d.until("e._s.vt.list?.length > 5")
    d.click("vtQr")
    d.until("e._s.vt.qr.length && e.shadowRoot.querySelector('#vtqr img')")
    text = d.ask("e._vtText()")
    assert "mxs1." in text and not any(c.isdigit() for c in text.split("mxs1.")[0].split("(")[-1])
    d.ask("(e._scanned(a), 1)", text)
    d.until("e._s.vt.pre.length === e._vtOwn().length")
    d.click("vtCancel")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def a_batch(d: Dashboard) -> None:
    """Mixed once for several bowls: each one is counted, taken back, and the rest is only what the user sets."""
    stock = "e._s.data.tobaccos.reduce((n, x) => n + (x.stock_g || 0), 0)"
    d.ask("e._boxDo('ready_drop', { ready_id: 'r1' }).then(() => 1)")
    d.mix()
    d.ask("(e._s.rounds = [{ headId: null, count: 1, g: 5 }], e._refresh(), 1)")
    d.until("e._s.grams")
    before = d.ask(stock)
    d.menu("btOpen")
    assert d.ask("e._s.bt.rest") == "", "nobody suggests how long it should rest"
    d.el("#batch [data-f=n]").fill("3")
    d.el("#batch [data-f=n]").press("Tab")
    d.until("e._s.bt.total === 15")
    d.el("#batch [data-f=rest]").fill("2")
    d.el("#batch [data-f=rest]").press("Tab")
    d.until("e._s.bt.rest === '2'")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")
    d.answer = False
    d.click("btMix")
    d.until("!e._s.taking")
    assert d.asked and d.ask(stock) == before, "nothing is deducted without a yes"
    d.answer = True
    d.click("btMix")
    d.until("!e._s.taking && e._s.took?.ready")
    d.until(f"{stock} < a - 1", before)
    item = d.ask("e._s.took.ready")
    after = d.ask(stock)
    content = f"e._box('{item}').content"
    assert d.ask(f"[{content}.bowl, e._btLeft({content})]") == [5, 3]
    assert d.ask(f"new Date({content}.rest) > new Date(Date.now() + 47 * 3600e3)")
    key = d.ask(f"{content}.key")
    sessions = "(e._s.data.mixes.find((m) => m.key === a)?.diary || []).length"
    n = d.ask(sessions, key)
    d.ask("(e._clearMix(), 1)")
    d.until("e.shadowRoot.querySelector('#ready')")
    if d.ask("e._readyOn()") != item:
        d.click("rdOpen", f"[data-id='{item}']")
    d.click("bxSmoke", f"[data-id='{item}']")
    d.until(f"{content}.grams === 10 && !e._s.bxBusy")
    assert d.ask(sessions, key) == n + 1 and abs(d.ask(stock) - after) < 0.01
    d.click("bxUndo", f"[data-id='{item}']")
    d.until(f"{content}.grams === 15")
    assert d.ask(sessions, key) == n
    d.click("btAsk", f"[data-id='{item}']")
    d.el("#btg").fill("12")
    d.click("btSmoke", f"[data-id='{item}']")
    d.until(f"{content}.grams === 3 && !e._s.bxBusy")
    d.click("btEdit", f"[data-id='{item}']")
    d.click("btNoRest")
    d.until(f"!{content}.rest")
    d.click("bxSmoke", f"[data-id='{item}']")
    d.until(f"!{content} && !e._s.bxBusy")
    assert d.ask(sessions, key) == n + 2 and abs(d.ask(stock) - after) < 0.01


def labels_for_containers(d: Dashboard) -> None:
    """Labels in every size: the codes are read back out of the finished page, and open the container."""
    d.more("boxes")
    d.click("lbOpen")
    d.until("e._s.lbPic")
    for size in d.ask("[...e.shadowRoot.querySelectorAll('#lbsize option')].map((o) => o.value)"):
        for kind in ("code", "content"):
            d.ask(
                "(Object.assign(e._labels(), { size: a[0], kind: a[1], skip: 1, copies: 2, pick: null }), 1)",
                [size, kind],
            )
            pages = d.ask(
                "e._lbPages(300).then((p) => p.map((x) => [x.w, x.h, x.canvas.width]))"
            )  # throws when unreadable
            assert pages and all(abs(w / 25.4 * 300 - px) < 1 for w, _, px in pages), (size, kind)
    d.ask("(Object.assign(e._labels(), { size: 'a70x36', kind: 'code' }), 1)")
    link = d.ask("e._lbData(e._box('pod2')).link")
    head = d.ask(
        """(async () => { let blob; e._saveFile = (b) => { blob = b; }; await e._lbOut('save');
        return (await blob.text()).slice(0, 8) })()"""
    )
    assert head == "%PDF-1.4"
    # the camera reads it: the container opens; one that is gone and other codes are explained
    d.more("boxes")
    d.ask("(e._scanned(a), 1)", link)
    d.until("e._s.bxOn && e._s.tab === 'boxes'")
    d.ask("(e._scanned('https://www.home-assistant.io/tag/mixmaker-gone'), 1)")
    d.until("e._s.bxNote?.bad")
    d.ask("(e._scanned('https://example.org'), 1)")
    assert d.el("[role=alert]").count() == 1
    d.click("bxEdit")
    d.click("lbOpen")
    d.until("e._s.tab === 'labels' && e._lbPicked().length === 1 && e._s.lbPic")
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def cleaning(d: Dashboard) -> None:
    """Off until switched on, no interval given, counts what is smoked, "Cleaned" can be taken back."""
    d.click("clear") if d.el("[data-a=clear]").count() else None
    d.until("!!e.shadowRoot.querySelector('#careline')")
    d.el("#careline").click()
    d.until("e._s.tab === 'care'")
    row = lambda x: d.el(f"[data-part={x}]")  # noqa: E731
    assert row("bowl").locator("[data-a=crDone]").count() == 1 and "due" in (row("bowl").get_attribute("class") or "")
    assert row("base").locator("[data-a=crDone]").count() == 0, "off from the start"
    row("base").locator("[data-f=on]").click()
    d.until("e._s.crEdit === 'base' && e._s.data.care.find((p) => p.id === 'base').on")
    assert d.el("#crsessions").input_value() == "" and d.el("#crdays").input_value() == "", "no made-up interval"
    d.el("#crsessions").fill("1")
    d.el("#crsessions").press("Tab")
    d.until("e._s.data.care.find((p) => p.id === 'base').sessions === 1")
    d.ask(
        "e._ws('diary_add', { key: e._s.data.mixes[0].key, smoked: true, result: 'x' }).then(() => e._reloadMixes()).then(() => 1)"
    )
    d.until("e._s.data.care.find((p) => p.id === 'base').due")
    d.click("crAll")
    d.until("!e._s.data.care.some((p) => p.due) && e._s.crUndo.length > 1")
    d.click("crUndo")
    d.until("e._s.data.care.filter((p) => p.due).length > 1 && !e._s.crUndo")
    d.el("#crnew").fill("Mund & Stück")
    d.click("crAdd")
    d.until("e._s.data.care.length === 6 && e._s.crEdit === e._s.data.care[5].id")
    d.click("crDel")
    d.until("e._s.data.care.length === 5")


def how_was_it_for_everybody(d: Dashboard) -> None:
    """The host picks the session, guests give stars after the question for the age; no average before three answers."""
    d.more("menu")
    button = d.el("#gscard [data-a=gsAsk]").first
    key, ts = button.get_attribute("data-k"), button.get_attribute("data-ts")
    entry = f"e._s.data.mixes.find((m) => m.key === {key!r}).diary.find((x) => x.ts === {ts!r})"
    own = d.ask(f"{entry}.stars")
    d.ask(f"e._gsSet({key!r}, {ts!r}, null).then(() => 1)")
    private = d.ask(f"e._s.data.mixes.find((m) => m.key === {key!r}).ids.map((id) => e._by[id].name)")
    d.el("#gscard [data-a=gsAsk]").first.click()
    host = d.page.locator("body > div .all")
    assert host.locator(".star").count() == 0, "the question for the age comes first"
    for n in (5, 4, 2):
        host.locator(".btn").first.click()
        assert host.locator(".star.on").count() == 0 and host.locator(".btn").first.is_disabled()
        assert not [x for x in private if x in host.inner_text()]
        host.locator(".star").nth(n - 1).click()
        host.locator(".word").nth(0).click()
        host.locator(".word").nth(1).click()
        assert host.locator(".star.on").count() == n and host.locator(".word.on").count() == 1
        box = host.locator(".star").nth(4).bounding_box()
        assert box["x"] + box["width"] <= d.ask("innerWidth")
        host.locator(".btn").first.click()
        host.locator(".btn:text-matches('Nächster Gast|Next guest')").click()
    box = host.locator(".end").bounding_box()
    d.page.mouse.move(box["x"] + 20, box["y"] + 20)
    d.page.mouse.down()
    d.until("!e._mnBox")
    d.page.mouse.up()
    d.until(f"{entry}?.guests?.stars.join() === '0,1,0,1,1'")
    assert d.ask(f"{entry}.stars") == own, "your own stars are something else"
    text = d.el("#gscard").inner_text()
    assert "3,7" in text or "3.7" in text
    d.more("days")
    d.ask(f"(e._s.calMonth = {ts[:7]!r}, e._render(), 1)")  # at the start of a month it is the last one
    d.click("gsDel")
    d.until(f"!{entry}.guests && e._s.gsGone")
    d.click("gsBack")
    d.until(f"{entry}.guests && !e._s.gsGone")
    d.more("stats")
    d.until("e._s.stats && e.shadowRoot.querySelector('#gsstats .statrow')")
    d.el("#gscount").click()
    d.until("e._s.data.guests_count === true")


def what_is_in_it(d: Dashboard) -> None:
    """Guests guess after the question for the age; which ones were right only the host shows, by holding a button."""
    d.more("menu")
    button = d.el("#gscard [data-a=guStart]").first
    key, ts = button.get_attribute("data-k"), button.get_attribute("data-ts")
    mix = f"e._s.data.mixes.find((m) => m.key === {key!r})"
    private = d.ask(f"[e._mixName({mix}), ...{mix}.ids.flatMap((id) => [e._by[id].name, e._by[id].brand])]")
    button.click()
    host = d.page.locator("body > div .all")
    host.locator(".btn").first.wait_for()
    assert host.locator(".word").count() == 0 and host.locator(".solve").count() == 0
    right = d.ask("e._mnOf.right")
    wrong = d.ask("e._mnOf.options.filter((x) => !e._mnOf.right.includes(x))")
    for chosen in (right, [right[0], wrong[0]]):
        host.locator(".btn").first.click()
        assert host.locator(".word").count() == 12 and host.locator(".btn").first.is_disabled()
        assert not [x for x in private if x and x in host.inner_text()]
        for x in chosen:
            host.locator(f".word[value={x}]").click()
        if len(chosen) == len(right):
            assert host.locator(".word:disabled").count() == 12 - len(right), "not more than there are"
        host.locator(".btn").first.click()
        title = host.locator("h1").inner_text()
        assert title.startswith(f"{len([x for x in chosen if x in right])} ") and str(len(right)) in title
        assert not [x for x in d.ask("e._mnOf.right.map((n) => e._noteName(n))") if x in host.inner_text()]
        host.locator(".btn").first.click()
    box = host.locator(".solve").bounding_box()
    d.page.mouse.move(box["x"] + 20, box["y"] + 20)
    d.page.mouse.down()
    host.locator(".solution").wait_for()
    d.page.mouse.up()
    assert host.locator(".solution li").count() == len(right)
    host.locator(".btn").first.click()
    d.until("e._mnOf.kept")
    host.locator("[role=status]").wait_for()
    box = host.locator(".leave").bounding_box()
    d.page.mouse.move(box["x"] + 20, box["y"] + 20)
    d.page.mouse.down()
    d.until("!e._mnBox")
    d.page.mouse.up()
    d.until(f"{mix}.diary.find((x) => x.ts === {ts!r}).guessed?.rounds === 2")
    d.more("days")
    d.ask(f"(e._s.calMonth = {ts[:7]!r}, e._render(), 1)")  # at the start of a month it is the last one
    d.click("guDel")
    d.until("e._s.guGone")
    d.click("guBack")
    d.until("!e._s.guGone")


def two_side_by_side(d: Dashboard) -> None:
    """Any two mixes: the same is said once, what differs is next to each other, and nothing scrolls sideways."""
    d.mix()
    d.click("mixMenu") if not d.el("#mixmenu").count() else None
    d.click("cpNow")
    d.until("e._s.tab === 'compare'")
    assert d.el("#cpa").input_value() == "now" and d.el("#cpcard").count() == 0
    d.el("#cpb").select_option("now")
    d.until("e._s.cp.b === 'now'")
    assert d.el(".cptable").count() == 0
    saved = d.ask("e._s.data.mixes.filter((m) => !m.suggested).map((m) => 'm:' + m.key)")
    d.el("#cpb").select_option(saved[0])
    d.el(".cptable").wait_for()
    score = d.ask("e._num(e._s.mix.score)")
    assert d.el(".cptable tbody td").first.inner_text().replace("Beide: ", "").replace("Both: ", "").startswith(score)
    d.click("cpParts")
    d.until("e._s.cpParts")
    rows = d.el(".cptable .cplabel").count()
    assert rows >= 10
    # both sides the same: one cell for both
    assert d.ask(
        "[...e.shadowRoot.querySelectorAll('.cpdiff')].every((r) => new Set([...r.cells].map((c) => c.textContent)).size === 2)"
    )
    table, room = d.el(".cptable").bounding_box(), d.el("#cpcard").bounding_box()
    assert table["x"] >= room["x"] and table["x"] + table["width"] <= room["x"] + room["width"] + 1
    d.el(".cptable thead [data-a=cpGo]").nth(1).click()
    d.until("e._s.tab === 'mix' && e._s.mix && e._curKey() === a", saved[0][2:])
    d.more("compare")
    d.el(".cptable, #cpa").first.wait_for()
    # from the saved mixes
    d.ask("(e._s.cp = null, e._goTo('mixes'), 1)")
    d.el(".mxhead").first.click()
    d.click("cpMix")
    d.until("e._s.tab === 'compare' && e._s.cp.a.startsWith('m:') && !e._s.cp.b")


def coals_and_accessories(d: Dashboard) -> None:
    """The diary suggests, a tap deducts, undo gives back; the evening says what is missing; the list only on a tap."""
    amount = "e._s.data.supplies.items.find((i) => i.id === 'coal').amount"
    d.more("supplies")
    waiting, had = d.ask("e._s.data.supplies.open.length"), d.ask(amount)
    assert waiting >= 1 and d.el(".suopen").count() == waiting
    at = d.ask("e._s.data.supplies.open.findIndex((o) => o.parts.coal)")
    box = d.el(".suopen").nth(at)
    box.locator("input[data-id=coal]").fill("3")
    box.locator("input[data-id=coal]").press("Tab")
    box.locator("[data-a=suUse]").click()
    d.until(f"{amount} === a && e._s.data.supplies.open.length === {waiting - 1}", had - 3)
    d.click("suUndo")
    d.until(f"{amount} === a && e._s.data.supplies.open.length === {waiting}", had)
    d.el("[data-supply=coal] [data-a=suBuy]").click()
    d.until(f"{amount} === a", had + 64)
    d.click("suUndo")
    d.until(f"{amount} === a", had)
    d.el("#sukind").select_option("other")
    d.el("#sunew").fill("Wattestäbchen & Co")
    d.click("suAdd")
    d.until("e._s.data.supplies.items.length === 3 && e.shadowRoot.querySelector('#suamount')")
    d.el("#suamount").fill("12")
    d.el("#suamount").press("Tab")
    d.until("e._s.data.supplies.items[2].amount === 12")
    d.ask("e._ws('supply_save', { item: 'coal', per: 9 }).then((r) => { e._s.data.supplies = r.supplies; return 1; })")
    d.more("evening")
    d.click("evPlan")
    d.until("!e._s.evBusy && e._s.ev.bowls.length > 1")
    assert d.el(".suneeds .warn").count() == 1, "27 coals are needed and 14 are there"
    d.click("evClear")
    d.until("!e._s.ev.bowls.length")
    d.more("shopping")
    d.until("e._s.buy")
    assert d.el("[data-a=suShop]").count() >= 1


def tips_for_a_mix(d: Dashboard) -> None:
    """The tips follow the device and the sliders, name what is missing, and fill the timer only when tapped."""
    d.mix()
    d.click("tiOpen")
    d.el("#tidevice").select_option("coal")
    d.until("e._s.data.tips.device === 'coal'")
    assert d.el(".tirow").count() >= 4 and d.el("[data-a=tiTimer]").count() == 0, "no degrees for coals"
    # a light and a dark tobacco, whatever the shelf of the demo holds, and no notes on heat
    d.ask("""(() => { e._s.data.opinions = {}; const [x, y] = e._s.selected; e._by[x].base = 'virginia'; e._by[y].base = 'dark';
        e._s.selected.slice(2).forEach((id) => { e._by[id].base = 'virginia'; }); return 1; })()""")
    d.el("#tidevice").select_option("xkah_pro")
    d.until("e._s.data.tips.device === 'xkah_pro'")
    hold = "e._tip(e._s.selected, e._s.shares || e._s.mix.shares, e._curKey()).hold"
    even = d.ask(hold)
    d.ask(
        "(e._s.shares = e._s.selected.map((_, i) => (i === 1 ? 80 : 20 / (e._s.selected.length - 1))), e._render(), 1)"
    )
    dark = d.ask(hold)
    assert 265 <= even < dark <= 305, (even, dark)
    assert f"{dark - 5}–{dark + 5}" in d.el("#tips").inner_text()
    d.el("#tioffset").fill("-10")
    d.el("#tioffset").press("Tab")
    d.until("e._s.data.tips.offset === -10")
    assert d.ask(hold) == dark - 10
    text = d.el("#tips").inner_text()
    assert "undefined" not in text and "{" not in text
    d.click("tiTimer")
    d.until("e._s.tab === 'timer' && e.shadowRoot.querySelector('#tmtip')")
    assert not d.ask("e._session()") and d.ask("e._s.tm.plans.find((p) => p.id === 'ehmd').start_temp") == 310
    assert d.ask("e._s.tmd.start_temp") >= dark - 10 and d.el("#tmmix").input_value() == "now"
    d.more("profiles")
    assert d.el("#tidevicep").input_value() == "xkah_pro"
    key = d.ask("e._s.data.mixes.find((m) => !m.suggested && m.ids.length === 3).key")
    d.tab("mixes")
    d.details(key)
    d.ask("(e._by[e._s.data.mixes.find((m) => m.key === a).ids[0]].base = '', e._render(), 1)", key)
    d.click("tiOpen")
    assert d.el("#tileaf").count() == 1
    assert d.ask("document.documentElement.scrollWidth <= innerWidth")


def into_a_tin(d: Dashboard) -> None:
    """Part of a pack goes into the travel tin: the total stays, and it can be taken back."""
    total = "e._s.data.tobaccos.filter((x) => x.owned).reduce((n, x) => n + (x.stock_g || 0), 0)"
    d.tab("shelf")
    d.click("card")
    before = d.ask(total)
    d.click("tnAsk")
    d.el("input[data-a=tnf]").fill("5")
    d.click("tnGo")
    d.until("!!e._s.tin?.undo")
    d.until("Object.values(e._s.data.places[e._s.tin.id]).some((x) => x.grams === 5)")
    assert d.ask(total) == before
    d.click("tnUndo")
    d.until("e._s.tin && !e._s.tin.undo")
    d.until("!Object.values(e._s.data.places[e._s.tin.id]).some((x) => x.grams === 5)")
    assert d.ask(total) == before


def backup(d: Dashboard) -> None:
    """The travel bag is in the backup file, and restoring brings it back."""
    key = d.ask("e._s.data.mixes.find((m) => !m.suggested).key")
    d.ask("e._ws('bag', { bowls: { [a]: 3 }, bowl_g: 15 }).then(() => 1)", key)
    d.more("backup")
    with d.page.expect_download() as file:
        d.click("bkSave")
    d.ask("e._ws('bag', { bowls: {} }).then(() => 1)")
    d.el("#bkfile").set_input_files(file.value.path())
    d.until("e._s.bk?.prev?.file.bag === 3 && e._s.bk.prev.now.bag === 0")
    d.click("bkGo")
    d.until("e._s.data.bag.bowls[a] === 3", key)


def demo_tour(d: Dashboard) -> None:
    """The short tour of the demo: every step points at a real button, by doing it or with "Next" only."""
    page = d.page
    box, mark, forward = page.locator(".tour"), page.locator(".tourmark"), page.locator(".tour .btns .btn").nth(1)

    def do(title: int, act: Callable[[], None]) -> None:
        """Do what the step asks for at the marked place, see the answer and go on."""
        assert str(title) in box.locator("span").inner_text()
        before = box.locator("p").inner_text()
        act()
        page.wait_for_function("(a) => document.querySelector('.tour p').textContent !== a", arg=before)
        page.wait_for_function("() => document.querySelector('.tourmark').hidden")

    def marked(selector: str) -> None:
        """The mark lies on this button, and nothing covers the button."""
        page.wait_for_function(
            """(a) => { const e = document.querySelector('hookah-mixer-panel'), m = document.querySelector('.tourmark');
                const el = [...e.shadowRoot.querySelectorAll(a)].find((x) => x.getClientRects().length);
                if (!el || m.hidden) return false;
                const b = el.getBoundingClientRect(), r = m.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2;
                return Math.abs(r.top + 5 - b.top) < 3 && Math.abs(r.left + 5 - b.left) < 3
                  && document.elementFromPoint(x, y) === e && el.contains(e.shadowRoot.elementFromPoint(x, y)); }""",
            arg=selector,
        )

    assert box.count() == 0  # it never starts by itself
    page.click("#tour")
    marked("[data-a=match]")
    do(1, lambda: d.click("match"))
    forward.click()
    marked("[data-a=slide]")
    do(2, lambda: d.el("#sl-0").fill("70"))
    forward.click()
    marked("[data-a=ingOpen]:not([data-held])")
    d.click("ingOpen", ":not([data-held])")
    marked("[data-a=lock]:not(.on)")
    do(3, lambda: d.click("lock", ":not(.on)"))
    forward.click()
    if d.el(".mainsteps .kept").count() == 0:  # now and then a saved mix is drawn again
        marked(".mainsteps [data-a=keepMix]")
        d.el(".mainsteps [data-a=keepMix]").click()
    page.wait_for_function("() => document.querySelector('.tourmark').hidden")
    forward.click()
    marked("[data-a=tab][data-v=shelf]")
    do(5, lambda: d.tab("shelf"))
    forward.click()
    marked("[data-a=more]")
    d.click("more")
    marked("[data-a=moreItem][data-v=timer]")
    d.click("moreItem", "[data-v=timer]")
    marked("[data-a=tmStart]")
    do(6, lambda: d.click("tmStart"))
    page.locator(".tour .btns .btn").first.click()  # back
    assert "5" in box.locator("span").inner_text()
    page.keyboard.press("Escape")
    assert box.count() == 0 and mark.count() == 0
    assert page.evaluate("document.activeElement.id") == "tour"
    # with the link it starts after the question for the age; "Next" alone is enough, and the way back is shown
    page.goto(f"{d.url}?tour=1")
    page.wait_for_selector(".tour", timeout=90_000)
    page.locator(".tour .btns .btn:not([hidden])").click()
    marked("[data-a=slide]")
    d.tab("mixes")
    marked("[data-a=tab][data-v=mix]")
    d.tab("mix")
    marked("[data-a=slide]")
    for _ in range(5):
        forward.click()
    assert box.count() == 0


STEPS: tuple[Callable[[Dashboard], None], ...] = (
    every_page,
    rate_save_discard,
    better_mixing,
    tidy_mixer,
    number_fields,
    quick_choice,
    back_button,
    editor,
    several_kinds,
    guest_in_the_mixer,
    stock,
    smoked_button,
    containers,
    mixed_not_smoked,
    a_batch,
    own_limit,
    two_shelves,
    timer_without_a_guess,
    learn_from_the_diary,
    menu_for_guests,
    labels_for_containers,
    cleaning,
    coals_and_accessories,
    how_was_it_for_everybody,
    two_side_by_side,
    what_is_in_it,
    tips_for_a_mix,
    into_a_tin,
    shelf_extras,
    shelf_by_place,
    ask_with_one_tap,
    four_questions,
    swipe_a_mix,
    mix_of_five,
    own_words,
    backup,
    share_and_read,
    share_the_note,
    saved_stays_saved,
    diary_and_folds,
    compact_mixes,
    order_in_the_mixes,
    calm_start,
    open_ones,
    find_things,
    what_is_missing,
    barcodes,
    barcode_on_the_own_shelf,
    barcode_scanner,
    session_timer,
    automatic_heat,
    mood_and_classics,
    learned_shares,
    correct_an_estimate,
    rate_a_tobacco,
    never_again,
    evening,
    what_if,
    year_in_review,
    name_of_an_old_pack,
    diary_by_date,
    one_mix_after_the_other,
    the_whole_rest,
    not_smoked_lately,
    own_packs,
    count_the_stock,
    dashboard_card,
    demo_tour,
)


def run(browser: Browser, url: str, name: str, steps: list[Callable[[Dashboard], None]]) -> list[str]:
    """All steps on one screen, each in a fresh demo; what went wrong."""
    width, height, language, dark, touch = SCREENS[name]
    failed = []
    for step in steps:
        context = browser.new_context(
            viewport={"width": width, "height": height},
            locale="de-DE" if language == "de" else "en-US",
            color_scheme="dark" if dark else "light",
            has_touch=touch,
            is_mobile=touch,
        )
        d = Dashboard(context.new_page(), url)
        try:
            d.open()
            step(d)
            assert d.ask("e._lang") == language
            assert not d.errors, f"the browser says: {d.errors[:3]}"
            assert not d.foreign, f"asked other sites: {d.foreign[:3]}"
        except Exception as err:  # every kind of failure is reported, the other steps still run
            lines = [x.lineno for x in traceback.extract_tb(err.__traceback__) if x.filename == __file__]
            what = f"{name}, {step.__name__}, lines {'/'.join(str(x) for x in lines[1:])}: {type(err).__name__} {str(err).splitlines()[0] if str(err) else ''}"
            failed.append(what)
            OUT.mkdir(exist_ok=True)
            d.page.screenshot(path=OUT / f"{name}-{step.__name__}.png")
            (OUT / f"{name}-{step.__name__}.txt").write_text(f"{err}\n\n" + "\n".join(d.errors), "utf-8")
            print("FAILED", what)
        else:
            print("ok", f"{name}, {step.__name__}")
        context.close()
    return failed


def main(site: Path, only: str = "") -> int:
    """Run everything (or only the steps with ``only`` in the name); the number of failed steps is the exit code."""
    if not (site / "index.html").is_file():
        raise SystemExit(f"{site} holds no demo, build it first: python scripts/build_demo.py {site}")
    steps = [step for step in STEPS if only in step.__name__]
    with served(site) as url, sync_playwright() as play:
        browser = play.chromium.launch(executable_path=os.environ.get("CHROME"))
        failed = [x for name in SCREENS for x in run(browser, url, name, steps)]
        browser.close()
    print(f"{len(SCREENS) * len(steps) - len(failed)} ok, {len(failed)} failed")
    return min(len(failed), 100)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve(), *sys.argv[2:3]))
