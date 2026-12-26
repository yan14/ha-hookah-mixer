"""Block B27: learning from the shares of kept mixes (#98)."""

from __future__ import annotations

import json

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.engine import Tobacco, apply_habits, build_mix, learn_habits
from custom_components.hookah_mixer.mixing import make_mix, start_shares
from custom_components.hookah_mixer.store import HookahStore

from .test_api import call, ready  # noqa: F401
from .test_block25 import shelf

FRUIT = ("mango", "peach", "grape", "raspberry", "pear", "cherry", "kiwi", "blueberry")
MINT = Tobacco(id="mint", name="mint", notes=("mint",))
ICE = Tobacco(id="ice", name="ice", notes=("ice",))


def fruit(note: str) -> Tobacco:
    return Tobacco(id=note, name=note, notes=(note,))


def kept(n: int, mint: float, cool: Tobacco = MINT) -> list:
    return [((fruit(f), cool), (100 - mint, mint)) for f in FRUIT[:n]]


def test_less_mint_again_and_again() -> None:
    habits = learn_habits(kept(5, 4))
    assert habits["mint"].less and habits["fam:fresh_cool"].less and set(habits) == {"mint", "fam:fresh_cool"}
    # another cooling tobacco is meant as well, and the mint is still in it
    for cool in (MINT, ICE):
        mix = (fruit("apple"), fruit("strawberry"), cool)
        usual = build_mix(mix).shares
        new, used = apply_habits(mix, usual, habits)
        assert sum(new) == 100 and usual[2] * 0.6 < new[2] < usual[2] and new[0] >= usual[0]
        assert [h.group for h in used] == ["mint" if cool is MINT else "fam:fresh_cool"]
    # without a cooling tobacco nothing changes
    mix = (fruit("apple"), fruit("strawberry"))
    assert apply_habits(mix, build_mix(mix).shares, habits) == (build_mix(mix).shares, ())


@pytest.mark.parametrize(
    "mixes",
    [
        kept(3, 3),  # too few
        kept(8, 10),  # as the mixer makes it
        [*kept(3, 3), *[((fruit(f), MINT), (75, 25)) for f in FRUIT[3:6]]],  # this way and that way
        [*kept(3, 4), *[((fruit(f), MINT), (90, 10)) for f in FRUIT[3:8]]],  # mostly left alone
        [((fruit("mango"),), (100,))] * 9,
        [((fruit("mango"), MINT), (0, 0))] * 9,
    ],
)
def test_no_habit(mixes) -> None:
    assert learn_habits(mixes) == {}


def test_it_stays_careful() -> None:
    """More mixes make it surer, but there is a limit, and what was already moved does not push further."""
    few, many = learn_habits(kept(4, 7))["mint"].change, learn_habits(kept(8, 7))["mint"].change
    assert many < few < 0
    wild = learn_habits(kept(8, 1))["mint"].change
    assert wild == -0.35
    mint = 7.0
    for _ in range(20):  # every suggestion is kept as it is
        habits = learn_habits(kept(8, mint))
        mint = apply_habits((fruit("plum"), MINT), (90.0, 10.0), habits)[0][1]
    assert mint >= 7


def test_more_of_something() -> None:
    mixes = [((fruit(f), fruit("lemon"), MINT), (40, 53, 7)) for f in FRUIT[:6]]
    habits = learn_habits(mixes)
    assert not habits["lemon"].less and "fam:citrus" not in habits  # one tobacco says nothing about the family


async def test_in_home_assistant(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)  # mango, lemon, mint, raspberry, vanilla, grape
    client = await hass_ws_client(hass)
    by_id = {t.id: t for t in store.tobaccos()}
    mint = ids[2]

    async def mint_share(other: str) -> float:
        mix = (await call(client, "suggest", selected=[other, mint]))["result"]["mix"]
        return mix["shares"][1]

    usual = await mint_share(ids[5])
    # suggestions and badly rated mixes teach nothing
    for other in (ids[0], ids[1], ids[3], ids[4]):
        store.save_mix([other, mint], shares=[97, 3], suggested=True)
    assert await mint_share(ids[5]) == usual
    for other in (ids[0], ids[1], ids[3], ids[4]):
        store.save_mix([other, mint], shares=[97, 3], rating=2)
    assert await mint_share(ids[5]) == usual
    for other in (ids[0], ids[1], ids[3], ids[4]):
        store.save_mix([other, mint], rating=4)
    less = await mint_share(ids[5])
    assert less < usual
    state = (await call(client, "state"))["result"]["habits"]
    assert state == {"on": True, "learned": [{"group": "fam:fresh_cool", "less": True, "mixes": 4}]}
    assert start_shares(store, [by_id[ids[5]], by_id[mint]])[1] == less
    mix, _used = make_mix(store, start_id=ids[5], keep=[mint], size=2, min_score=1)
    assert mix.shares[1] == less
    mix, _used = make_mix(store, start_id=ids[5], keep=[mint], size=2, min_score=1, held={mint: 20})
    assert mix.shares[1] == 20  # what is held stays
    # what is saved keeps its shares
    assert store.mixes["|".join(sorted((ids[0], mint)))]["shares"] == [97, 3]
    # switched off, and forgotten
    assert (await call(client, "habits_set", on=False))["result"]["habits"]["learned"]
    assert await mint_share(ids[5]) == usual
    assert (await call(client, "habits_set", on=True, forget=True))["result"]["habits"] == {"on": True, "learned": []}
    store.save_mix([ids[0], mint], rating=5)  # only the stars changed: still forgotten
    assert not store.learned()
    for other in (ids[0], ids[1], ids[3], ids[4]):
        store.save_mix([other, mint], shares=[96, 4])
    assert store.learned()

    # in the backup, not in what is shared
    file = json.loads(json.dumps(backup.export(store, "1.16.0")))
    other = HookahStore(hass)
    other.restore(backup.read(file))
    assert other.habit_data == store.habit_data
    del file["data"]["habits"]
    other.restore(backup.read(file))
    assert other.habit_data == store.habit_data
    shared = await call(client, "mix_share", ids=[ids[0], mint], shares=[60, 40])
    assert "habit" not in json.dumps([shared["result"], (await call(client, "shelf_export"))["result"]])
