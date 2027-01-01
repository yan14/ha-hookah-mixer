"""Block B53: two mixes side by side (#140). Made-up data."""

from __future__ import annotations

import pytest

from custom_components.hookah_mixer.engine.ask import level, level_word
from custom_components.hookah_mixer.engine.compare import describe, weighted_notes
from custom_components.hookah_mixer.engine.mix import mix_score
from custom_components.hookah_mixer.engine.model import Tobacco

from .test_block25 import shelf
from .test_block39 import ok
from .test_ha import call, ready  # noqa: F401


def tobacco(name: str, *notes: str, **more) -> Tobacco:
    return Tobacco(id=name, name=name, notes=notes, **more)


def test_it_says_what_the_mixer_says() -> None:
    mix = [tobacco("a", "mango"), tobacco("b", "mint", strength_level="light", base="virginia")]
    got = describe(mix, [70, 30])
    result = mix_score(mix)
    assert got["score"] == result.total
    assert [(p["code"], p["points"]) for p in got["parts"]] == list(result.parts)
    assert got["strength"] == level_word(level(mix, [70, 30])) == "light"
    assert got["strength_part"] and got["leaf_part"] and got["leaf"] == {"virginia": 100}


def test_unknown_stays_unknown() -> None:
    got = describe([tobacco("a", "mango"), tobacco("b")], [50, 50])
    assert (got["strength"], got["strength_part"], got["leaf"], got["balance"]) == ("", False, {}, None)
    assert got["no_notes"] == ["b"] and got["notes"] == ["mango"]


def test_the_shares_decide_balance_and_order() -> None:
    mix = [tobacco("a", "caramel", "vanilla"), tobacco("b", "lemon")]
    assert describe(mix, [97, 3])["balance"] == "too_sweet"
    assert describe(mix, [3, 97])["balance"] == "too_sharp"
    assert weighted_notes(mix, [80, 20]) == ["caramel", "vanilla", "lemon"]
    assert weighted_notes(mix, [20, 80])[0] == "lemon"


@pytest.mark.parametrize(
    ("value", "word"), [(None, ""), (0, "light"), (0.66, "light"), (0.67, "medium"), (1.33, "medium"), (1.34, "strong")]
)
def test_words_for_the_strength(value, word) -> None:
    assert level_word(value) == word


async def test_command(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)
    before = str(store.mixes)
    mixes = [{"ids": ids[:2], "shares": [70, 30]}, {"ids": ids[1:4]}]
    one, two = (await ok(client, "compare", mixes=mixes))["mixes"]
    assert one["shares"] == [70, 30] and abs(sum(two["shares"]) - 100) < 0.2  # without shares the usual ones
    assert str(store.mixes) == before  # looking saves nothing
    for bad in (
        [mixes[0]],
        [*mixes, mixes[0]],
        [mixes[0], {"ids": ["x", ids[0]]}],
        [mixes[0], {"ids": ids[:2], "shares": [1, 2, 3]}],
        [mixes[0], {"ids": ids[:2], "shares": [0, 0]}],
        [mixes[0], {"ids": ids[:1]}],
    ):
        assert not (await call(client, "compare", mixes=bad))["success"], bad


async def test_only_for_administrators(hass, hass_ws_client, ready, hass_read_only_access_token) -> None:  # noqa: F811
    client = await hass_ws_client(hass, hass_read_only_access_token)
    answer = await call(client, "compare", mixes=[{"ids": ["a", "b"]}, {"ids": ["c", "d"]}])
    assert answer["error"]["code"] == "unauthorized"
