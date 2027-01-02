"""Write the storage file of any version, with made-up data: a sample for ``tests/storage/``.

    git worktree add --detach /tmp/v1.4.0 v1.4.0
    python scripts/storage_sample.py /tmp/v1.4.0 tests/storage/1.4.0.json

It runs the code of that version. Add a sample whenever the saved data gets new parts; never change an old one.
"""

from datetime import date
import inspect
import json
from pathlib import Path
import random
import sys
from typing import Any
from unittest.mock import MagicMock, patch
import uuid


def main(root: str, target: str) -> None:
    """Fill a store with a bit of everything that version knows, and write what it would save."""
    sys.path.insert(0, root)
    numbers = random.Random(7)
    uuid.uuid4 = lambda: uuid.UUID(int=numbers.getrandbits(128))
    from custom_components.hookah_mixer import store as module

    with patch.object(module, "Store", MagicMock()):
        store = module.HookahStore(MagicMock())

    def do(what: str, /, *args: Any, **more: Any) -> Any:
        """Call a method if that version has it, with the parameters it knows."""
        if (method := getattr(store, what, None)) is None:
            return None
        known = inspect.signature(method).parameters
        any_name = any(p.kind is p.VAR_KEYWORD for p in known.values())
        return method(*args, **{k: v for k, v in more.items() if any_name or k in known})

    ids = [do("save_entry", "Nordlicht", f"Sorte {n}", ["mint"], "dark") for n in range(4)]
    key = "|".join(sorted(ids[:2]))
    do("set_owned", ids[:3], True)
    do("save_mix", ids[:2], shares=[60, 40], total_g=20, rating=5, favorite=True, mixed=True, name="Abend", note="gut")
    do("save_mix", ids[1:3], shares=[50, 50], total_g=20, mixed=True)
    phases = {"start": {"steps": [{"minutes": 8, "deg": 310}]}, "smoke": {"minutes": 60}}
    setup = {"device": "ehmd", "head": "phunnel", "head_desc": "Ton"}
    old = {"coal": "Kokos", "coals": 3, "heat": "HMD", "minutes": 60}  # the diary before 0.17
    do("add_diary", key, setup=setup, result="fein", **phases, **old)
    do("save_variant", key, ids[:2], [50, 50], 20, "Zwei")
    do("save_head", None, "Kopf", 15, 2, True)
    do("set_extra", ids[0], opened="2026-11-01", price=20, pack_g=200)
    do("save_guest", None, "Gast", ["mint"], ["peach"])
    do("set_avoid", ["anise"])
    do("save_template", None, "Vorlage", "fresh", [{"role": "base", "families": ["berry"]}, {"role": "fresh"}])
    do("set_low", 30)
    do("set_bag", {key: 2}, 15)
    do("set_eans", ids[0], ["2000000000015"])
    if plan := do(
        "plan_codes",
        [{"ean": "2000000000022", "brand": "Nordlicht", "name": "Neu", "pack_grams": 25, "aromas": ["mint"]}],
    ):
        do("add_codes", plan["rows"])
    do("save_plan", {"name": "Plan", "kind": "coal", "steps": [{"minutes": 7, "say": "turn"}]})
    do(
        "set_timer",
        targets=[{"kind": "action", "id": "notify.mobile_app_demo"}],
        quiet={"from": "22:00", "to": "08:00"},
        helpers={"coal": {"id": "timer.demo", "until": "replace"}},
        times={"ehmd": {"0:hot": [10, 11.5]}},
    )
    do("set_opinion", ids[0], {"taste": 4, "tolerate": 2, "heat": "much", "note": "Abends"})
    do("block", ids[:3], False)
    do("block", [ids[0], ids[2]], True)
    do("set_habits", False, True)
    do("set_larder_name", "Srt nll", "Nordlicht", ids[0])
    do("set_ai", "ai_task.demo")
    if box := do("save_box", None, "Pod 1", "Schublade", "tag-1"):
        do("fill_box", box["id"], ids[:2], [60, 40], 20, key=key)
        do("save_box", None, "Pod 2", "", "")
        do("set_box_notify", False)
    # new in 1.32: mixed and not smoked yet, stars and flavours of a session
    if hasattr(store, "add_ready"):
        store.add_ready(ids[:2], [60, 40], 18, key)
        store.add_ready(ids[1:3], [50, 50], 20)
        store.empty_box(store.ready[1]["id"], True)
        store.edit_diary(
            key,
            store.mixes[key]["diary"][0]["ts"],
            setup=setup,
            result="fein",
            stars=4,
            taste={"mint": "much"},
            **phases,
        )
    # new in 1.33: the menu for guests, and what they wished for
    if hasattr(store, "save_menu"):
        store.save_menu("Tonight", [{"ids": ids[:2], "shares": [60, 40], "name": "Fresh one"}], True)
        store.wish(store.menu["items"][0]["id"])
    if hasattr(store, "set_tips"):  # new in 1.34
        store.set_tips("xkah_pro", -5)
    if hasattr(store, "save_care"):  # new in 1.35
        store.save_care("bowl", on=True, sessions=3, counts="head:vortex")
        store.save_care(None, name="Mouthpiece", on=True, days=14)
        store.cleaned(["bowl"])
    if hasattr(store, "save_supply"):  # new in 1.36
        coal = store.save_supply(None, name="Coal", kind="coal", size=27, amount=64, pack=64, price=7.5, low=20)
        store.save_supply(None, name="Foil", kind="foil", amount=10, per=1)
        store.use_supplies({coal: 4}, f"{key}@{store.mixes[key]['diary'][0]['ts']}")
    if hasattr(store, "guest_said"):  # new in 1.37
        ts = store.mixes[key]["diary"][0]["ts"]
        for stars, said in ((4, []), (5, ["sweet"]), (4, [])):
            store.guest_said(key, ts, stars, said)
        store.guests_count = True
    if hasattr(store, "keep_guessed"):  # new in 1.38
        store.keep_guessed(key, store.mixes[key]["diary"][0]["ts"], {"rounds": 4, "found": {"mint": 3}})
    if do("save_collection", "Summer", keys=list(store.mixes)[:1]):  # new in 1.41
        store.save_mix(ids[2:4], rating=3)
        store.add_diary("|".join(sorted(ids[2:4])), result="deleted")
        store.delete_mix("|".join(sorted(ids[2:4])))
    if hasattr(store, "bring"):  # new in 1.44
        brought = {"brand": "Nebelkind", "name": "Plum Night", "notes": ["plum"], "base": "dark"}
        store.bring([{"id": ids[3]}, brought], "Mia")
        store.visit["until"] = "2099-01-02T05:00:00+00:00"
        store.save_mix([ids[1], store.visit["ids"][1]], shares=[50, 50], rating=4)
        store.add_diary("|".join(sorted([ids[1], store.visit["ids"][1]])), stars=4)
    if hasattr(store, "set_limit"):  # new in 1.43
        store.set_limit(3, date(2099, 1, 1))
    if hasattr(store, "set_batch"):  # new in 1.42
        batch = {"bowl": 20, "rest_h": 48, "tell": True}
        jar = store.add_ready([ids[0], ids[2]], [60, 40], 60, batch=batch)
        store.empty_box(jar["id"], True)
    if hasattr(store, "tuning"):  # new in 1.40
        store.restore_tuning({"mint": {"level": 1, "ts": "2026-12-30T20:00:00+00:00"}})
    if packs := do("save_own_pack", None, ids[1], 2, grams=150, size=200, price=19.9, place="Keller", tare=30):
        do("own_take", packs, 12, "Mix: Abend")
        do("move_own_pack", packs[1], "Tasche", 25)
    saved = store._store.async_delay_save.call_args_list[-1].args[0]()
    Path(target).write_text(json.dumps(saved, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
