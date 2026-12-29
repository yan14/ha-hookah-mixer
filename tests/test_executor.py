"""The search for a mix runs in the executor, with a copy of the shelf (made-up data)."""

from __future__ import annotations

from collections import Counter
import inspect
import threading

import pytest

from custom_components.hookah_mixer import actions, asking, evening
from custom_components.hookah_mixer.api import mixer, swipe
from custom_components.hookah_mixer.asking import Answers, ask_mix
from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import Tobacco, fewest_unkept, substitutes, suggest, unkept
from custom_components.hookah_mixer.evening import plan_evening
from custom_components.hookah_mixer.mixer_data import mixer_data
from custom_components.hookah_mixer.mixing import make_mix, wishes_for
from custom_components.hookah_mixer.store import HookahStore

from .test_ha import call, ready  # noqa: F401

FLAVOURS = ["peach", "mango", "grape", "orange", "raspberry", "cherry", "lemon", "watermelon", "blueberry", "pineapple"]
WISHES = ["mango", "cherry", "lemon", "grape"]


def tob(i: str, notes: str) -> Tobacco:
    return Tobacco(id=i, name=i, notes=tuple(notes.split()))


@pytest.fixture
def store(hass, ready) -> HookahStore:  # noqa: F811
    """A shelf of 30 tobaccos with one flavour each."""
    found: HookahStore = hass.data[DOMAIN]
    found.set_owned([t.id for t in found.tobaccos() if t.available], False)
    for i in range(30):
        found.save_entry("Nordlicht", f"Sorte {i}", [FLAVOURS[i % 10]], "", None, ["light", "medium", "strong"][i % 3])
    return found


async def test_search_leaves_the_event_loop_alone(hass, hass_ws_client, store, monkeypatch) -> None:
    loop, seen = threading.get_ident(), Counter()
    for where, module in {"asking": asking, "evening": evening, "mixer": mixer, "actions": actions}.items():

        def spy(*args, _name=where, **kwargs):
            seen[_name] += 1
            assert threading.get_ident() != loop, f"{_name}: make_mix runs on the event loop"
            return make_mix(*args, **kwargs)

        monkeypatch.setattr(module, "make_mix", spy)
    for where, module, job in (
        ("suggest", mixer, suggest),
        ("substitutes", mixer, substitutes),
        ("swipe", swipe, suggest),
    ):

        def pure(*args, _name=where, _job=job, **kwargs):
            seen[_name] += 1
            assert threading.get_ident() != loop, f"{_name} runs on the event loop"
            return _job(*args, **kwargs)

        monkeypatch.setattr(module, "suggest" if job is suggest else "substitutes", pure)
    # and nothing of the store is touched from the other thread
    for name, method in inspect.getmembers(HookahStore, inspect.isfunction):
        if name.startswith("__") or isinstance(inspect.getattr_static(HookahStore, name), staticmethod):
            continue

        def guarded(self, *args, _name=name, _method=method, **kwargs):
            assert threading.get_ident() == loop, f"the search uses the store: {_name}"
            return _method(self, *args, **kwargs)

        monkeypatch.setattr(HookahStore, name, guarded)

    client = await hass_ws_client(hass)
    guest = (await call(client, "guest_save", name="Mia", likes=["mango"], dislikes=["peach"]))["result"]["guest"]
    made = (await call(client, "evening", bowls=3, total_g=20, wanted=WISHES))["result"]["bowls"]
    assert len(made) == 3 and seen["evening"]
    plan = [{"ids": b["ids"], "shares": b["shares"]} for b in made]
    assert (await call(client, "evening", bowls=3, total_g=20, at=1, plan=plan, use_up=True))["success"]
    for more in ({}, {"card": "new"}, {"card": "guests", "guests": [guest["id"]]}, {"wanted": WISHES}):
        answer = (await call(client, "ask", **more))["result"]
        assert answer["mix"], more
        assert store.recent[0] == answer["mix"]["ids"]  # remembered afterwards, on the event loop
    for more in ({}, {"wanted": WISHES}, {"template": "auto"}, {"use_up": True}):
        answer = (await call(client, "mix_and_match", **more))["result"]
        assert store.recent[0] == answer["mix"]["ids"], more
    ids = store.recent[0]
    assert (await call(client, "suggest", selected=ids[:2]))["result"]["suggestions"]
    assert (await call(client, "substitutes", ids=ids, missing=ids[0], others=True))["result"]["others"]
    assert (await call(client, "swipe", hits=ids[:1]))["result"]["cards"]
    assert (await call(client, "mix_and_match", start="nobody"))["error"]["code"] == "not_found"
    answer = await hass.services.async_call(
        DOMAIN, "generate_mix", {"wanted": ["mango"], "use_up": True}, blocking=True, return_response=True
    )
    assert store.recent[0] == [t["id"] for t in answer["mix"]["tobaccos"]]
    assert set(seen) == {"asking", "evening", "mixer", "actions", "suggest", "substitutes", "swipe"}


async def test_the_copy_stays_as_it_was(store) -> None:
    mango = next(t for t in store.tobaccos() if t.available and t.notes == ("mango",))
    store.set_opinion(mango.id, {"taste": 5})
    guest = store.save_guest(None, "Mia", ["mango"], [])
    data = mixer_data(store)
    store.set_opinion(mango.id, {"taste": 1})
    store.save_guest(guest["id"], "Mia", ["peach"], ["mango"])
    store.set_owned([t.id for t in store.tobaccos() if t.available], False)
    store.add_recent(["a", "b"])
    assert mixer_data(data) is data
    assert data.opinions[mango.id]["taste"] == 5 and data.guests[0]["likes"] == ["mango"]
    assert sum(t.available for t in data.tobaccos) == 30 and not data.recent
    # the search itself changes nothing
    before = store.user_data()
    assert make_mix(data)[0] and ask_mix(data)[0] and plan_evening(data, 2, 20.0)
    assert store.user_data() == before


def test_how_many_wishes_can_be_kept() -> None:
    shelf = [tob("a", "peach"), tob("b", "mango"), tob("c", "grape"), tob("d", "lemon"), tob("e", "lemon grape")]
    four = [("peach",), ("mango",), ("grape",), ("lemon",)]
    assert fewest_unkept(shelf, four, 3) == 0  # one of them keeps two
    assert fewest_unkept(shelf[:4], four, 3) == 1 and fewest_unkept(shelf[:4], four, 2) == 2
    assert fewest_unkept(shelf[:4], four, 1, [shelf[4]]) == 1  # what stays in the mix counts
    assert fewest_unkept([], four, 3) == 4 and fewest_unkept(shelf, [], 3) == 0
    # very many wishes: the simpler limit is never above what a mix can reach
    many = [(f,) for f in FLAVOURS]
    big = [tob(str(i), " ".join(FLAVOURS[(i * s) % 10] for s in (1, 3, 7))) for i in range(40)]
    best = min(len(unkept((a, b, c), many)) for a in big[:10] for b in big[:10] for c in big[:10])
    assert fewest_unkept(big, many, 3) <= best


async def test_more_wishes_than_places_end_the_search_early(store, monkeypatch) -> None:
    from custom_components.hookah_mixer import mixing

    draws, real = [0], mixing.mix_and_match

    def counted(*args, **kwargs):
        draws[0] += 1
        return real(*args, **kwargs)

    monkeypatch.setattr(mixing, "mix_and_match", counted)
    data = mixer_data(store)
    wishes = wishes_for(data, wanted=WISHES)
    for _ in range(20):
        mix, _used = make_mix(data, wishes=wishes)
        assert len(unkept(mix.tobaccos, wishes.promises)) == 1  # three places: three of the four
    assert draws[0] < 20 * 5  # it was 8 every time
    draws[0] = 0
    asked, _why = ask_mix(data, Answers(wanted=tuple(WISHES)))
    assert sum(1 for c in asked.checks if c.ok) == 3 and draws[0] < 40  # it was 128
