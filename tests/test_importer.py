"""Import plan: what is new, what changed, what is the same (made-up data)."""

from custom_components.hookah_mixer.engine import Tobacco, plan_import, summarize

EXISTING = {
    "acme-berry-blast": Tobacco(
        id="acme-berry-blast", name="Berry Blast", brand="Acme", notes=("blueberry", "mint"), base="virginia"
    ),
    "acme-sunny": Tobacco(id="acme-sunny", name="Sunny", brand="Acme", notes=("lemon", "peach", "violet"), base="dark"),
}


def by_key(plan):
    return {p["key"]: p for p in plan}


def test_same_new_and_changed() -> None:
    plan = plan_import(
        [
            {"brand": "Acme", "name": "Berry Blast", "aromas": ["Blaubeere", "Minze"], "base": "virginia"},
            {"brand": "Acme", "name": "Sunny", "aromas": ["Zitrone", "Pfirsich", "Minze"], "base": "virginia"},
            {"brand": "Zeta", "name": "Cloud", "aromas": ["Traube", "Kaktus"], "base": ""},
        ],
        EXISTING,
    )
    got = by_key(plan)
    assert got["acme-berry-blast"]["status"] == "same"
    sunny = got["acme-sunny"]
    assert sunny["status"] == "changed"
    assert sunny["added"] == ["mint"] and sunny["removed"] == ["violet"]
    assert sunny["base_changed"] and sunny["old_base"] == "dark" and sunny["base"] == "virginia"
    cloud = got["zeta-cloud"]
    assert cloud["status"] == "new" and cloud["notes"] == ["grape"] and cloud["unknown"] == ["Kaktus"]
    assert summarize(plan) == {"new": 1, "changed": 1, "same": 1}


def test_missing_base_or_notes_do_not_count_as_change() -> None:
    plan = plan_import([{"brand": "Acme", "name": "Berry Blast", "aromas": [], "base": ""}], EXISTING)
    assert plan[0]["status"] == "same" and plan[0]["removed"] == []


def test_duplicates_and_empty_names_are_skipped() -> None:
    plan = plan_import(
        [
            {"brand": "Zeta", "name": "Cloud", "aromas": ["Traube"]},
            {"brand": "zeta", "name": "CLOUD", "aromas": ["Minze"]},
            {"brand": "Zeta", "name": " ", "aromas": []},
        ],
        {},
    )
    assert len(plan) == 1 and plan[0]["notes"] == ["grape"]


def test_removed_only_is_a_change() -> None:
    plan = plan_import([{"brand": "Acme", "name": "Sunny", "aromas": ["Zitrone"], "base": "dark"}], EXISTING)
    assert plan[0]["status"] == "changed" and plan[0]["added"] == []
    assert set(plan[0]["removed"]) == {"peach", "violet"}
