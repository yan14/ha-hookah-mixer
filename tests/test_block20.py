"""Block B20: what the second user test found."""

from __future__ import annotations

from custom_components.hookah_mixer.engine import Tobacco, label_of, pair_score
from custom_components.hookah_mixer.share import share_text

from .test_block11 import M, P, call, client, ready  # noqa: F401

KEY = "|".join(sorted([M, P]))


async def _mixes(client) -> dict:  # noqa: F811
    return {m["key"]: m for m in (await call(client, "mixes"))["result"]["mixes"]}


async def test_a_suggestion_never_changes_a_saved_mix(client) -> None:  # noqa: F811
    await call(client, "mix_save", ids=[M, P], shares=[70, 30], total_g=20, name="Mine", rating=3)
    before = (await _mixes(client))[KEY]
    await call(client, "mix_save", ids=[P, M], shares=[55, 45], total_g=24, suggested=True)
    assert (await _mixes(client))[KEY] == before


async def test_a_shared_mix_goes_next_to_the_own_one(client) -> None:  # noqa: F811
    state = (await call(client, "state"))["result"]["tobaccos"]
    names = {t["id"]: (t["brand"], t["name"]) for t in state}
    await call(client, "mix_save", ids=[M, P], shares=[70, 30], total_g=20, name="Mine", note="mine")
    before = (await _mixes(client))[KEY]
    same = share_text([(*names[M], 70.0), (*names[P], 30.0)], "Friend", "", 20)
    assert (await call(client, "mix_import", text=same))["result"]["kept"] == "same"
    other = share_text([(*names[M], 40.0), (*names[P], 60.0)], "Friend", "hers", 20)
    got = (await call(client, "mix_import", text=other))["result"]
    assert (
        got["kept"] == "beside"
        and got["mix"]["key"] != KEY
        and (got["mix"]["name"], got["mix"]["note"]) == ("Friend", "hers")
    )
    after = await _mixes(client)
    assert after[KEY] == before and len(after) == 2


async def test_a_shelf_file_fills_missing_flavours_only(client) -> None:  # noqa: F811
    await call(client, "save", brand="Test", name="Empty", on_shelf=False, notes=[], base="", strength="", origin="")
    await call(
        client, "save", brand="Test", name="Known", on_shelf=False, notes=["mint"], base="", strength="", origin=""
    )
    items = [{"brand": "Test", "name": n, "aromas": ["coconut"], "on_stock": "yes"} for n in ("Empty", "Known")]
    plan = (await call(client, "shelf_import", items=items))["result"]
    await call(client, "shelf_import", items=items, apply=[e["key"] for e in plan["put"]])
    notes = {t["name"]: (t["notes"], t["owned"]) for t in (await call(client, "state"))["result"]["tobaccos"]}
    assert notes["Empty"] == (["coconut"], True) and notes["Known"] == (["mint"], True)


def test_cooling_lifts_only_fruit() -> None:
    ice = Tobacco(id="i", brand="X", name="i", notes=("ice",))
    codes = {
        note: [r.code for r in pair_score(ice, Tobacco(id="o", brand="X", name="o", notes=(note,))).reasons]
        for note in ("melon", "vanilla")
    }
    assert "cooling_lift" in codes["melon"] and "cooling_lift" not in codes["vanilla"]
    assert label_of("ice_tea") == "Iced tea"
