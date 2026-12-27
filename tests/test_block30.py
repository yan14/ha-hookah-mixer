"""Block B30: what a new tobacco would bring, and the year in review (made-up data)."""

from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.hookah_mixer.const import DOMAIN
from custom_components.hookah_mixer.engine import Blocked, Booking, Tobacco, what_if
from custom_components.hookah_mixer.year import build_year

from .test_api import call, ready  # noqa: F401
from .test_block25 import shelf

BERLIN = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 27, 1, tzinfo=UTC)


def tob(name: str, *notes: str, stock: float | None = None) -> Tobacco:
    return Tobacco(id=name, name=name, brand="Nordlicht", notes=notes, stock_g=stock)


SHELF = [
    tob("Mango", "mango"),
    tob("Minze", "mint"),
    tob("Zitrone", "lemon"),
    tob("Traube", "grape"),
    tob("Vanille", "vanilla"),
]


# ---- what if ----
def test_what_if() -> None:
    found = what_if(tob("Erdbeere", "strawberry"), SHELF)
    assert found.partners and 0 < found.new <= len(found.partners) and found.alike == ()
    assert found.mixes and all(mix[0].id == "Erdbeere" and score >= 7 for mix, score in found.mixes)
    scores = [score for _, score in found.mixes]
    assert scores == sorted(scores, reverse=True)
    assert max(sum(p in [t.id for t in mix] for mix, _ in found.mixes) for p in ("Mango", "Minze", "Zitrone")) <= 2


def test_something_like_it_is_there() -> None:
    found = what_if(tob("Mango 2", "mango"), SHELF)
    assert found.alike == ("Mango",) and found.new == 0
    assert "Mango" not in found.partners


def test_nothing_to_go_by() -> None:
    assert what_if(tob("Leer"), SHELF).mixes == () and what_if(tob("Erdbeere", "strawberry"), []).partners == ()


def test_blocked_pairs_stay_out() -> None:
    rule = Blocked(pairs=frozenset({frozenset({"Erdbeere", "Minze"})}))
    found = what_if(tob("Erdbeere", "strawberry"), SHELF, blocked=rule)
    assert "Minze" not in found.partners and all("Minze" not in [t.id for t in m] for m, _ in found.mixes)


async def test_what_if_command(hass, hass_ws_client, ready) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    client = await hass_ws_client(hass)
    new = store.save_entry("Nordlicht", "Neu", ["strawberry"], "")
    store.set_owned([new], False)
    mixes = dict(store.mixes)
    r = (await call(client, "what_if", tobacco_id=new))["result"]
    assert r["shelf"] == len(ids) and r["pairs"] >= r["new"] >= 0
    assert all(
        m["ids"][0] == new and set(m["ids"][1:]) <= set(ids) and abs(sum(m["shares"]) - 100) < 1 for m in r["mixes"]
    )
    assert store.mixes == mixes and new not in [t.id for t in store.tobaccos() if t.available]
    assert (await call(client, "what_if", tobacco_id="unknown"))["success"] is False


# ---- the year ----
def mix(ids, *, diary=(), rating=0, favorite=False, mixed_ts="", name="", suggested=False, total=20.0) -> dict:
    return {
        "ids": list(ids), "shares": [100 / len(ids)] * len(ids), "total_g": total, "rating": rating, "favorite": favorite,
        "name": name, "mixed_ts": mixed_ts, "suggested": suggested, "diary": [{"ts": ts, "result": "good"} for ts in diary],
    }  # fmt: skip


def year(y, mixes, *, bookings=(), packs=None, opinions=None, now=NOW, infos=None):
    return build_year(
        y, mixes=mixes, tobaccos=SHELF, bookings=bookings, tobacco_of={(t.name, t.brand): t.id for t in SHELF},
        packs=packs or {}, infos=infos or {}, opinions=opinions or {}, zone=BERLIN, now=now, usual_g=200, bowl_g=20,
    )  # fmt: skip


def test_year_from_the_diary() -> None:
    mixes = {
        "a": mix(["Mango", "Minze"], diary=[f"2026-0{m}-10T18:00:00+00:00" for m in (3, 4, 5)], rating=5, name="Abend"),
        "b": mix(["Zitrone", "Traube"], diary=["2025-06-01T18:00:00+00:00", *[f"2026-07-0{d}T18:00:00+00:00" for d in range(1, 5)]], rating=2),
        "c": mix(["Vanille", "Minze"], suggested=True, mixed_ts="2026-08-01T18:00:00+00:00", rating=5),
    }  # fmt: skip
    r = year(None, mixes, packs={"Mango": {"price": 20, "pack_g": 200}})
    assert (r["year"], r["years"], r["sessions"], r["few"], r["running"]) == (2026, [2026, 2025], 7, False, True)
    assert r["favorite"]["name"] == "Abend" and r["favorite"]["times"] == 3
    assert [m["key"] for m in r["often"]] == ["b", "a"]
    assert r["months"][2:7] == [1, 1, 1, 0, 4]
    assert (
        r["estimated"] and r["tobaccos"][0]["grams"] == 40 and r["total"] == {"grams": 140, "cost": 3.0, "partly": True}
    )
    # Zitrone and Traube are known since 2025, Vanille was never smoked
    assert [d["id"] for d in r["discoveries"]] == ["Mango", "Minze"] and not r["first_year"]
    assert r["diary_total"] == 7 and r["diary"][0]["ts"] > r["diary"][-1]["ts"]
    old = year(2025, mixes)
    assert old["few"] and old["favorite"] is None and old["first_year"] and not old["running"]


def test_year_with_larder() -> None:
    def book(day, product, grams, name="Abend", outcome="taken"):
        return Booking(datetime.fromisoformat(f"{day}:00+00:00"), product, "Nordlicht", outcome, 0, grams, name)

    bookings = [
        book("2026-05-01T18:00", "Mango", 15), book("2026-05-01T18:01", "Minze", 5),
        book("2026-06-01T18:00", "Mango", 15), book("2026-06-01T18:01", "Minze", 5),
        book("2026-06-02T18:00", "Traube", 99, "", "thrown"),
        # New Year's Eve in Berlin is still the old year in UTC
        book("2025-12-31T23:30", "Zitrone", 7, ""),
    ]  # fmt: skip
    mixes = {"a": mix(["Mango", "Minze"], diary=["2026-05-01T18:00:00+00:00"], favorite=True, name="Abend")}
    r = year(
        2026, mixes, bookings=bookings, packs={i: {"price": 10, "pack_g": 100} for i in ("Mango", "Minze", "Zitrone")}
    )
    assert r["sessions"] == 2 and r["favorite"]["times"] == 2 and not r["estimated"]
    assert r["total"] == {"grams": 47.0, "cost": 4.7, "partly": False}
    assert [t["id"] for t in r["tobaccos"]] == ["Mango", "Minze", "Zitrone"]
    assert r["years"] == [2026]


def test_last_time_without_a_diary_and_opinions() -> None:
    mixes = {"a": mix(["Mango", "Minze"], mixed_ts="2026-02-01T18:00:00+00:00", rating=4)}
    r = year(2026, mixes, opinions={"Minze": {"taste": 2}})
    assert r["sessions"] == 1 and [d["id"] for d in r["discoveries"]] == ["Mango"]


def test_january_shows_the_last_year() -> None:
    mixes = {"a": mix(["Mango", "Minze"], diary=[f"2026-0{m}-10T18:00:00+00:00" for m in range(1, 7)])}
    january = datetime(2027, 1, 3, tzinfo=UTC)
    assert year(None, mixes, now=january)["year"] == 2026
    assert year(2027, mixes, now=january)["sessions"] == 0


async def test_year_command(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    r = (await call(client, "year"))["result"]
    assert r["sessions"] == 0 and r["favorite"] is None and r["diary"] == [] and not r["first_year"]
    store = hass.data[DOMAIN]
    assert "guests" not in r and isinstance(store.mixes, dict)
    assert (await call(client, "year", year=1))["success"] is False


@pytest.mark.parametrize("word", ["guests", "likes", "tolerate", "note"])
async def test_no_private_fields(hass, hass_ws_client, ready, word) -> None:  # noqa: F811
    store, ids = await shelf(hass, ready)
    store.save_guest(None, "Testgast", ["mango"], [])
    store.save_mix(ids[:2], mixed=True, rating=5, note="secret")
    client = await hass_ws_client(hass)
    r = (await call(client, "year"))["result"]
    assert r["sessions"] == 1 and word not in r["favorite"] and "secret" not in str(r) and "Testgast" not in str(r)
