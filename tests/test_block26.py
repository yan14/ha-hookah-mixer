"""Block B26: classic flavour pairs (#93) and mixing by mood (#94)."""

from __future__ import annotations

import random

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import (
    CLASSIC_NOTES,
    CLASSICS,
    NOTES as FLAVOURS,
    Tobacco,
    mix_from_template,
    read_mood,
    suits,
)
from custom_components.hookah_mixer.engine.mood import _WORDS, MOODS
from custom_components.hookah_mixer.engine.wishes import matches
from custom_components.hookah_mixer.mixing import make_mix, wishes_for

from .test_api import call, ready  # noqa: F401
from .test_block25 import shelf


def said(text: str) -> list[str]:
    return [("-" if w.no else "") + (w.mood or w.note) for w in read_mood(text)[0]]


@pytest.mark.parametrize(
    ("text", "words", "unknown"),
    [
        ("frisch mit Mango", ["fresh", "mango"], []),
        ("fresh with mango", ["fresh", "mango"], []),
        ("Was Frisches für nach dem Essen, nicht zu süß", ["fresh", "-sweet"], []),
        ("Dessert ohne Nuss", ["dessert", "-nut"], []),
        ("ohne Minze und Anis, fruchtig", ["-mint", "-anise", "fruity"], []),
        ("ohne Minze süß", ["-mint", "sweet"], []),
        ("grüner Apfel und Minze", ["green_apple", "mint"], []),
        ("grünen Tee", ["green_tea"], []),
        ("saures", ["sour"], []),
        ("leichter Sommermix", ["light", "summer"], []),
        ("something light and summery, please", ["light", "summer"], []),
        ("not too strong but creamy", ["-strong", "creamy"], []),
        ("frisch Blubb", ["fresh"], ["Blubb"]),
        ("Mango mango MANGO", ["mango"], []),
        ("", [], []),
        ("!?, 123", [], []),
    ],
)
def test_words(text: str, words: list[str], unknown: list[str]) -> None:
    assert (said(text), read_mood(text)[1]) == (words, unknown)


def test_every_word_of_the_lists_works() -> None:
    assert set(_WORDS) == set(MOODS)
    for mood, words in _WORDS.items():
        for word in words.split():
            assert said(word) == [mood], word
            assert said(word.upper()) == [mood], word


def test_a_long_text_is_no_problem() -> None:
    words, unknown = read_mood("frisch blubb " * 1000 + "x" * 5000)
    assert len(words) <= 12 and len(unknown) <= 12


def test_does_a_mix_suit() -> None:
    mango = Tobacco(id="a", name="a", notes=("mango",), strength_level="light")
    mint = Tobacco(id="b", name="b", notes=("mint",))
    nut = Tobacco(id="c", name="c", notes=("nougat", "vanilla"), strength_level="strong")

    def like(text: str, *mix: Tobacco) -> bool:
        return all(suits(w, mix) for w in read_mood(text)[0])

    assert like("frisch mit Mango", mango, mint) and not like("ohne Minze", mango, mint)
    assert like("dessert", nut, mint) and like("sweet", nut, mango) and like("nicht frisch", nut, mango)
    assert like("leicht", mango, mint) and not like("leicht", mango, nut) and like("nicht leicht", mango, nut)
    assert not like("leicht", mint)  # nothing known is not light


# ---- classics ----
def test_the_classics_are_flavours_and_can_be_filled() -> None:
    shop = [Tobacco(id=n, name=n, notes=(n,), stock_g=50) for n in FLAVOURS]
    mixed = Tobacco(id="both", name="both", notes=("grape", "peach", "cherry"), stock_g=50)
    assert len({t.id for t in CLASSICS}) == len(CLASSICS) == len(CLASSIC_NOTES)
    for template in CLASSICS:
        wanted = CLASSIC_NOTES[template.id]
        assert set(wanted) <= set(FLAVOURS)
        for seed in range(5):
            found = mix_from_template(template.id, [*shop, mixed], own=CLASSICS, rng=random.Random(seed), min_score=6)
            assert found is not None, template.id
            tobaccos = found[1].tobaccos
            assert len(tobaccos) == len(wanted)
            assert all(any(matches(t, [n]) for t in tobaccos) for n in wanted), (template.id, tobaccos)


async def test_in_home_assistant(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)
    by_id = {t.id: t for t in store.tobaccos()}

    async def notes(**extra) -> tuple[set[str], dict]:
        answer = await call(client, "mix_and_match", **extra)
        assert answer["success"], answer
        result = answer["result"]
        return {n for i in (result["mix"] or {"ids": []})["ids"] for n in by_id[i].notes}, result

    state = (await call(client, "state"))["result"]
    assert {"id": "classic-grape-mint", "notes": ["grape", "mint"]} in state["classics"]
    assert not any(t["id"].startswith("classic-") for t in state["templates"])
    found, result = await notes(template="classic-grape-mint")
    assert found == {"grape", "mint"} and result["template"] == "classic-grape-mint"
    assert (await notes(template="classic-cola-lemon"))[1]["mix"] is None  # no cola on the shelf
    assert (await notes(template="classic-grape-mint", without=["mint"]))[1]["mix"] is None
    assert not (await call(client, "mix_and_match", template="classic-nope"))["success"]
    for _ in range(20):
        assert not (await notes(template="auto"))[1]["template"].startswith("classic-")

    # moods: what is wished for is in it, what is not wanted never
    for _ in range(15):
        assert {"mint", "mango"} <= (await notes(mood="frisch mit Mango"))[0]
        assert not {"mint", "vanilla"} & (await notes(mood="fruchtig, ohne Minze und Vanille"))[0]
    fits = (await call(client, "suggest", selected=[_ids[0]], mood="ohne Minze", limit=50))["result"]["suggestions"]
    assert fits and _ids[2] not in [s["id"] for s in fits]


async def test_light_means_nothing_strong(hass, ready) -> None:  # noqa: F811
    store, _ids = await shelf(hass, ready)
    strong = store.save_entry("Nordlicht", "Wucht", ["grape"], "dark", strength="strong")
    light = store.save_entry("Nordlicht", "Feder", ["peach"], "virginia", strength="light")
    hits = 0
    for _ in range(40):
        mix, _used = make_mix(store, wishes=wishes_for(store, mood="leicht"), min_score=1)
        found = {t.id for t in mix.tobaccos}
        assert strong not in found
        hits += light in found
    assert hits > 10


async def test_saved_mixes_are_found(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)
    store.save_mix([ids[0], ids[2]], shares=[80, 20])  # mango, mint
    store.save_mix([ids[0], ids[4]], shares=[60, 40])  # mango, vanilla
    fresh, creamy = ("|".join(sorted((ids[0], ids[i]))) for i in (2, 4))
    answer = (await call(client, "mood", text="Mango, nicht frisch, Abend", find=True))["result"]
    assert [(w["note"] or w["mood"], w["no"], w["keys"]) for w in answer["words"]] == [
        ("mango", False, [fresh, creamy]),
        ("fresh", True, [creamy]),
    ]
    assert answer["unknown"] == []
    assert "keys" not in (await call(client, "mood", text="frisch"))["result"]["words"][0]
    assert not (await call(client, "mood", text="x" * 201))["success"]
    assert hass.data[DOMAIN].mixes.keys() == {fresh, creamy}
