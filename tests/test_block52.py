"""Block B52: guests taste blind and guess the flavours (#139). Made-up data."""

from __future__ import annotations

import json
import random

import pytest

from custom_components.hookah_mixer import backup
from custom_components.hookah_mixer.engine.guess import ALIKE, MAX_OPTIONS, MAX_RIGHT, VAGUE, _alike, others, tasting
from custom_components.hookah_mixer.engine.model import Tobacco
from custom_components.hookah_mixer.engine.taxonomy import NOTES
from custom_components.hookah_mixer.store import HookahStore

from .test_block39 import ok
from .test_block51 import entry, session
from .test_ha import call, ready  # noqa: F401


def tobacco(name: str, *notes: str) -> Tobacco:
    return Tobacco(id=name, name=name, notes=notes)


def test_the_right_ones_among_fair_others() -> None:
    mix = [tobacco("A", "mango", "peach"), tobacco("B", "mint"), tobacco("C", "lemon", "mango")]
    for seed in range(200):
        got = tasting(mix, [50, 20, 30], random.Random(seed))
        assert got and set(got["right"]) == {"mango", "peach", "mint", "lemon"}
        assert got["right"][0] == "mango" and len(got["options"]) == len(set(got["options"])) == MAX_OPTIONS
        wrong = set(got["options"]) - set(got["right"])
        assert not any(_alike(w, r) for w in wrong for r in got["right"]), wrong
        assert not wrong & {"lime", "nectarine", "spearmint", "ice"} and not wrong & VAGUE
        assert got["options"] == sorted(got["options"])  # the order tells nothing


def test_a_weak_flavour_is_never_wrong() -> None:
    many = [
        tobacco("A", "mango", "peach", "cherry", "lemon"),
        tobacco("B", "cola", "banana", "coconut", "strawberry"),
    ]
    for seed in range(100):
        got = tasting(many, [60, 40], random.Random(seed))
        assert got and len(got["right"]) == MAX_RIGHT
        hidden = {n for t in many for n in t.notes} - set(got["right"])
        assert hidden and not hidden & set(got["options"])


def test_any_two_flavours_leave_enough_others() -> None:
    notes = [n for n in NOTES if n not in VAGUE]
    for i, a in enumerate(notes):
        b = notes[(i * 7 + 3) % len(notes)]
        if a != b:
            assert len(others([a, b], 10, random.Random(i))) == 10


@pytest.mark.parametrize(
    "mix", [[("mango",), ()], [("mango",), ("mango",)], [("mango", "mint"), ("fruit_mix",)], [("x",), ("mint",)]]
)
def test_too_few_flavours(mix) -> None:
    assert tasting([tobacco(str(i), *n) for i, n in enumerate(mix)], [50, 50], random.Random(1)) is None


def test_the_tables_name_known_flavours() -> None:
    assert VAGUE <= set(NOTES) and all(group <= set(NOTES) for group in ALIKE)


async def test_start_says_nothing_about_the_mix(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, _key, _ts, ids = await session(hass, ready)
    client = await hass_ws_client(hass)
    before = json.dumps(store.mixes)
    got = await ok(client, "guess_start", ids=ids[:2], shares=[60, 40])
    assert set(got) <= {"right", "options", "unknown"}
    assert json.dumps(store.mixes) == before
    assert not (await call(client, "guess_start", ids=["x", ids[0]], shares=[60, 40]))["success"]
    assert not (await call(client, "guess_start", ids=ids[:2], shares=[60, 30, 10]))["success"]


async def test_keep_delete_and_backup(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, key, ts, _ = await session(hass, ready)
    client = await hass_ws_client(hass)
    result = {"rounds": 3, "found": {"mint": 2, "lemon": 3}}
    await ok(client, "guess_keep", key=key, ts=ts, guessed=result)
    assert entry(store, key)["guessed"] == result and not store._unwritten(entry(store, key))
    store.edit_diary(key, ts, result="later", stars=4)
    assert entry(store, key)["guessed"] == result
    file = json.loads(json.dumps(backup.export(store, "1.38.0")))
    assert (await ok(client, "guess_keep", key=key, ts=ts, guessed=None))["before"] == result
    assert entry(store, key)["guessed"] is None
    store.restore(backup.read(file))
    assert entry(store, key)["guessed"] == result
    assert not (await call(client, "guess_keep", key=key, ts="x", guessed=None))["success"]
    shared = json.dumps([dict(s.attributes) for s in hass.states.async_all()], default=str)
    assert "guessed" not in shared


async def test_only_for_administrators(hass, hass_ws_client, ready, hass_read_only_access_token) -> None:  # noqa: F811
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for kind, more in (
        ("guess_start", {"ids": ["a", "b"], "shares": [1, 1]}),
        ("guess_keep", {"key": "a", "ts": "b", "guessed": None}),
    ):
        assert (await call(client, kind, **more))["error"]["code"] == "unauthorized"


@pytest.mark.parametrize("raw", [None, 3, {}, {"rounds": 0}, {"rounds": True}, {"rounds": "3"}, {"rounds": 500}])
def test_broken_results(raw) -> None:
    assert HookahStore._clean_guessed(raw) is None
    good = {"rounds": 2, "found": {"mint": 2, "lemon": 5, "Anna": 1, "lime": True}}
    assert HookahStore._clean_guessed(good) == {"rounds": 2, "found": {"mint": 2}}
    assert HookahStore._clean_guessed({"rounds": 2, "found": [1]}) == {"rounds": 2, "found": {}}
