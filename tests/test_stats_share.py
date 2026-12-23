"""Statistics and the shared mix code (made-up data)."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.hookah_mixer.share import decode, encode, share_text
from custom_components.hookah_mixer.stats import build_stats

from .helpers import STOCK

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def _mix(ids, count, rating=0, days_ago=1, name=""):
    return {
        "ids": ids,
        "count": count,
        "rating": rating,
        "ts": (NOW - timedelta(days=days_ago)).isoformat(),
        "name": name,
    }


def test_stats_counts_and_ranges() -> None:
    mixes = [_mix(["t01", "t02"], 5, 5, 2, "Best"), _mix(["t01", "t03"], 2, 4, 10), _mix(["t04", "t05"], 9, 5, 400)]
    stats = build_stats(mixes, [], STOCK, NOW, "all")
    assert stats["most_mixed"][0]["count"] == 9 and stats["totals"]["mixed"] == 16
    assert [m["rating"] for m in stats["best_rated"]] == [5, 5, 4]
    month = build_stats(mixes, [], STOCK, NOW, "30d")
    assert {m["id"] for m in month["most_mixed"]} == {"t01", "t02", "t03"}
    assert month["most_mixed"][0] == {"id": "t01", "label": month["most_mixed"][0]["label"], "count": 7}
    assert "t04" in {u["id"] for u in month["unused"]} and "t01" not in {u["id"] for u in month["unused"]}
    assert build_stats(mixes, [], STOCK, NOW, "year")["totals"]["mixes"] == 2
    assert build_stats(mixes, [], STOCK, NOW, "nonsense")["range"] == "all"


def test_stats_events_and_brands() -> None:
    events = [  # oldest first, like the store keeps them
        {"ts": (NOW - timedelta(days=90)).isoformat(), "kind": "used_up", "id": "t02", "label": "B"},
        {"ts": (NOW - timedelta(days=3)).isoformat(), "kind": "used_up", "id": "t01", "label": "A"},
        {"ts": (NOW - timedelta(days=1)).isoformat(), "kind": "added", "id": "t03", "label": "C"},
        {"ts": (NOW - timedelta(days=1)).isoformat(), "kind": "removed", "id": "t03", "label": "C"},
    ]
    mixes = [_mix(["t01", "t02"], 3)]
    all_time = build_stats(mixes, events, STOCK, NOW, "all")
    assert [e["label"] for e in all_time["used_up"]] == ["A", "B"]  # newest first
    assert [e["label"] for e in build_stats(mixes, events, STOCK, NOW, "30d")["used_up"]] == ["A"]
    assert [e["id"] for e in all_time["added"]] == ["t03"]
    assert all_time["brands"] and all_time["brands"][0]["count"] >= 3
    assert build_stats([], [], STOCK, NOW)["most_mixed"] == []


ITEMS = [("Aino", "Smash", 60.0), ("Example", "Grape Mint", 40.0)]


def test_code_round_trip() -> None:
    code = encode(ITEMS, "Summer ümlaut", "less mint", 24.0)
    assert code.startswith("mxm1.") and " " not in code
    mix = decode(f"look at this\n{code}\nthanks")
    assert mix["name"] == "Summer ümlaut" and mix["note"] == "less mint" and mix["total_g"] == 24.0
    assert [(i["brand"], i["name"], i["share"]) for i in mix["items"]] == ITEMS


def test_text_has_grams_and_the_code() -> None:
    text = share_text(ITEMS, "Mix A", "", 24.0, "de")
    assert "Aino Smash: 60 % · 14,4 g" in text and "Gesamt: 24 g" in text
    assert decode(text)["items"][1]["name"] == "Grape Mint"
    assert "Total: 24 g" in share_text(ITEMS, "", "", 24.0, "en")
    plain = share_text([("A", "x", None), ("B", "y", None)], "", "", None)
    assert "- A x" in plain and decode(plain)["total_g"] is None


@pytest.mark.parametrize(
    "text",
    [
        "no code here",
        "mxm1.!!!!!!!!!!",
        "mxm1.e30",  # {} : wrong shape
        "x" * 7000,
    ],
)
def test_bad_codes_are_refused(text: str) -> None:
    with pytest.raises(ValueError):
        decode(text)


def test_odd_content_is_refused() -> None:
    import base64
    import json

    def code(payload) -> str:
        return "mxm1." + base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")

    good = [["A", "x", 50], ["B", "y", 50]]
    assert decode(code({"t": good}))["items"][0]["share"] == 50
    for bad in (
        {"t": good[:1]},  # one tobacco is no mix
        {"t": good + [["C", "z", 1]] * 5},  # too many
        {"t": [["A", "x", 120], ["B", "y", 5]]},  # share out of range
        {"t": [["A", "x", None], ["B", "y", 5]]},  # shares incomplete
        {"t": [["A", 7, 50], ["B", "y", 50]]},  # name is no text
        {"t": [["A", "", 50], ["B", "y", 50]]},  # empty name
        {"t": good, "g": 9999},
        {"t": good, "g": "x"},
    ):
        with pytest.raises(ValueError):
            decode(code(bad))
