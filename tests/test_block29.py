"""Block B29: plan an evening with several bowls (made-up data)."""

from __future__ import annotations

from collections import Counter

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import Tobacco, split_grams
from custom_components.hookah_mixer.evening import Stock, mix_level, plan_evening, targets
from custom_components.hookah_mixer.mixing import wishes_for
from custom_components.hookah_mixer.store import HookahStore

from .test_api import call, ready  # noqa: F401

SHELF = [
    ("Apfel", ["apple"], "light"),
    ("Traube", ["grape"], "light"),
    ("Pfirsich", ["peach"], "light"),
    ("Minze", ["mint"], "medium"),
    ("Mango", ["mango"], "medium"),
    ("Zitrone", ["lemon"], ""),
    ("Kirsche", ["cherry"], "strong"),
    ("Beere", ["blueberry"], "strong"),
    ("Orange", ["orange"], "strong"),
]


@pytest.fixture
def evening(hass, ready, monkeypatch):  # noqa: F811
    """A shelf of nine tobaccos; ``stock`` sets the grams that are left."""
    store: HookahStore = hass.data[DOMAIN]
    ids = {n: store.save_entry("Nordlicht", n, list(notes), "", None, level) for n, notes, level in SHELF}
    store.set_owned([t.id for t in store.tobaccos() if t.available and t.id not in ids.values()], False)
    real = store.tobaccos

    def stock(grams: dict[str, float]) -> None:
        by_id = {ids[n]: g for n, g in grams.items()}
        from dataclasses import replace

        monkeypatch.setattr(
            store, "tobaccos", lambda: [replace(t, stock_g=by_id[t.id]) if t.id in by_id else t for t in real()]
        )

    return store, ids, stock


def used(bowls, grams: float) -> Counter:
    total: Counter = Counter()
    for b in bowls:
        for tid, g in zip(b.ids, split_grams(grams, b.shares), strict=True):
            total[tid] += g
    return total


def test_targets_and_level() -> None:
    assert targets(3, "up") == [0.0, 1.0, 2.0] and targets(2, "down") == [2.0, 0.0] and targets(2, "any") == [None] * 2
    light, strong = (Tobacco(id=x, name=x, strength_level=x) for x in ("light", "strong"))
    blank = Tobacco(id="b", name="b")
    assert mix_level([light, strong], [50, 50]) == 1.0
    assert mix_level([light, blank], [25, 75]) == 0.75  # unknown counts as medium


def test_stock_goes_down() -> None:
    stock = Stock([Tobacco(id="a", name="a", stock_g=15.0), Tobacco(id="b", name="b")], 20.0)
    assert not stock.short(["a", "b"], [50, 50])
    stock.take(["a", "b"], [50, 50])
    assert stock.left == {"a": 5.0}
    assert stock.short(["a", "b"], [50, 50]) == {"a"} and not stock.short(["a", "b"], [25, 75])


async def test_from_light_to_strong(evening) -> None:
    store, _, _ = evening
    before, recent = dict(store.mixes), [list(x) for x in store.recent]
    spread = 0.0
    for _ in range(10):
        bowls = plan_evening(store, 3, 20.0)
        levels = [b.level for b in bowls]
        assert len(bowls) == 3 and levels == sorted(levels)
        assert len({frozenset(b.ids) for b in bowls}) == 3
        spread += levels[-1] - levels[0]
        down = [b.level for b in plan_evening(store, 3, 20.0, course="down")]
        assert down == sorted(down, reverse=True)
    assert spread / 10 > 0.6
    assert store.mixes == before and [list(x) for x in store.recent] == recent  # nothing is remembered


async def test_never_more_than_the_stock(evening) -> None:
    store, ids, stock = evening
    grams = {n: 15.0 for n, _, _ in SHELF}
    stock(grams)
    for _ in range(15):
        bowls = plan_evening(store, 6, 20.0, course="any")
        assert len(bowls) >= 3
        for tid, g in used(bowls, 20.0).items():
            assert g <= grams[next(n for n, i in ids.items() if i == tid)] + 0.05
    stock(dict.fromkeys(grams, 6.0))
    assert len(plan_evening(store, 8, 20.0)) < 3  # 54 g are never enough for three bowls


async def test_guests_and_wishes(evening) -> None:
    store, ids, _ = evening
    anna = store.save_guest(None, "Gast", ["mango"], ["cherry"])["id"]
    wishes = wishes_for(store, ["lemon"], [anna])
    for _ in range(5):
        for bowl in plan_evening(store, 3, 20.0, wishes=wishes):
            assert ids["Mango"] in bowl.ids
            assert not {ids["Kirsche"], ids["Zitrone"]} & set(bowl.ids)


async def test_command(hass, hass_ws_client, evening) -> None:
    store, ids, stock = evening
    client = await hass_ws_client(hass)
    plan = (await call(client, "evening", bowls=3, total_g=20))["result"]["bowls"]
    assert len(plan) == 3 and set(plan[0]) == {"ids", "shares", "score", "level"}
    ask = [{k: b[k] for k in ("ids", "shares")} for b in plan]
    other = (await call(client, "evening", bowls=3, total_g=20, at=1, plan=ask))["result"]["bowls"]
    assert len(other) == 1 and set(other[0]["ids"]) not in [set(b["ids"]) for b in plan]
    # what the others need is set aside, unless it was deducted already
    grams = dict.fromkeys(ids, 0.0)
    grams.update({"Mango": 10.0, "Pfirsich": 10.0})
    stock(grams)
    pair = {"ids": [ids["Mango"], ids["Pfirsich"]], "shares": [50, 50]}
    elsewhere = {"ids": [ids["Apfel"], ids["Traube"]], "shares": [50, 50]}
    again = {"bowls": 2, "total_g": 20, "at": 1, "size": 2}
    assert (await call(client, "evening", **again, plan=[pair, elsewhere]))["result"]["bowls"] == []
    for wrong in (
        {"at": 2, "plan": ask[:2]},
        {"at": 0, "plan": [{"ids": ["x", "y"], "shares": [50, 50]}]},
        {"at": 0, "plan": [{"ids": ask[0]["ids"], "shares": [0] * len(ask[0]["ids"])}]},
        {"at": 0},
    ):
        assert (await call(client, "evening", bowls=3, total_g=20, **wrong))["success"] is False


async def test_empty_shelf(evening) -> None:
    store, ids, _ = evening
    store.set_owned(list(ids.values()), False)
    assert plan_evening(store, 3, 20.0) == []


async def test_blocked_mixes_stay_out(evening) -> None:
    store, ids, _ = evening
    keep = [ids["Mango"], ids["Pfirsich"], ids["Zitrone"]]
    store.set_owned([i for i in ids.values() if i not in keep], False)
    first = plan_evening(store, 2, 20.0, course="any", size=2)
    assert first and len({frozenset(b.ids) for b in first}) == len(first)


async def test_big_shelf_keeps_the_wishes(evening, monkeypatch) -> None:
    store, _, _ = evening
    many = [Tobacco(id=f"x{i}", name=f"x{i}", notes=("apple", "peach", "grape")[i % 3 : i % 3 + 1]) for i in range(300)]
    many.append(Tobacco(id="mango", name="mango", notes=("mango",)))
    monkeypatch.setattr(store, "tobaccos", lambda: list(many))
    for _ in range(5):
        bowls = plan_evening(store, 3, 20.0, wishes=wishes_for(store, wanted=["mango"]))
        assert len(bowls) == 3 and all("mango" in b.ids for b in bowls)
