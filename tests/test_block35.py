"""Block B35: what shall it be, cards and four questions (#117, made-up data)."""

from __future__ import annotations

import pytest

from custom_components.hookah_mixer.asking import CARDS, Answers, ask_mix, card_starts, cards_state
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import DIRECTIONS, Goal, Tobacco, Word, check_goal, fit_shares, read_mood
from custom_components.hookah_mixer.engine.ask import ice_share, leaf_shares, level

from .test_ha import call, ready  # noqa: F401

KINDS = [
    # name, notes, leaf, strength
    ("Pfirsich hell", ["peach"], "virginia", "light"),
    ("Mango hell", ["mango"], "virginia", "light"),
    ("Traube hell", ["grape"], "virginia", "medium"),
    ("Orange hell", ["orange"], "virginia", "light"),
    ("Himbeere dunkel", ["raspberry"], "dark", "strong"),
    ("Kirsche dunkel", ["cherry"], "dark", "strong"),
    ("Zitrone dunkel", ["lemon"], "dark", "medium"),
    ("Pures Eis", ["ice"], "virginia", ""),
    ("Melone Eis", ["watermelon", "ice"], "virginia", "light"),
    ("Beere ohne Angabe", ["blueberry"], "", ""),
]


def tob(i: str, notes: str = "peach", base: str = "", strength: str = "") -> Tobacco:
    return Tobacco(id=i, name=i, notes=tuple(notes.split()), base=base, strength_level=strength)


async def shelf(hass) -> tuple:
    store = hass.data[DOMAIN]
    ids = {name: store.save_entry("Nordlicht", name, notes, base, strength=lv) for name, notes, base, lv in KINDS}
    store.set_owned([t.id for t in store.tobaccos() if t.available and t.id not in ids.values()], False)
    return store, ids


def test_shares_come_as_close_as_they_can() -> None:
    mix = [tob("a", base="virginia"), tob("b", "mango", "dark"), tob("c", "grape", "dark")]
    goal = Goal({"virginia": 30, "dark": 70})
    shares = fit_shares(goal, mix, (60.0, 25.0, 15.0))
    assert sum(shares) == 100 and shares[0] == 30 and min(shares) >= 5
    assert fit_shares(Goal(), mix, (60.0, 25.0, 15.0)) == (60.0, 25.0, 15.0)
    # ice does not take over the bowl, also when it is to be really cold
    cold = [tob("a"), tob("b", "ice")]
    assert fit_shares(Goal(ice="cold"), cold, (90.0, 10.0)) == (85.0, 15.0)
    assert fit_shares(Goal(ice="touch"), cold, (90.0, 10.0)) == (90.0, 10.0)
    # every tobacco with a cooling flavour counts with its share
    assert ice_share([tob("a", "peach ice"), tob("b")], (40.0, 60.0)) == 40


def test_what_is_not_entered_is_named_and_not_guessed() -> None:
    mix = [tob("a", base="dark", strength="strong"), tob("b"), tob("c", "")]
    leaf, strength, ice = check_goal(Goal({"dark": 100}, "strong", "none"), mix, (50.0, 30.0, 20.0))
    assert leaf.ok and leaf.got == {"dark": 100} and leaf.unknown == ("b", "c")
    assert strength.ok and strength.got == "strong" and strength.unknown == ("b", "c")
    assert ice.ok is None and ice.unknown == ("c",)
    blank = [tob("a"), tob("b")]
    assert [c.ok for c in check_goal(Goal({"dark": 100}, "light"), blank, (50.0, 50.0))] == [None, None]
    assert leaf_shares(blank, (50.0, 50.0)) == {} and level(blank, (50.0, 50.0)) is None


def test_directions_are_the_words_of_the_moods() -> None:
    for name in DIRECTIONS:
        assert read_mood(name)[0] == [Word(name, name)], name
    assert not {"light", "strong", "fresh"} & set(DIRECTIONS)


async def test_the_answers_are_met(hass, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass)
    by_id = {t.id: t for t in store.tobaccos()}
    for _ in range(15):
        asked, _why = ask_mix(store, Answers(Goal({"virginia": 60, "dark": 40}, "", "none")))
        assert {c.kind: c.ok for c in asked.checks} == {"leaf": True, "ice": True}
        assert not {ids["Pures Eis"], ids["Melone Eis"]} & {t.id for t in asked.mix.tobaccos}
        light, _why = ask_mix(store, Answers(Goal(strength="light")), size=2)
        assert all(by_id[t.id].strength_level != "strong" for t in light.mix.tobaccos)
        cold, _why = ask_mix(store, Answers(Goal(ice="cold"), wanted=("mango",), without=("peach",)))
        assert {c.kind: c.ok for c in cold.checks} == {"ice": True, "wanted": True, "without": True}
    assert not store.recent and not store.mixes  # the command remembers the mix it shows, the search nothing


async def test_a_rare_leaf_is_found(hass, ready) -> None:  # noqa: F811
    """Only two of the tobaccos are dark, one of them strong: they still get into the mix they are asked for."""
    store, ids = await shelf(hass)
    store.set_owned([ids["Himbeere dunkel"]], False)
    for _ in range(40):
        asked, _why = ask_mix(store, Answers(Goal({"virginia": 50, "dark": 50}, "medium"), wanted=("lemon",)))
        assert {c.kind: c.ok for c in asked.checks} == {"leaf": True, "strength": True, "wanted": True}, asked


async def test_the_cards(hass, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass)
    state = cards_state(store)
    assert set(state) == set(CARDS)
    assert {c: x["missing"] for c, x in state.items()} == {
        "proven": "no_ratings",
        "new": "",
        "use_up": "nothing_old",
        "guests": "no_guests",
    }
    assert ask_mix(store, card="proven") == (None, "no_ratings")
    two = [ids["Mango hell"], ids["Traube hell"]]
    store.save_mix(two, rating=5)
    store.add_diary("|".join(sorted(two)), smoked=True)
    store.set_extra(ids["Kirsche dunkel"], opened="2020-01-01")
    for _ in range(10):
        proven, _why = ask_mix(store, card="proven")
        assert set(proven.about) & set(two)
        new, _why = ask_mix(store, card="new")
        assert new.about and not set(new.about) & set(two)
        old, _why = ask_mix(store, card="use_up")
        assert ids["Kirsche dunkel"] in {t.id for t in old.mix.tobaccos} and ids["Kirsche dunkel"] in old.reasons
    # only what was smoked already is on the shelf
    store.set_owned([i for i in ids.values() if i not in two], False)
    assert cards_state(store)["new"]["missing"] == "all_smoked"
    store.set_owned(two[:1], False)
    assert cards_state(store)["new"]["missing"] == "few" and ask_mix(store)[1] == "few"
    assert card_starts(store, "guests", [])[1] == "few"


async def test_guests_blocked_and_not_tolerated_count(hass, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass)
    guest = store.save_guest(None, "Kim", ["raspberry"], ["mango"])
    store.set_opinion(ids["Traube hell"], {"tolerate": 1})
    store.block([ids["Himbeere dunkel"], ids["Kirsche dunkel"]], True)
    for _ in range(15):
        asked, _why = ask_mix(store, card="guests", guests=[guest["id"]], without=["orange"])
        found = {t.id for t in asked.mix.tobaccos}
        assert ids["Himbeere dunkel"] in found and ids["Kirsche dunkel"] not in found
        assert not found & {ids["Mango hell"], ids["Traube hell"], ids["Orange hell"]}


async def test_the_command(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _ids = await shelf(hass)
    client = await hass_ws_client(hass)
    answer = await call(
        client, "ask", leaf={"virginia": 70, "dark": 30}, strength="medium", ice="touch", directions=["fruity"], size=5
    )
    r = answer["result"]
    assert 3 <= len(r["mix"]["ids"]) <= 5 and sum(r["mix"]["shares"]) == pytest.approx(100)
    assert [c["kind"] for c in r["checks"]] == ["leaf", "strength", "ice", "direction"] and r["use_up"] == []
    assert (await call(client, "ask", card="use_up"))["result"] == {"mix": None, "missing": "nothing_old"}
    for bad in (
        {"leaf": {"virginia": 70}},
        {"leaf": {"moon": 100}},
        {"leaf": {"virginia": 40, "dark": 30, "honey": 30}},
        {"ice": "hot"},
        {"directions": ["fresh"]},
        {"card": "magic"},
    ):
        assert not (await call(client, "ask", **bad))["success"], bad
    state = (await call(client, "state"))["result"]
    assert set(state["cards"]) == set(CARDS) and [d["id"] for d in state["directions"]] == list(DIRECTIONS)
    five = (await call(client, "mix_and_match", size=5))["result"]["mix"]
    assert len(five["ids"]) > 2 and not store.mixes
