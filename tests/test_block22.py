"""Block B22: tobaccos by their barcode (#86) and the pages of the documentation (#116). All products are invented."""

from pathlib import Path
import re

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import plan_import, split_eans, valid_ean
from custom_components.hookah_mixer.engine.barcodes import norm_ean, pack_grams
from custom_components.hookah_mixer.larder_source import async_refresh
from homeassistant.core import SupportsResponse

from .test_ha import FakeLarder, call, pack, product, ready  # noqa: F401

ROOT = Path(__file__).parents[1]
SMASH, PEACH = "aino-smash", "nordlicht-peach-ice"


def code(number: int) -> str:
    """An EAN-13 from the range that shops use for themselves, so it is no real product."""
    body = f"2{number:011d}"
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return body + str((10 - total % 10) % 10)


A, B, C, D = (code(n) for n in range(1, 5))
UPC = "036000291452"  # the usual example of a UPC


def row(ean, name="Peach Ice", brand="Nordlicht", grams=200, aromas=("Peach", "Ice")):
    return {"ean": ean, "brand": brand, "name": name, "pack_grams": grams, "aromas": list(aromas)}


def test_what_is_a_barcode() -> None:
    assert valid_ean(A) and valid_ean(UPC) and valid_ean("40170725")
    assert not valid_ean(A[:-1] + str((int(A[-1]) + 1) % 10)) and not valid_ean("123") and not valid_ean(None)
    assert norm_ean(UPC) == "0" + UPC == norm_ean("00" + UPC)
    assert split_eans(f"{A}|{UPC}; {A}") == ([A, "0" + UPC], [])
    assert split_eans(["4,0E+12", A]) == ([A], ["4,0E+12"]) and split_eans(None) == ([], [])
    assert (pack_grams("200"), pack_grams("0,5"), pack_grams(""), pack_grams(-1), pack_grams("nan")) == (
        200.0,
        0.5,
        None,
        None,
        None,
    )


def test_the_preview_of_an_import_names_barcodes() -> None:
    items = [row(A), row(B, grams=25), row(C, "Dark Berry"), row(C, "Other Berry"), row("123", "Bad")]
    plan = {e["name"]: e for e in plan_import(items, {}, eans={B: "someone"})}
    assert plan["Peach Ice"]["eans"] == [A] and plan["Peach Ice"]["pack_sizes"] == {A: 200.0, B: 25.0}
    assert [x["ean"] for x in plan["Peach Ice"]["eans_taken"]] == [B]
    for name in ("Dark Berry", "Other Berry"):  # the file gives one code to two tobaccos: it counts for neither
        assert plan[name]["eans"] == []
        assert plan[name]["eans_taken"] == [{"ean": C, "name": "Nordlicht Dark Berry / Nordlicht Other Berry"}]
    assert plan["Bad"]["eans_bad"] == ["123"] and plan["Bad"]["eans"] == []


async def test_barcodes_go_in_and_out_with_the_kinds(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    plan = (await call(client, "import_preview", items=[row(A), row(B, grams=25)]))["result"]["items"]
    entry = {k: plan[0][k] for k in ("brand", "name", "notes", "eans", "pack_sizes")}
    assert (await call(client, "import_apply", items=[entry]))["success"]
    state = (await call(client, "state"))["result"]
    assert state["eans"] == {PEACH: [A, B]} and PEACH not in state["pack_data"]  # two sizes: not guessed
    exported = (await call(client, "tobaccos_export"))["result"]["tobaccos"]
    (mine,) = [t for t in exported if t["name"] == "Peach Ice"]
    assert mine["ean"] == [A, B] and "on_stock" not in mine and "stock_g" not in mine
    assert all("ean" not in t for t in exported if t is not mine)
    # the same file again changes nothing
    assert (await call(client, "import_preview", items=exported))["result"]["counts"]["changed"] == 0


async def test_a_list_makes_no_tobacco_but_recognises_one(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    before = len((await call(client, "state"))["result"]["tobaccos"])
    items = [row(A), row(B, "Twice"), row(B, "Two"), row(C[:-1] + "x", "Bad"), row(UPC, "Smash", "Aino", 25, ())]
    prev = (await call(client, "codes_preview", items=items))["result"]
    assert (prev["new"], prev["total"], prev["with_notes"], prev["bad_count"], prev["twice_count"]) == (2, 2, 1, 1, 1)
    assert prev["twice"] == [{"ean": B, "names": ["Nordlicht Twice", "Nordlicht Two"]}]
    state = (await call(client, "state"))["result"]
    assert state["codes"]["count"] == 0  # a preview changes nothing
    await call(client, "codes_apply", items=items)
    state = (await call(client, "state"))["result"]
    assert state["codes"] == {"count": 2, "with_notes": 1}
    assert len(state["tobaccos"]) == before and state["eans"] == {}

    found = (await call(client, "barcode_find", ean=A))["result"]["found"]
    assert (found["id"], found["sure"], found["pack_g"], found["notes"]) == (None, False, 200.0, ["peach", "ice"])
    smash = (await call(client, "barcode_find", ean="0" + UPC))["result"]["found"]
    assert (smash["id"], smash["sure"]) == (SMASH, False) and smash["notes"]  # those of the tobacco we have
    assert (await call(client, "barcode_find", ean=C))["result"] == {"valid": True, "found": None}

    assert (await call(client, "barcode_confirm", ean=A, on_shelf=True))["result"] == {"id": PEACH}
    state = (await call(client, "state"))["result"]
    (new,) = [t for t in state["tobaccos"] if t["id"] == PEACH]
    assert new["owned"] and new["notes"] == ["peach", "ice"] and state["pack_data"][PEACH]["pack_g"] == 200
    assert state["eans"] == {PEACH: [A]}
    assert (await call(client, "barcode_find", ean=A))["result"]["found"]["sure"]
    assert not (await call(client, "barcode_confirm", ean=C))["success"]
    # the list again without flavours does not forget them
    again = (await call(client, "codes_preview", items=[row(A, aromas=(), grams=None)]))["result"]
    assert (again["same"], again["changed"]) == (1, 0)
    await call(client, "codes_clear")
    state = (await call(client, "state"))["result"]
    assert state["codes"]["count"] == 0 and state["eans"] == {PEACH: [A]}


async def test_a_pack_of_larder_is_suggested_and_confirmed_once(hass, hass_ws_client, ready) -> None:  # noqa: F811
    FakeLarder(hass, [product("Nordl.", "PI 200g Dose", 150.0, pack("p", grams=150.0, ean=A))])
    client = await hass_ws_client(hass)
    await call(client, "codes_apply", items=[row(A)])
    state = (await call(client, "state"))["result"]
    (unknown,) = state["unknown_packs"]
    assert unknown["found"]["name"] == "Peach Ice" and unknown["twice"] == []
    owned = [t for t in state["tobaccos"] if t["owned"]]
    assert [t["from_larder"] for t in owned] == [True]  # nothing happens on its own
    await call(client, "barcode_confirm", ean=A)
    state = (await call(client, "state"))["result"]
    assert {t["id"]: t["stock_g"] for t in state["tobaccos"] if t["owned"]} == {PEACH: 150}
    assert state["unknown_packs"] == [] and state["pack_data"][PEACH]["pack_g"] == 200


async def test_a_tobacco_under_its_own_name_is_never_moved(hass, hass_ws_client, ready) -> None:  # noqa: F811
    lines = [
        product("Aino", "Smash", 120.0, pack("s", grams=120.0, ean=A)),
        product("Shop", "Mystery Box", 50.0, pack("m", grams=50.0, ean=B)),
    ]
    larder = FakeLarder(hass, lines)
    client = await hass_ws_client(hass)
    await call(client, "codes_apply", items=[row(B, "Smash", "Aino")])
    state = (await call(client, "state"))["result"]
    (unknown,) = state["unknown_packs"]
    assert unknown["found"] is None and unknown["twice"] == [SMASH]  # reported, not guessed
    for command in (
        {"type": "barcode_confirm", "ean": B},
        {"type": "barcode_set", "tobacco_id": SMASH, "eans": [B], "add": True},
    ):
        answer = await call(client, command.pop("type"), **command)
        assert not answer["success"] and answer["error"]["message"] == "elsewhere:Shop Mystery Box"
    # one code on two products: reported as well
    larder.products = [lines[0], product("Shop", "Mystery Box", 50.0, pack("m", grams=50.0, ean=A))]
    await async_refresh(hass, hass.data[DOMAIN], force=True)
    state = (await call(client, "state"))["result"]
    assert state["unknown_packs"][0]["twice"] == [SMASH] and state["unknown_packs"][0]["found"] is None
    assert {t["id"]: t["stock_g"] for t in state["tobaccos"] if t["owned"]}[SMASH] == 120


async def test_barcodes_by_hand(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    assert (await call(client, "barcode_set", tobacco_id=SMASH, eans=[UPC, A]))["result"]["eans"] == ["0" + UPC, A]
    bad = A[:-1] + str((int(A[-1]) + 1) % 10)
    assert (await call(client, "barcode_set", tobacco_id=SMASH, eans=[bad]))["error"]["message"] == f"invalid:{bad}"
    taken = await call(client, "barcode_set", tobacco_id="nameless-black-nana", eans=[A])
    assert taken["error"]["message"] == "taken:Aino Smash"
    assert (await call(client, "barcode_set", tobacco_id="nobody", eans=[B]))["error"]["code"] == "not_found"
    await call(client, "barcode_set", tobacco_id=SMASH, eans=[])
    assert (await call(client, "state"))["result"]["eans"] == {}


async def test_the_list_of_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = FakeLarder(hass, [product("Aino", "Smash", 120.0, pack("s", net_grams=200, ean=A))])
    client = await hass_ws_client(hass)
    # before 7.31: the packs that are there
    items = (await call(client, "codes_larder"))["result"]["items"]
    assert [(i["ean"], i["name"], i["pack_grams"]) for i in items] == [(A, "Smash", 200.0)]

    async def stock(_call):
        return {"features": ["get_barcodes"], "products": larder.products}

    async def barcodes(_call):
        rows = [
            {**row(B), "in_stock": False, "packs": 0, "list": "imported"},
            {**row(UPC, "Smash", "Aino", None, ()), "list": "own"},
            {**row(C, "Whole Milk", None, 1000, ()), "list": "own"},
            {"ean": "1", "name": "?"},
            "odd",
        ]
        return {"count": len(rows), "barcodes": rows, "api_version": 1, "features": ["get_barcodes"]}

    hass.services.async_register("larder", "get_stock", stock, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("larder", "get_barcodes", barcodes, supports_response=SupportsResponse.ONLY)
    items = (await call(client, "codes_larder"))["result"]["items"]
    assert [i["ean"] for i in items] == [B, "0" + UPC]  # no milk
    assert (await call(client, "codes_preview", items=items))["result"]["new"] == 2
    await call(client, "set_source", use_larder=False)
    assert not (await call(client, "codes_larder"))["success"]


async def test_the_backup_keeps_barcodes(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    await call(client, "codes_apply", items=[row(A)])
    await call(client, "barcode_set", tobacco_id=SMASH, eans=[B])
    backup = (await call(client, "backup_export"))["result"]["backup"]
    await call(client, "codes_clear")
    await call(client, "barcode_set", tobacco_id=SMASH, eans=[])
    await call(client, "backup_restore", backup=backup, confirm=True)
    store = hass.data[DOMAIN]
    assert store.eans == {B: SMASH} and store.codes[A]["name"] == "Peach Ice"
    # an older backup knows no list: it is not wiped
    del backup["data"]["codes"]
    await call(client, "backup_restore", backup=backup, confirm=True)
    assert store.codes[A]["name"] == "Peach Ice"
    odd = {"x": 1, A: {"name": ""}, B: {"name": "Fine", "pack_g": "?", "notes": "?"}}
    assert store._clean_codes(odd) == {B: {"brand": "", "name": "Fine", "pack_g": None, "notes": []}}
    assert store._clean_codes(None) == {} and store._clean_eans(["?"]) == {}


# ---- the documentation ----

PAGES = sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")])
TEXTS = (ROOT / "custom_components/hookah_mixer/frontend/panel/texts.js").read_text("utf-8")
TEXTS += (ROOT / "custom_components/hookah_mixer/engine/session.py").read_text("utf-8")  # messages of the timers
NOT_FROM_THE_DASHBOARD = {
    "Mixmaker – Hookah Mixer",
    "the best hit",
    # Home Assistant and voice assistants
    "Settings",
    "Voice assistants",
    "Expose",
    "Run Start hookah",
    "Alexa, turn on Start hookah",
    "Einstellungen",
    "Sprachassistenten",
    "Verfügbar machen",
    "Alexa, schalte Shisha starten ein",
    "bester Treffer",
    "Overview",
    "Übersicht",
    "Genuss / Hobby",
    "Cellar shelf 1",
    "Keller Regal 1",
    "Validate",
    "less mint next time",
    "nächstes Mal weniger Minze",
}


def _anchors(text: str) -> set[str]:
    """The anchors GitHub makes from the headings."""
    heads = re.findall(r"^#+ (.+)$", re.sub(r"```.*?```", "", text, flags=re.S), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_links_of_the_documentation_lead_somewhere(page: Path) -> None:
    text = page.read_text("utf-8")
    for link in re.findall(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"", text):
        target, _, anchor = "".join(link).partition("#")
        if ":" in target:
            continue
        file = (page.parent / target).resolve() if target else page
        assert file.is_file(), f"{page.name}: {target} is missing"
        if anchor:
            assert anchor in _anchors(file.read_text("utf-8")), f"{page.name}: #{anchor} is missing in {file.name}"


@pytest.mark.parametrize("language", ["en", "de"])
def test_the_documentation_names_real_buttons(language: str) -> None:
    pattern = r'"([^"\n]{3,60})"' if language == "en" else r"„([^“\n]{3,60})“"
    readme = ROOT / ("README.md" if language == "en" else "README.de.md")
    for page in [readme, *sorted((ROOT / "docs" / language).glob("*.md"))]:
        text = re.sub(r"```.*?```|`[^`]*`|<[^>]*>", "", page.read_text("utf-8"), flags=re.S)
        for quoted in re.findall(pattern, text):
            for part in quoted.split(" → "):
                assert part in TEXTS or part in NOT_FROM_THE_DASHBOARD, f"{page.name}: there is no {part!r}"


def test_the_front_page_is_short_and_every_page_is_linked() -> None:
    names = {p.name for p in (ROOT / "docs/en").glob("*.md")}
    assert names == {p.name for p in (ROOT / "docs/de").glob("*.md")}
    for language, readme in (("en", "README.md"), ("de", "README.de.md")):
        text = (ROOT / readme).read_text("utf-8")
        assert {n for n in names if f"docs/{language}/{n}" not in text} == set()
        prose = re.sub(r"\]\([^)]*\)|<[^>]*>|[|#>*`]", " ", text)
        assert len(re.findall(r"\w+", prose)) < 900
