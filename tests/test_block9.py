"""Block B9: minimum stock, how long it lasts, prices, real consumption, export (made-up data)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from custom_components.hookah_mixer.engine import (
    LarderInfo,
    in_places,
    lasts_days,
    parse_history,
    parse_stock,
    plan_import,
    summarize_history,
)
from custom_components.hookah_mixer.engine.consumption import price_on
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .test_ha import LOW, FakeLarder, call, pack, product, ready  # noqa: F401
from .test_larder_716 import FEATURES, NANA, SMASH, Larder716

NOW = datetime(2026, 12, 22, 16, tzinfo=UTC)


def entry(product_, grams, when, **extra):
    return {
        "ts": when.isoformat(),
        "product": product_,
        "brand": extra.pop("brand", "Aino"),
        "outcome": extra.pop("outcome", "eaten"),
        "packs": extra.pop("packs", 0),
        "grams": grams,
        "area_id": "cellar",
        **extra,
    }


class Larder9(Larder716):
    """With the history of what was taken out."""

    def __init__(self, hass, products, entries) -> None:
        super().__init__(hass, products)
        self.entries, self.asked, self.broken = entries, 0, False
        hass.services.async_register("larder", "get_history", self.history, supports_response=SupportsResponse.ONLY)

    async def history(self, call_):
        self.asked += 1
        if self.broken:
            raise HomeAssistantError("no")
        return {"features": FEATURES, "entries": self.entries[: call_.data["limit"]]}


def stock9(**info):
    smash = product("Aino", "Smash", 100.0, pack("smash", grams=100, pack_grams=200, price=20.0))
    nana = product("Nameless", "Black Nana", 8.0, pack("nana", grams=8))
    return [{**smash, **info}, nana]


# ---- engine ----
def test_product_info_is_read_and_optional() -> None:
    raw = {
        **product("A", "x", 5.0, pack("a")),
        "min": 2,
        "min_amount": 50,
        "low": True,
        "usage": {"per_week": 1.5, "lasts_days": 12},
        "pack_grams": 200,
        "store_prices": [{"store": "B", "price": 22}, {"store": "A", "price": 19.9, "day": "2026-12-01"}, {"price": 1}],
        "price_history": [{"day": "2026-12-01", "price": 19.9}, {"day": "2026-01-01", "price": 17}, {"price": "x"}],
    }
    full, old, odd = parse_stock(
        {
            "products": [
                raw,
                product("A", "y", 5.0),
                {**product("A", "z", 5.0), "min": None, "usage": None, "store_prices": "x", "low": 1},
            ]
        }
    )
    info = full.info
    assert (info.min_packs, info.min_amount, info.low, info.lasts_days, info.pack_g) == (2, 50, True, 12, 200)
    assert [(p.store, p.price) for p in info.store_prices] == [("A", 19.9), ("B", 22)]
    assert [p.price for p in info.price_history] == [17, 19.9]
    assert old.info == odd.info == LarderInfo()


def test_price_of_the_day() -> None:
    info = parse_stock(
        {
            "products": [
                {
                    **product("A", "x", 5.0),
                    "price_history": [{"day": "2026-03-01", "price": 17}, {"day": "2026-06-01", "price": 20}],
                }
            ]
        }
    )[0].info
    assert price_on(date(2026, 4, 1), info, 25) == 17
    assert price_on(date(2026, 6, 1), info, 25) == 20
    assert price_on(date(2026, 1, 1), info, 25) == 25  # nothing known from then
    assert price_on(date(2026, 1, 1), None, None) is None


def test_lasts_needs_some_history() -> None:
    def took(*days, **extra):
        return parse_history({"entries": [entry("Smash", 10, NOW - timedelta(days=d), **extra) for d in days]})

    assert lasts_days(took(1), 100, None, NOW) is None  # one evening says nothing
    assert lasts_days(took(1, 1), 100, None, NOW) is None
    assert lasts_days(took(1, 3), 100, None, NOW) == 70  # 20 g in at least 14 days
    assert lasts_days(took(1, 40), 100, None, NOW) == 205  # 20 g in 41 days
    assert lasts_days(took(1, 3, outcome="thrown"), 100, None, NOW) is None
    assert lasts_days(took(100, 120), 100, None, NOW) is None  # too long ago
    assert lasts_days(took(1, 3), None, None, NOW) is None


def test_history_adds_up() -> None:
    raw = [
        entry("Smash", 12, NOW, note="Mix: Evening"),
        entry("Black Nana", 8, NOW + timedelta(seconds=2), brand="Nameless", note="Mix: Evening"),
        entry("Smash", 10, NOW - timedelta(days=2), note="Mix: Evening"),
        entry("Smash", 30, NOW - timedelta(days=65)),
        entry("Smash", None, NOW - timedelta(days=66), packs=1),  # a whole pack without a weight
        entry("Other", None, NOW - timedelta(days=3), packs=1),
        entry("Smash", 50, NOW, outcome="thrown"),
        {"ts": "never", "product": "Smash"},
        "nonsense",
    ]
    bookings = parse_history({"entries": raw})
    assert len(bookings) == 7
    packs = {"s": {"price": 20.0, "pack_g": 200.0}, "n": {}}
    tobacco_of = {("Smash", "Aino"): "s", ("Black Nana", "Nameless"): "n"}
    result = summarize_history(bookings, tobacco_of, packs, {}, UTC)
    assert result["total"] == {"grams": 260.0, "cost": 25.2, "partly": True}
    assert result["thrown_g"] == 50 and result["without_grams"] == 1
    assert [(m["month"], m["grams"]) for m in result["months"]] == [("2026-10", 230.0), ("2026-11", 0), ("2026-12", 30)]
    assert result["months"][1]["cost"] is None
    assert [(t["id"], t["grams"], t["cost"]) for t in result["tobaccos"]] == [("s", 252.0, 25.2), ("n", 8.0, None)]
    (mix,) = result["mixes"]
    assert (mix["name"], mix["count"], mix["grams"]) == ("Evening", 2, 30.0)  # two evenings, not three bookings
    assert result["assumed"] is False
    guessed = summarize_history(bookings, tobacco_of, {"s": {"price": 20.0}, "n": {}}, {}, UTC, usual_g=200)
    assert guessed["assumed"] is True and guessed["total"]["cost"]
    recent = summarize_history(bookings, tobacco_of, packs, {}, UTC, cutoff=NOW - timedelta(days=30))
    assert recent["total"]["grams"] == 30 and recent["thrown_g"] == 50


def test_months_are_at_most_twelve() -> None:
    raw = [entry("Smash", 5, NOW), entry("Smash", 5, NOW - timedelta(days=700))]
    months = summarize_history(parse_history({"entries": raw}), {}, {}, {}, UTC)["months"]
    assert [months[0]["month"], months[-1]["month"], len(months)] == ["2026-01", "2026-12", 12]


def test_only_the_chosen_places() -> None:
    raw = [
        entry("Smash", 1, NOW, compartment="Shelf 1"),
        entry("Smash", 2, NOW, compartment="Shelf 2"),
        {**entry("Smash", 4, NOW), "area_id": "trip"},
    ]
    bookings = parse_history({"entries": raw})

    def grams(*places):
        return sum(b.grams for b in in_places(bookings, places))

    assert (grams(), grams("cellar"), grams("cellar|Shelf 2"), grams("trip")) == (7, 3, 2, 4)


# ---- in Home Assistant ----
async def test_low_uses_the_minimum_of_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)

    async def low(**info) -> list[str]:
        FakeLarder(hass, stock9(**info))
        await call(client, "set_source", use_larder=True)
        state = (await call(client, "state"))["result"]
        await hass.async_block_till_done()
        assert hass.states.get(LOW).state == str(sum(t["low"] for t in state["tobaccos"]))
        return [t["id"] for t in state["tobaccos"] if t["low"]]

    await call(client, "set_source", low_g=20)
    assert await low() == [NANA]  # the threshold here
    assert await low(min_amount=150, low=True) == [SMASH, NANA]
    assert await low(min=3, low=True) == [SMASH, NANA]
    assert await low(min_amount=50, low=False) == [NANA]
    await call(client, "set_source", low_g=150)
    assert await low(min_amount=50, low=False) == [NANA]  # the own minimum of Smash wins
    assert await low(min=1, low=False) == [SMASH, NANA]  # a minimum in packs does not see a nearly empty pack


async def test_state_and_stats_with_history(hass, hass_ws_client, ready) -> None:  # noqa: F811
    now = dt_util.utcnow()
    entries = [
        entry("Smash", 10, now - timedelta(days=1), note="Mix: Evening"),
        entry("Smash", 10, now - timedelta(days=3)),
        entry("Smash", 10, now - timedelta(days=200)),
    ]
    prices = [{"store": "Shop", "price": 19.0, "day": "2026-12-01"}]
    larder = Larder9(hass, stock9(store_prices=prices, usage={"lasts_days": 3}), entries)
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    by_id = {t["id"]: t for t in state["tobaccos"]}
    assert by_id[SMASH]["lasts_days"] == 70  # from the grams, not the packs Larder counts
    assert by_id[NANA]["lasts_days"] is None
    assert state["products"][SMASH]["stores"] == [{"store": "Shop", "price": 19.0, "day": "2026-12-01"}]
    asked = larder.asked
    await call(client, "state")
    assert larder.asked == asked  # nothing changed: not read again
    real = (await call(client, "stats", range="30d"))["result"]["real"]
    assert real["total"] == {"grams": 20.0, "cost": 2.0, "partly": False} and real["mixes"][0]["name"] == "Evening"
    assert (await call(client, "stats", range="all"))["result"]["real"]["total"]["grams"] == 30

    larder.entries.insert(0, entry("Smash", 5, now))
    larder.products[0]["areas"][0]["grams"] = 95.0
    await call(client, "state")
    assert (await call(client, "stats", range="30d"))["result"]["real"]["total"]["grams"] == 25

    larder.broken = True  # keeps what it knew
    larder.products[0]["areas"][0]["grams"] = 90.0
    await call(client, "state")
    assert (await call(client, "stats", range="30d"))["result"]["real"]["total"]["grams"] == 25


async def test_older_larder_and_no_larder(hass, hass_ws_client, ready) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    state = (await call(client, "state"))["result"]
    assert state["products"] == {} and not any(t["low"] for t in state["tobaccos"])
    assert "real" not in (await call(client, "stats"))["result"]
    FakeLarder(hass, stock9(usage={"lasts_days": 9}))
    state = (await call(client, "state"))["result"]
    assert next(t for t in state["tobaccos"] if t["id"] == SMASH)["lasts_days"] == 9
    assert "real" not in (await call(client, "stats"))["result"]


async def test_export_is_only_the_list(hass, hass_ws_client, ready) -> None:  # noqa: F811
    secret = product("Hidden", "Only In Stock", 50.0, pack("x", grams=50))
    FakeLarder(hass, [*stock9(), secret])
    client = await hass_ws_client(hass)
    await call(client, "save", brand="Own", name="Fig Test", notes=["fig"], base="dark", strength="light", origin="X")
    await call(client, "save", tobacco_id=SMASH, brand="Aino", name="Smash", notes=["yuzu"], base="")
    state = (await call(client, "state"))["result"]
    items = (await call(client, "tobaccos_export"))["result"]["tobaccos"]
    assert len(items) == len(state["tobaccos"]) - 1 and "Only In Stock" not in str(items)
    assert all(set(i) == {"brand", "name", "aromas", "base", "strength", "origin"} for i in items)
    assert next(i for i in items if i["name"] == "Smash")["aromas"] == ["yuzu"]
    plan = (await call(client, "import_preview", items=items))["result"]["counts"]
    assert plan["same"] == len(items)  # our own import reads all of it
    fresh = plan_import(items, {})
    assert not any(r["unknown"] for r in fresh) and next(r for r in fresh if r["name"] == "Fig Test")["base"] == "dark"
