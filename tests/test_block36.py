"""Block B36: swiping through the shelf (#118, made-up data)."""

from __future__ import annotations

from custom_components.hookah_mixer.engine import mix_score

from .test_block35 import shelf
from .test_ha import call, ready  # noqa: F401


async def test_cards(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass)
    client = await hass_ws_client(hass)

    async def swipe(**msg):
        return (await call(client, "swipe", **msg))["result"]

    first = await swipe()
    assert {c["id"] for c in first["cards"]} == set(ids.values()) and first["shelf"] == len(ids)
    assert first["mix"] is None and first["passed_fit"] == 0 and all(c["score"] is None for c in first["cards"])

    mango, grape = ids["Mango hell"], ids["Traube hell"]
    by_id = {t.id: t for t in store.tobaccos()}
    one = await swipe(hits=[mango])
    scores = [c["score"] for c in one["cards"]]
    assert scores and mango not in {c["id"] for c in one["cards"]}
    assert all(mix_score([by_id[mango], by_id[c["id"]]]).total == c["score"] for c in one["cards"])
    assert scores == sorted(scores, reverse=True)

    # what was swiped away does not come back, but is counted when it would fit
    away = one["cards"][0]["id"]
    less = await swipe(hits=[mango], passed=[away, "gone"])
    assert away not in {c["id"] for c in less["cards"]} and less["passed_fit"] == 1

    two = await swipe(hits=[mango, grape])
    assert sum(two["mix"]["shares"]) == 100 and two["mix"]["score"] > 0
    full = await swipe(hits=list(ids.values())[:6])
    assert full["cards"] == [] and full["mix"]
    assert not store.mixes and not store.recent and not store.opinions  # swiping leaves nothing behind
    assert not (await call(client, "swipe", hits=["nope"]))["success"]


async def test_what_must_not_be_in_a_mix_is_no_card(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass)
    client = await hass_ws_client(hass)
    guest = store.save_guest(None, "Kim", [], ["cherry"])
    store.set_avoid(["lemon"])
    store.set_opinion(ids["Traube hell"], {"tolerate": 1})
    store.block([ids["Mango hell"], ids["Pfirsich hell"]], True)
    cards = (await call(client, "swipe", hits=[ids["Mango hell"]], guests=[guest["id"]], without=["orange"]))["result"]
    found = {c["id"] for c in cards["cards"]}
    out = ("Kirsche dunkel", "Zitrone dunkel", "Traube hell", "Orange hell", "Pfirsich hell")
    assert found and not found & {ids[n] for n in out}
