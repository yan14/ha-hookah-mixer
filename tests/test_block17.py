"""Block B17: hold on to tobaccos, replace one, wishes and guests, and where the score comes from."""

from __future__ import annotations

import random

import pytest

from custom_components.hookah_mixer.engine import (
    TEMPLATES,
    Tobacco,
    clean_wishes,
    fill_template,
    matches,
    mix_and_match,
    mix_score,
    unkept,
)

from .test_block11 import DOMAIN, MI, M, P, Z, call, client, ready, tob  # noqa: F401


def test_fruit_is_a_wish() -> None:
    assert clean_wishes(["fam:fruit", "fruchtig", "Fruity", "fam:nope"]) == ("fam:fruit",)
    assert matches(tob("a", "mango", "mint"), ["fam:fruit"]) == ("mango",)
    assert unkept([tob("a", "mango")], [["fam:fruit"], ["vanilla"]]) == [["vanilla"]]


def test_everything_held_stays_even_if_it_goes_badly_together() -> None:
    keep = [tob("a", "mint"), tob("b", "peppermint")]
    pool = [tob("c", "lemon"), tob("d", "mango"), tob("e", "peach")]
    for seed in range(20):
        mix = mix_and_match(keep[0], [*pool, *keep], keep=keep[1:], size=3, rng=random.Random(seed))
        assert mix is not None and [t.id for t in mix.tobaccos][:2] == ["a", "b"] and len(mix.tobaccos) == 3


def test_a_template_finds_a_seat_for_all_that_is_held() -> None:
    sour = next(t for t in TEMPLATES if t.id == "sour")
    lemon, peach = tob("l", "lemon"), tob("p", "peach")
    mix = fill_template(sour, [tob("m", "mint")], keep=[lemon, peach], rng=random.Random(1))
    assert mix is not None and [t.id for t in mix.tobaccos][:2] == ["p", "l"]
    assert fill_template(sour, [peach], keep=[lemon, tob("o", "lime")]) is None


def test_the_parts_add_up_to_the_score() -> None:
    notes = ["mint", "lemon", "peach", "vanilla", "mango", "coffee", "rose", "peppermint", "cola"]
    rng = random.Random(4)
    for _ in range(400):
        items = [
            Tobacco(id=str(i), brand="X", name=str(i), notes=tuple(rng.sample(notes, rng.randint(1, 2))))
            for i in range(rng.randint(2, 6))
        ]
        score = mix_score(items)
        assert sum(points for _, points in score.parts) == pytest.approx(score.total, abs=0.001)
        assert score.parts[0][0] == "pairs"


async def test_hold_and_lead(client) -> None:  # noqa: F811
    for _ in range(8):
        mix = (await call(client, "mix_and_match", size=3, keep=[M, P]))["result"]["mix"]
        assert mix["ids"][:2] == [M, P]
        mix = (await call(client, "mix_and_match", size=3, keep=[P], lead=False))["result"]["mix"]
        assert P in mix["ids"] and mix["ids"][0] != P and sum(mix["shares"]) == pytest.approx(100)
    assert not (await call(client, "mix_and_match", keep=["nope"]))["success"]


async def test_wishes_and_guests_get_what_they_like(hass, client) -> None:  # noqa: F811
    anna = (await call(client, "guest_save", name="Anna", likes=["lemon"], dislikes=[]))["result"]["guest"]["id"]
    for _ in range(12):
        assert Z in (await call(client, "mix_and_match", size=2, guests=[anna]))["result"]["mix"]["ids"]
        mix = (await call(client, "mix_and_match", size=3, guests=[anna], wanted=["peach"]))["result"]["mix"]
        assert {Z, P} <= set(mix["ids"])
    # nothing on the shelf has it: a mix all the same
    assert (await call(client, "mix_and_match", size=2, wanted=["vanilla"]))["result"]["mix"]
    best = (await call(client, "suggest", selected=[M], wanted=["peach"]))["result"]
    assert best["suggestions"][0]["id"] == P
    done = await hass.services.async_call(
        DOMAIN, "generate_mix", {"size": 2, "wanted": ["Zitrone"]}, blocking=True, return_response=True
    )
    assert Z in [t["id"] for t in done["mix"]["tobaccos"]]


async def test_replace_one(client) -> None:  # noqa: F811
    got = (await call(client, "substitutes", ids=[M, P], missing=P, others=True))["result"]
    all_ = [x["id"] for x in (*got["substitutes"], *got["others"])]
    assert all_ and len(set(all_)) == len(all_) and not {M, P} & set(all_)
    assert "others" not in (await call(client, "substitutes", ids=[M, P], missing=P))["result"]
    out = (await call(client, "substitutes", ids=[M, P], missing=P, others=True, without=["mint"]))["result"]
    assert MI not in [x["id"] for x in (*out["substitutes"], *out["others"])]
