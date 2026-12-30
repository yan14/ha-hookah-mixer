"""Block B46: the menu for guests and labels for containers (#129, #130), made-up data."""

from __future__ import annotations

import base64
from datetime import timedelta
import json
from pathlib import Path

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.const import DOMAIN, MENU_URL
from custom_components.hookah_mixer.share import encode_menu
from custom_components.hookah_mixer.store import HookahStore
from homeassistant.helpers import entity_registry as er

from .test_block12 import node
from .test_block39 import MIX, ok, two_boxes
from .test_ha import call, ready  # noqa: F401

DEMO = Path(__file__).parent.parent / "docs" / "demo"
ITEM = {"ids": MIX["ids"], "shares": MIX["shares"]}


def content(link: str) -> dict:
    raw = link.split("#mxg1.")[1]
    return json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))


async def test_guests_see_names_flavours_and_strength_only(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    assert (await ok(client, "state"))["menu"] == {
        "title": "",
        "items": [],
        "card": False,
        "shown": [],
        "wished": [],
        "link": "",
    }
    await ok(client, "mix_save", ids=MIX["ids"], shares=MIX["shares"], name="Private name", note="secret note")
    store.set_opinion(MIX["ids"][0], {"tolerate": 1, "note": "headache"})
    menu = (await ok(client, "menu_save", title=" Tonight ", items=[{**ITEM, "name": "Fresh"}, ITEM]))["menu"]
    assert menu["title"] == "Tonight" and menu["link"].startswith(f"{MENU_URL}#mxg1.")
    assert all(set(m) == {"id", "name", "notes", "strength"} for m in menu["shown"])
    sent = json.dumps(content(menu["link"]))
    by_id = {t.id: t for t in store.tobaccos()}
    for word in ("Private", "secret", "headache", *MIX["ids"], *(by_id[i].name for i in MIX["ids"])):
        assert word not in sent, word
    assert content(menu["link"])["m"][0][0] == "Fresh" and content(menu["link"])["m"][1][0] == ""


async def test_blocked_and_deleted_mixes_disappear(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    item = (await ok(client, "menu_save", items=[ITEM], card=True))["menu"]["items"][0]
    await ok(client, "menu_wish", item=item["id"])
    bid = store.block(MIX["ids"][:2], True)
    menu = (await ok(client, "state"))["menu"]
    assert menu["items"] and not menu["shown"] and not menu["link"] and not menu["wished"]
    assert not (await call(client, "menu_wish", item=item["id"]))["success"]
    store.unblock(bid)
    assert (await ok(client, "state"))["menu"]["shown"]
    store.menu["items"][0]["ids"] = ["gone", MIX["ids"][0]]
    store.menu["items"][0]["shares"] = [50, 50]
    assert not store.menu_items()
    # what is there already can be saved with the rest, something new that nobody knows cannot
    await ok(client, "menu_save", items=store.menu["items"], title="x")
    assert not (await call(client, "menu_save", items=[{"ids": ["gone", "too"], "shares": [50, 50]}]))["success"]
    assert not (await call(client, "menu_save", items=[{**ITEM, "shares": [1]}]))["success"]
    assert not (await call(client, "menu_save", items=[ITEM] * 13))["success"]


async def test_wishes(hass, hass_ws_client, ready, freezer) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    items = (await ok(client, "menu_save", items=[ITEM, ITEM]))["menu"]["items"]
    for i in (0, 0, 1):
        menu = (await ok(client, "menu_wish", item=items[i]["id"]))["menu"]
    assert [w["item"] for w in menu["wished"]] == [items[1]["id"], items[0]["id"], items[0]["id"]]
    assert all(set(w) == {"item", "ts"} for w in store.wished)  # nobody writes down who
    menu = (await ok(client, "menu_wish_done", item=items[0]["id"]))["menu"]
    assert len(menu["wished"]) == 1
    freezer.tick(timedelta(hours=19))
    assert store.menu_json()["wished"] == []
    await ok(client, "menu_save", items=items[:1])
    assert store.wished == []


async def test_other_users_only_see_it_when_released(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    entity = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{DOMAIN}_guest_menu")
    await ok(client, "menu_save", title="Tonight", items=[{**ITEM, "name": "Fresh"}])
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "0" and hass.states.get(entity).attributes["title"] == ""
    await ok(client, "menu_save", title="Tonight", items=[{**ITEM, "name": "Fresh"}], card=True)
    await hass.async_block_till_done()
    state = hass.states.get(entity)
    (mix,) = state.attributes["mixes"]
    assert state.state == "1" and set(mix) == {"name", "notes", "strength", "flavours"}


async def test_the_commands_are_for_administrators(hass, hass_ws_client, ready, hass_read_only_access_token) -> None:  # noqa: F811
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for kind, more in (("menu_save", {"items": []}), ("menu_wish", {"item": "x"}), ("menu_wish_done", {})):
        assert (await call(client, kind, **more))["error"]["code"] == "unauthorized"


async def test_the_menu_is_in_the_backup(hass) -> None:
    store = HookahStore(hass)
    store.save_menu("Tonight", [{**ITEM, "name": "Fresh"}, {**ITEM, "shares": [0, 0]}, {"ids": ["a"]}, "x"], True)
    file = json.loads(json.dumps(backup.export(store, "1.33.0")))
    assert backup.preview(store, file)["file"]["menu"] == 1 and "wished" not in file["data"]
    other = HookahStore(hass)
    other.restore(backup.read(file))
    assert other.menu == store.menu


def decoded(codes: list[str]) -> list:
    module = (DEMO / "menu-code.js").as_uri()
    return node(
        f"const {{ decodeMenu }} = await import({json.dumps(module)});"
        f"console.log(JSON.stringify({json.dumps(codes)}.map((c) => {{ try {{ return decodeMenu(c); }} catch (e) {{ return 0; }} }})));"
    )


def test_the_page_reads_what_the_integration_writes() -> None:
    mixes = [
        {"name": "Größe <b>", "notes": ["mango", "blood_orange"], "strength": "medium"},
        {"name": "", "notes": [], "strength": ""},
    ]
    (got,) = decoded([f"{MENU_URL}#{encode_menu('Heute & morgen', mixes)}"])
    assert got == {"title": "Heute & morgen", "mixes": mixes}
    raw = [
        "{}",
        '{"m":[]}',
        '{"m":[["a","mint",9]]}',
        '{"m":[["a","mint"]]}',
        '{"m":[[1,"mint",1]]}',
        '{"m":[["a","b","1"]]}',
    ]
    raw.append(json.dumps({"m": [["a", "mint", 1]] * 13}))
    bad = ["mxg1." + base64.urlsafe_b64encode(x.encode()).decode().rstrip("=") for x in raw]
    assert decoded(["", "mxg1.%%%%%%%%%", *bad]) == [0] * (len(bad) + 2)


def test_the_largest_menu_still_fits_into_a_code() -> None:
    mix = {
        "name": "n" * 40,
        "notes": ["passion_fruit", "dragon_fruit", "orange_blossom", "cotton_candy"],
        "strength": "strong",
    }
    assert len(f"{MENU_URL}#{encode_menu('t' * 40, [mix] * 12)}") < 2900  # 2953 bytes are the limit


async def test_the_code_of_a_label_opens_its_container(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    one, two = await two_boxes(client)
    assert store.box_by_tag(f"mixmaker-{one}")["id"] == one
    assert store.box_by_tag("mixmaker-gone") is None and store.box_by_tag("mixmaker-") is None
    for tag, box in ((f"mixmaker-{two}", two), ("mixmaker-gone", None)):
        hass.bus.async_fire("tag_scanned", {"tag_id": tag, "device_id": "x"})
        await hass.async_block_till_done()
        assert (store.recent_scan() or None) == (box or two)
