"""Block B54: corrections from the diary (#141). Made-up data."""

from __future__ import annotations

from collections import Counter

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.engine.model import Tobacco
from custom_components.hookah_mixer.engine.structure import balance, role_shares
from custom_components.hookah_mixer.engine.tuning import MAX_STEPS, evidence, loudness, proposals, report, suggested
from custom_components.hookah_mixer.store import HookahStore

from .test_block25 import shelf
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401


def tobacco(name: str, *notes: str) -> Tobacco:
    return Tobacco(id=name, name=name, notes=notes)


ONE = [tobacco("m", "mango"), tobacco("c", "cinnamon")]
TWO = [tobacco("p", "peach"), tobacco("c", "cinnamon")]


def sessions(*says: str, mixes=(ONE, TWO), shares=None, guard: str = ""):
    """One session per word, the mixes in turn, with the suggested shares unless said otherwise."""
    for i, how in enumerate(says):
        mix = mixes[i % len(mixes)]
        taste = {"cinnamon": how} | ({mix[0].notes[0]: guard} if guard else {})
        yield mix[0].id, mix, shares or role_shares(mix), taste, f"2026-12-{i + 1:02}"


def proposed(rows, levels=None, since=None):
    return proposals(evidence(rows, levels or {}, since or {}), levels or {})


def test_only_clear_words_from_enough_sessions_and_mixes() -> None:
    assert proposed(sessions(*["much"] * 4)) == {"cinnamon": 1}
    assert proposed(sessions(*["little"] * 4)) == {"cinnamon": -1}
    assert proposed(sessions("much", "much", "much", "yes")) == {"cinnamon": 1}
    assert not proposed(sessions(*["much"] * 3))  # too few
    assert not proposed(sessions(*["much"] * 9, mixes=(ONE,)))  # one mix only
    assert not proposed(sessions("much", "little", "much", "little", "much"))  # contradicting
    assert not proposed(sessions(*["much"] * 2, *["yes"] * 2))
    assert not proposed(sessions(*["much"] * 4, guard="much"))  # everything was too much: not one flavour


def test_the_share_decides_whether_a_session_says_something() -> None:
    usual = role_shares(ONE)[1]
    double, half = (100 - 2 * usual, 2 * usual), (100 - usual / 2, usual / 2)
    assert not proposed(sessions(*["much"] * 4, shares=double))  # no wonder
    assert not proposed(sessions(*["little"] * 4, shares=half))
    assert proposed(sessions(*["much"] * 4, shares=half)) == {"cinnamon": 1}
    assert proposed(sessions(*["little"] * 4, shares=double)) == {"cinnamon": -1}
    far = evidence(sessions(*["yes"] * 4, shares=double), {}, {})
    assert not far  # that it came through then says nothing about the estimate


def test_small_steps_with_a_limit() -> None:
    before, one, two = role_shares(ONE), suggested(ONE, {"cinnamon": 1}), suggested(ONE, {"cinnamon": 2})
    assert before[1] > one[1] > two[1] > before[1] * 0.6
    assert all(sum(s) == 100 for s in (before, one, two))
    rows = [("x", m, suggested(m, {"cinnamon": 1}), {"cinnamon": "much"}, "2027") for m in (ONE, TWO) * 2]
    rows = [(m[0].id, m, s, t, w) for _, m, s, t, w in rows]
    assert proposed(rows, {"cinnamon": 1}) == {"cinnamon": 2}
    assert not proposed(rows, {"cinnamon": MAX_STEPS})
    assert not proposed(rows, {"cinnamon": 1}, {"cinnamon": "2027"})  # decided after these sessions
    assert suggested(ONE, {}) == before


def test_the_warning_follows() -> None:
    mix = [tobacco("a", "caramel"), tobacco("b", "lemon")]
    sweet = [loudness(t, {"caramel": 2}) for t in mix]
    assert sweet[0] > 1 and sweet[1] == 1
    plain, loud = balance(mix, [80, 20])[0], balance(mix, [80, 20], sweet)[0]
    assert loud < plain  # the sweet part counts for more


def test_the_text_says_nothing_about_the_user() -> None:
    text = report(sessions(*["much"] * 3, "yes"), {"cinnamon": 1})
    assert "cinnamon (spice): loudness 1.6, corrected by +1; too much 3, too little 0, came through 1; mixes: 2" in text
    assert "2026" not in text and "mango" not in text
    assert report([], {}) == ""


def test_no_part_of_the_store_hides_a_method_of_another() -> None:
    names = Counter(n for c in HookahStore.__mro__[:-1] for n, v in vars(c).items() if callable(v) and n[:2] != "__")
    assert not [n for n, count in names.items() if count > 1]


async def noted(hass, ready) -> tuple[HookahStore, list[str], str]:  # noqa: F811
    """Two mixes around the same tobacco, each smoked twice with the suggested shares, and it was too much."""
    store, ids = await shelf(hass, ready)
    by_id = {t.id: t for t in store.tobaccos()}
    last = next(i for i in ids if by_id[i].notes)
    others = [i for i in ids if by_id[i].notes and not set(by_id[i].notes) & set(by_id[last].notes)][:2]
    note = by_id[last].notes[0]
    for other in others:
        mix = store.save_mix([other, last], favorite=True)
        key = "|".join(sorted([other, last]))
        assert store.mixes[key] is mix
        for day in (3, 6):
            store.add_diary(key, result="x", taste={note: "much"}, day=_ago(day))
    return store, [*others, last], note


def _ago(days: int):
    from datetime import timedelta

    from homeassistant.util import dt as dt_util

    return dt_util.now().date() - timedelta(days=days)


async def test_take_it_and_take_it_back(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids, note = await noted(hass, ready)
    client = await hass_ws_client(hass)
    pair = [ids[0], ids[2]]

    async def start() -> list[float]:
        return (await ok(client, "suggest", selected=pair, limit=1))["mix"]["shares"]

    saved, usual = str(store.mixes), await start()
    got = (await ok(client, "tuning"))["tuning"]
    (one,) = got["suggest"]
    assert (one["note"], one["less"], one["agree"], one["sessions"], one["mixes"]) == (note, True, 4, 4, 2)
    assert one["after"][one["ids"].index(ids[2])] < one["before"][one["ids"].index(ids[2])]
    assert store.levels() == {} and await start() == usual and (await ok(client, "mixes"))["tuning_open"] == 1
    took = await ok(client, "tuning_decide", note=note, accept=True)
    assert not took["tuning"]["suggest"] and took["tuning"]["active"][0]["level"] == 1
    less = (await ok(client, "suggest", selected=pair, limit=1))["mix"]
    assert less["shares"][1] < usual[1] and less["habits"] == [{"group": note, "less": True, "tuned": True}]
    assert str(store.mixes) == saved  # the saved mixes stay
    await ok(client, "tuning_back", before=took["before"])
    assert await start() == usual and store.tuning_open() == 1
    no = await ok(client, "tuning_decide", note=note, accept=False)
    assert await start() == usual and not no["tuning"]["suggest"] and not no["tuning"]["active"]
    await ok(client, "tuning_back", before=no["before"])
    await ok(client, "tuning_decide", note=note, accept=True)
    back = await ok(client, "tuning_back", note=note)
    assert await start() == usual and not back["tuning"]["active"] and not back["tuning"]["suggest"]
    await ok(client, "tuning_back", before=back["before"])
    assert store.levels() == {note: 1}
    await ok(client, "tuning_back")
    assert store.levels() == {}
    await client.send_json_auto_id({"type": "hookah_mixer/tuning_decide", "note": "mango", "accept": True})
    assert (await client.receive_json())["error"]["code"] == "not_found"


async def test_the_diary_keeps_the_shares_of_the_session(hass, ready) -> None:  # noqa: F811
    store, ids, note = await noted(hass, ready)
    key = "|".join(sorted([ids[0], ids[2]]))
    had = [dict(e["shares"]) for e in store.mixes[key]["diary"]]
    assert all(set(h) == {ids[0], ids[2]} and abs(sum(h.values()) - 100) < 1 for h in had)
    store.save_mix([ids[0], ids[2]], shares=[20, 80])
    e = store.mixes[key]["diary"][0]
    store.edit_diary(key, e["ts"], result="y", taste=e["taste"])
    assert [x["shares"] for x in store.mixes[key]["diary"]] == had and store.tuning_open() == 1
    for mix in store.mixes.values():  # from before 1.40: the shares are not known, so they do not count
        for x in mix["diary"]:
            x["shares"] = {}
    assert store.tuning_open() == 0


async def test_a_correction_is_no_habit(hass, ready) -> None:  # noqa: F811
    store, ids, note = await noted(hass, ready)
    store.decide(note, True)
    for other in (x.id for x in store.tobaccos()[:12] if x.notes and x.id not in ids):
        store.save_mix([other, ids[2]], shares=store._tuned_shares([other, ids[2]], store.levels()), rating=5)
    assert not store.learned()
    store.take_back()
    assert not store.learned()


async def test_backup(hass, ready) -> None:  # noqa: F811
    store, _, note = await noted(hass, ready)
    store.decide(note, True)
    file = backup.export(store, "1.40.0")
    assert backup.preview(store, file)["file"]["tuning"] == 1
    assert HookahStore.clean_user_data(file["data"])["tuning"][note]["level"] == 1
    for bad in (None, [], {"mango": 1}, {"mango": {"level": 9}}, {"x": {"level": 1}}, {"mango": {"level": True}}):
        assert HookahStore._clean_tuning(bad) == {}


@pytest.mark.parametrize("name", ["tuning", "tuning_decide", "tuning_back"])
async def test_only_for_administrators(hass, hass_ws_client, hass_admin_user, ready, name) -> None:  # noqa: F811
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    extra = {"note": "mango", "accept": True} if name == "tuning_decide" else {}
    assert (await call(client, name, **extra))["error"]["code"] == "unauthorized"
