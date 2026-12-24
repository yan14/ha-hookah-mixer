"""Block B10: use-up mix, travel bag, shopping list, diary entry with the deduction (made-up data)."""

from __future__ import annotations

from datetime import timedelta
import random

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import Tobacco, boosts, mix_and_match, pack_bag, stock_features, urgency
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .helpers import BY_ID, STOCK
from .test_ha import FakeLarder, call, pack, product, ready  # noqa: F401
from .test_larder_716 import FEATURES, NANA, SMASH, Larder716, items, stock

KEY = f"{SMASH}|{NANA}"


# ---- use up: engine ----
def test_urgency() -> None:
    t = Tobacco("a", "x", notes=("mint",), stock_g=12)

    def kinds(**kw):
        return [(u.kind, u.value) for u in urgency(t, **kw)]

    assert kinds() == [] == kinds(open_days=20, date_days=46, bowl_g=11)
    assert kinds(open_days=21) == [("open", 21)]
    assert kinds(open_days=30, date_days=-3, bowl_g=20) == [("expired", 3), ("last", 12), ("open", 30)]
    assert kinds(date_days=0) == [("expires", 0)]
    levels = [urgency(t, open_days=d)[0].level for d in (21, 60, 90, 400)]
    assert levels == sorted(levels) and levels[-1] == 1.0 and levels[0] > 0
    assert boosts({"a": urgency(t, date_days=-1), "b": []}) == {"a": 8.0}


def test_boost_makes_it_likely_but_the_fit_decides() -> None:
    start = BY_ID["t01"]

    def drawn(boost):
        rng = random.Random(4)
        made = [mix_and_match(start, STOCK, size=2, rng=rng, boost=boost) for _ in range(200)]
        return [m.tobaccos[1].id for m in made if m]

    plain = drawn({})
    rare = min(set(plain), key=plain.count)
    assert drawn({rare: 8.0}).count(rare) > 2 * plain.count(rare)
    never = {t.id for t in STOCK} - set(plain) - {start.id}
    assert never and not never & set(drawn(dict.fromkeys(never, 1000.0)))  # what does not fit stays out


# ---- travel bag: engine ----
def test_pack_bag() -> None:
    tob = {
        "a": Tobacco("a", "A", stock_g=10),
        "b": Tobacco("b", "B", stock_g=None),
        "c": Tobacco("c", "C", stock_g=0),
    }
    mixes = [
        (["a", "b"], [60, 40], 2),
        (["a", "c"], [50, 50], 1),
        (["a", "b"], [60, 40], 0),
        (["a", "gone"], [50, 50], 3),
    ]
    bag = pack_bag(mixes, tob, 20)
    assert bag["bowls"] == 3 and bag["total_g"] == 60
    assert [(r["id"], r["grams"], r["missing_g"]) for r in bag["rows"]] == [
        ("a", 34, 24),
        ("b", 16, None),
        ("c", 10, 10),
    ]
    assert pack_bag([], tob, 20) == {"bowls": 0, "total_g": 0, "rows": []}


# ---- in Home Assistant ----
async def test_use_up_names_the_reason(hass, hass_ws_client, ready) -> None:  # noqa: F811
    today = dt_util.now().date()
    old, soon = (today - timedelta(days=80)).isoformat(), (today + timedelta(days=5)).isoformat()
    FakeLarder(
        hass,
        [
            product("Aino", "Smash", 90.0, pack("smash", grams=90, opened=True, opened_on=old)),
            product("Nameless", "Black Nana", 8.0, pack("nana", grams=8, best_before=soon)),
        ],
    )
    client = await hass_ws_client(hass)
    made = (await call(client, "mix_and_match", size=2, use_up=True))["result"]
    reasons = {u["id"]: [r["kind"] for r in u["reasons"]] for u in made["use_up"]}
    assert reasons == {SMASH: ["open"], NANA: ["expires", "last"]}
    assert "use_up" not in (await call(client, "mix_and_match", size=2))["result"]
    answer = await hass.services.async_call(
        DOMAIN, "generate_mix", {"size": 2, "use_up": True}, blocking=True, return_response=True
    )
    assert {u["reason"] for u in answer["mix"]["use_up"]} == {"open", "expires"}


async def test_bag_is_remembered_and_books_nothing(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=[SMASH, NANA], shares=[60, 40], total_g=20)
    bag = (await call(client, "bag", bowls={KEY: 2, "gone|x": 4}, bowl_g=15))["result"]
    assert bag["bag"] == {"bowls": {KEY: 2}, "bowl_g": 15.0}
    assert [(r["id"], r["grams"], r["missing_g"]) for r in bag["rows"]] == [(SMASH, 18.0, 0), (NANA, 12.0, 4.0)]
    assert (await call(client, "state"))["result"]["bag"]["bowls"] == {KEY: 2} and not larder.taken
    await call(client, "mix_delete", key=KEY)
    assert (await call(client, "bag", bowls={KEY: 2}))["result"]["rows"] == []


def test_feature_name() -> None:
    assert "shopping" in stock_features({"features": [*FEATURES, "add_to_shopping_list"]})
    assert "shopping" not in stock_features({"features": FEATURES})


async def test_shopping_list_of_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    class Larder717(FakeLarder):
        async def get_stock(self, call_: ServiceCall):
            return {**await super().get_stock(call_), "features": [*FEATURES, "add_to_shopping_list"]}

    asked = []

    async def add(call_: ServiceCall):
        asked.append(dict(call_.data))
        if len(asked) == 3:
            raise HomeAssistantError("no list")
        return {"list": "todo.tobacco", "item": call_.data["product"], "already": len(asked) == 2}

    Larder717(hass, stock())
    hass.services.async_register("larder", "add_to_shopping_list", add, supports_response=SupportsResponse.OPTIONAL)
    hass.states.async_set("todo.tobacco", "0", {"friendly_name": "Tobacco shop"})
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    result = (await call(client, "shopping_add", tobacco_id=NANA))["result"]
    assert result == {"item": "Black Nana", "already": False, "list": "Tobacco shop"}
    missing = next(t for t in state["tobaccos"] if not t["owned"])
    assert (await call(client, "shopping_add", tobacco_id=missing["id"]))["result"]["already"]
    assert asked == [
        {"product": "Black Nana", "brand": "Nameless", "leisure": True},
        {"product": missing["name"], "brand": missing["brand"], "leisure": True},
    ]
    assert not (await call(client, "shopping_add", tobacco_id=NANA))["success"]
    assert not (await call(client, "shopping_add", tobacco_id="gone"))["success"]


async def test_shopping_list_without_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    lines = [{"summary": "nameless black nana"}]

    async def get(call_: ServiceCall):
        return {"todo.shop": {"items": lines}}

    async def add(call_: ServiceCall):
        assert call_.data["entity_id"] in ("todo.shop", ["todo.shop"])
        lines.append({"summary": call_.data["item"]})

    hass.services.async_register("todo", "get_items", get, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("todo", "add_item", add)
    hass.states.async_set("todo.shop", "1")
    client = await hass_ws_client(hass)
    assert (await call(client, "shopping_add", tobacco_id=SMASH))["error"]["code"] == "no_list"
    assert not (await call(client, "set_todo_list", entity_id="light.kitchen"))["success"]
    assert (await call(client, "set_todo_list", entity_id="todo.shop"))["success"]
    assert (await call(client, "shopping_add", tobacco_id=NANA))["result"]["already"]
    assert not (await call(client, "shopping_add", tobacco_id=SMASH))["result"]["already"]
    assert [x["summary"] for x in lines] == ["nameless black nana", "Aino Smash"]
    assert (await call(client, "state"))["result"]["todo_list"] == "todo.shop"


async def test_mixer_view_is_kept(hass, ready, hass_ws_client) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    assert (await call(client, "state"))["result"]["mixer_view"] == "smoke"
    assert not (await call(client, "set_view", view="cube"))["success"]
    assert (await call(client, "set_view", view="bowl"))["success"]
    assert (await call(client, "state"))["result"]["mixer_view"] == "bowl"


async def diary(client) -> list[dict]:
    mixes = (await call(client, "state"))["result"]["mixes"]
    return next((m["diary"] for m in mixes if m["key"] == KEY), [])


async def test_diary_entry_with_the_deduction(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    first = (await call(client, "take_grams", items=items()))["result"]
    assert first["diary"] is False and await diary(client) == []

    await call(client, "extra_save", tobacco_id=SMASH, price=20, pack_g=200)
    await call(client, "extra_save", tobacco_id=NANA, price=10, pack_g=100)
    done = (await call(client, "take_grams", items=items(6, 3), diary=True))["result"]
    (entry,) = await diary(client)  # the mix was saved for it
    assert done["diary"] and entry["booked"] == {"id": done["booking"], "grams": 9.0, "cost": 0.9, "undone": ""}

    # what is written down afterwards belongs to this session
    await call(client, "diary_add", key=KEY, result="smooth")
    (entry,) = await diary(client)
    assert entry["result"] == "smooth" and entry["booked"]["grams"] == 9.0
    await call(client, "diary_add", key=KEY, result="another evening")
    assert [e["booked"] is None for e in await diary(client)] == [False, True]

    # taken back: the entry stays and says so
    larder.refuse = {"u3"}
    await call(client, "undo_take", booking=done["booking"])
    assert (await diary(client))[0]["booked"]["undone"] == "part"
    larder.refuse = set()
    await call(client, "undo_take", booking=done["booking"])
    entries = await diary(client)
    assert entries[0]["booked"]["undone"] == "all" and len(entries) == 2


async def test_undo_in_larder_marks_the_entry(hass, hass_ws_client, ready) -> None:  # noqa: F811
    larder = Larder716(hass, stock())
    client = await hass_ws_client(hass)
    await call(client, "mix_save", ids=[SMASH, NANA], name="Mine")  # one that only the deduction made would go back
    await call(client, "take_grams", items=items(), diary=True)
    larder.fire("undo", "smash", undo_id="u1")
    larder.fire("undo", "nana", undo_id="u2")
    await hass.async_block_till_done()
    (entry,) = await diary(client)
    assert entry["booked"]["undone"] == "all" and entry["booked"]["cost"] is None


async def test_nothing_booked_nothing_noted(hass, hass_ws_client, ready) -> None:  # noqa: F811
    Larder716(hass, stock(smash=50.0, nana=2.0))
    client = await hass_ws_client(hass)
    done = (await call(client, "take_grams", items=items(), strict=True, diary=True))["result"]
    assert done["nothing_booked"] and not done["diary"] and await diary(client) == []


@pytest.mark.parametrize("bad", [None, 1, {}, {"grams": -1}, {"grams": "x"}, {"grams": float("nan")}])
def test_damaged_deductions_are_dropped(bad) -> None:
    from custom_components.hookah_mixer.store import HookahStore

    (entry,) = HookahStore._clean_diary([{"ts": "2026-12-01", "booked": bad}])
    assert entry["booked"] is None
