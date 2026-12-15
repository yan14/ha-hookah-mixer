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
            {"brand": "Zeta", "name": "Cloud", "aromas": ["Traube", "Quatschwort"], "base": ""},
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
    assert cloud["status"] == "new" and cloud["notes"] == ["grape"] and cloud["unknown"] == ["Quatschwort"]
    assert summarize(plan) == {"new": 1, "changed": 1, "same": 1}


def test_missing_base_or_notes_do_not_count_as_change() -> None:
    plan = plan_import([{"brand": "Acme", "name": "Berry Blast", "aromas": [], "base": ""}], EXISTING)
    assert plan[0]["status"] == "same"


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


def test_dropped_notes_are_a_change_but_no_tobacco_is_dropped() -> None:
    plan = plan_import([{"brand": "Acme", "name": "Sunny", "aromas": ["Zitrone"], "base": "dark"}], EXISTING)
    assert plan[0]["status"] == "changed" and set(plan[0]["removed"]) == {"peach", "violet"}
    # a tobacco that is missing from the file does not show up at all (it is left alone)
    assert [p["key"] for p in plan] == ["acme-sunny"]


def test_new_aromas_and_descriptions_are_recognised() -> None:
    plan = plan_import(
        [{"brand": "Zeta", "name": "Odd", "aromas": ["Kaktus", "Teig", "Saftiger Pfirsich mit süßer Rose", "Gedöns"]}],
        {},
    )
    assert plan[0]["notes"] == ["cactus", "dough", "peach", "rose"] and plan[0]["unknown"] == ["Gedöns"]


def test_renamed_brand_still_matches_by_name() -> None:
    existing = {"old-id": Tobacco(id="old-id", name="Black Violett", brand="Kismet Noir", notes=("violet",))}
    plan = plan_import([{"brand": "Kismet Noir", "name": "Black Violett", "aromas": ["Veilchen", "Bonbon"]}], existing)
    assert plan[0]["key"] == "old-id" and plan[0]["added"] == ["candy"]
