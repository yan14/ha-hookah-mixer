"""Block B41: the diary by date and the last rest (#123), one mix after the other (#132). Made-up data."""

from __future__ import annotations

from datetime import timedelta
import random

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import (
    BALANCE_LIMIT,
    Tobacco,
    balance,
    default_shares,
    load_catalog,
    split_grams,
    use_rest,
)
from custom_components.hookah_mixer.larder_source import async_refresh
from custom_components.hookah_mixer.mixer_data import mixer_data
from custom_components.hookah_mixer.mixing import make_mix
from homeassistant.util import dt as dt_util

from .test_block9 import Larder9, entry, stock9
from .test_block39 import KEY, MIX, ok, two_boxes
from .test_ha import ready  # noqa: F401
from .test_larder_716 import NANA, SMASH, items


def tob(tid: str, *notes: str) -> Tobacco:
    return Tobacco(id=tid, name=tid, brand="Nordlicht", notes=notes)


# ---- the whole rest ----
def test_the_last_grams_are_used_up() -> None:
    three = [tob("a", "mango"), tob("b", "peach"), tob("c", "lemon")]
    usual = default_shares(three)
    for rest in (3, 5, 8.4):
        out = use_rest(three, usual, 20, {"b": rest})
        assert split_grams(20, out)[1] == rest and sum(out) == pytest.approx(100, abs=0.05)
    # more than a partner may have stays in the pack; mint stays a hint
    assert split_grams(20, use_rest(three, usual, 20, {"b": 18}))[1] <= 10
    cool = [tob("a", "mango"), tob("b", "peach"), tob("ice", "ice")]
    assert use_rest(cool, default_shares(cool), 20, {"ice": 9})[2] <= 10
    # what was held on to keeps its share
    assert use_rest(three, usual, 20, {"b": 4}, fixed=["a"])[0] == usual[0]


def test_never_more_than_there_is_and_never_out_of_balance() -> None:
    kinds, rng = [t for t in load_catalog() if t.notes], random.Random(41)
    whole = 0
    for _ in range(1500):
        some = rng.sample(kinds, rng.randint(2, 5))
        shares, total = default_shares(some), rng.choice([12, 20, 24, 50])
        rests = {t.id: round(rng.uniform(0.5, 20), 1) for t in rng.sample(some, rng.randint(1, len(some)))}
        out = use_rest(some, shares, total, rests)
        assert sum(out) == pytest.approx(100, abs=0.05) and min(out) >= 0
        grams = split_grams(total, out)
        if out != tuple(shares) and len(rests) == 1:
            (tid, rest) = next(iter(rests.items()))
            got = grams[[t.id for t in some].index(tid)]
            assert got <= rest
            whole += got == rest
        if balance(some, shares)[0] >= BALANCE_LIMIT:
            assert balance(some, out)[0] >= BALANCE_LIMIT
    assert whole > 100


async def test_only_with_known_grams(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    ask = {"ids": [SMASH, NANA], "shares": [70, 30], "total_g": 20}
    assert await ok(client, "rest_shares", **ask) == {"shares": [70, 30], "rests": {}}
    assert not (await _fails(client, "rest_shares", **{**ask, "shares": [100]}))
    assert not (await _fails(client, "rest_shares", **{**ask, "ids": [SMASH, "nothere"]}))

    larder = Larder9(hass, stock9(), [])
    answer = await ok(client, "rest_shares", **ask)
    assert answer["rests"] == {NANA: 8.0}
    assert split_grams(20, answer["shares"]) == (12.0, 8.0)
    assert not larder.taken and not store.mixes  # nothing is deducted or saved
    mix = await ok(client, "mix_and_match", size=2, use_rest=True)
    assert set(mix["mix"]["ids"]) == {SMASH, NANA}
    assert make_mix(mixer_data(store), size=2, use_rest=True)


async def _fails(client, what, **data) -> bool:
    from .test_ha import call

    return (await call(client, what, **data))["success"]


# ---- last smoked ----
async def test_never_and_not_known_are_told_apart(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store = await hass_ws_client(hass), hass.data[DOMAIN]
    new = store.save_entry("Nordlicht", "Mango", ["mango"], "")
    store.events.clear()
    assert store.last_smoked() == {}  # nothing is known, so nothing is said
    store.log_event("added", [new])
    assert store.last_smoked() == {new: ""}
    store.log_event("used_up", [new])  # smoked, given away or thrown away: nobody knows
    assert store.last_smoked() == {}

    await ok(client, "diary_add", key=await _saved(client), smoked=True, day="2026-01-05")
    answer = await ok(client, "mixes")
    assert {k: v[:10] for k, v in answer["smoked"].items()} == {SMASH: "2026-01-05", NANA: "2026-01-05"}
    await ok(client, "diary_add", key=await _saved(client), result="fine", day="2026-02-01")
    await ok(client, "diary_add", key=await _saved(client), result="late", day="2025-02-01")
    assert (await ok(client, "state"))["smoked"][SMASH].startswith("2026-02-01")


async def _saved(client) -> str:
    return (await ok(client, "mix_save", ids=[SMASH, NANA]))["mix"]["key"]


async def test_larder_knows_it_too(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client, store, now = await hass_ws_client(hass), hass.data[DOMAIN], dt_util.utcnow()
    thrown = entry("Black Nana", 5, now - timedelta(days=1), brand="Nameless", outcome="expired")
    larder = Larder9(hass, stock9(), [entry("Smash", 10, now - timedelta(days=30)), thrown])
    await async_refresh(hass, store, force=True)
    smoked = store.last_smoked()
    assert smoked[SMASH][:10] == (now - timedelta(days=30)).date().isoformat() and NANA not in smoked

    # deducted for a container is not smoked yet
    one, _ = await two_boxes(client)
    await ok(client, "box_fill", box_id=one, **MIX)
    done = await ok(client, "take_grams", items=items(), key=KEY, for_box=True)
    await ok(client, "box_book", box_id=one, booking=done["booking"])
    larder.entries.insert(0, entry("Smash", 5, dt_util.utcnow()))
    await async_refresh(hass, store, force=True)
    assert store.last_smoked()[SMASH] == smoked[SMASH]
    await ok(client, "box_empty", box_id=one, smoked=True)
    assert store.last_smoked()[SMASH] > smoked[SMASH]
