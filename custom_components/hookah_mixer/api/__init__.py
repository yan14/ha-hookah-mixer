"""WebSocket commands used by the dashboard panel, for administrators only."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from ..asking import cards_state
from ..const import DOMAIN, SIGNAL_STOCK
from ..engine import BASES, CLASSIC_NOTES, DIRECTIONS, FAMILIES, MOODS, NOTES, STRENGTHS, family_of, label_of
from ..larder_source import async_refresh
from ..mixer_data import usual_bowl
from ..plain_words import ai_state
from .answers import ws_guess_keep, ws_guess_start, ws_guest_said, ws_guests_count, ws_guests_set
from .ask import ws_ask
from .backups import ws_backup_export, ws_backup_preview, ws_backup_restore
from .barcodes import (
    ws_barcode_confirm,
    ws_barcode_find,
    ws_barcode_set,
    ws_codes_apply,
    ws_codes_clear,
    ws_codes_larder,
    ws_codes_preview,
)
from .bookings import ws_opened, ws_take_grams, ws_undo_take, ws_used_up
from .boxes import (
    ws_batch_set,
    ws_box_book,
    ws_box_delete,
    ws_box_empty,
    ws_box_fill,
    ws_box_notify,
    ws_box_save,
    ws_box_seen,
    ws_box_subscribe,
    ws_box_undo,
    ws_ready_add,
    ws_ready_drop,
    ws_ready_to_box,
    ws_tin_fill,
    ws_tin_undo,
    ws_tins,
)
from .care import ws_care_delete, ws_care_done, ws_care_save
from .common import (
    _habits_json,
    _info_json,
    _larder_json,
    _mixes_json,
    _store,
    _taste_json,
    _templates_json,
    _tobacco_json,
)
from .evening import ws_evening
from .limit import ws_limit_save
from .menu import menu_state, ws_menu_save, ws_menu_wish, ws_menu_wish_done
from .mixer import (
    ws_compare,
    ws_grams,
    ws_habits_set,
    ws_mix_and_match,
    ws_mood,
    ws_rest_shares,
    ws_set_avoid,
    ws_set_view,
    ws_substitutes,
    ws_suggest,
)
from .mixes import (
    ws_diary_add,
    ws_diary_delete,
    ws_diary_edit,
    ws_events,
    ws_learn,
    ws_mix_delete,
    ws_mix_save,
    ws_mix_variant,
    ws_mixes,
    ws_stats,
)
from .opinions import ws_block, ws_opinion_save, ws_unblock
from .outlook import ws_larder_name_set, ws_what_if, ws_year
from .own_packs import ws_own_count, ws_own_pack_delete, ws_own_pack_move, ws_own_pack_save, ws_own_undo
from .profiles import (
    ws_guest_delete,
    ws_guest_save,
    ws_head_delete,
    ws_head_save,
    ws_template_delete,
    ws_template_draft,
    ws_template_save,
)
from .sharing import ws_mix_decode, ws_mix_import, ws_mix_share
from .shelf import (
    ws_delete,
    ws_extra_save,
    ws_import_apply,
    ws_import_preview,
    ws_save,
    ws_set_owned,
    ws_set_source,
    ws_shelf_export,
    ws_shelf_import,
    ws_tobaccos_export,
)
from .shopping import ws_bag, ws_set_todo_list, ws_shopping, ws_shopping_add
from .supplies import ws_supply_buy, ws_supply_delete, ws_supply_save, ws_supply_shop, ws_supply_undo, ws_supply_use
from .swipe import ws_swipe
from .tidy import ws_bin_empty, ws_bin_restore, ws_collection_delete, ws_collection_save, ws_mix_collections
from .timer import (
    ws_timer,
    ws_timer_diary,
    ws_timer_do,
    ws_timer_mix,
    ws_timer_plan_delete,
    ws_timer_plan_save,
    ws_timer_settings,
    ws_timer_start,
    ws_timer_subscribe,
    ws_timer_targets,
    ws_timer_test,
)
from .tips import ws_tips_save
from .tuning import ws_tuning, ws_tuning_back, ws_tuning_decide
from .visit import ws_visit_add, ws_visit_end, ws_visit_list, ws_visit_read, ws_visit_remove, ws_visit_set
from .words import ws_ai_mix, ws_say, ws_set_ai


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all commands."""
    for handler in (
        ws_state,
        ws_mixes,
        ws_set_owned,
        ws_save,
        ws_delete,
        ws_suggest,
        ws_mix_and_match,
        ws_grams,
        ws_rest_shares,
        ws_ask,
        ws_set_ai,
        ws_say,
        ws_ai_mix,
        ws_swipe,
        ws_evening,
        ws_what_if,
        ws_year,
        ws_larder_name_set,
        ws_import_preview,
        ws_import_apply,
        ws_tobaccos_export,
        ws_shelf_export,
        ws_shelf_import,
        ws_barcode_confirm,
        ws_barcode_find,
        ws_barcode_set,
        ws_codes_apply,
        ws_codes_clear,
        ws_codes_larder,
        ws_codes_preview,
        ws_used_up,
        ws_opened,
        ws_take_grams,
        ws_undo_take,
        ws_box_book,
        ws_box_delete,
        ws_box_empty,
        ws_box_fill,
        ws_box_notify,
        ws_batch_set,
        ws_box_save,
        ws_box_seen,
        ws_box_subscribe,
        ws_box_undo,
        ws_ready_add,
        ws_ready_drop,
        ws_ready_to_box,
        ws_timer_mix,
        ws_learn,
        ws_tin_fill,
        ws_tin_undo,
        ws_tins,
        ws_own_count,
        ws_own_pack_delete,
        ws_own_pack_move,
        ws_own_pack_save,
        ws_own_undo,
        ws_subscribe,
        ws_set_source,
        ws_mix_save,
        ws_mix_delete,
        ws_mix_variant,
        ws_set_avoid,
        ws_guest_save,
        ws_guest_delete,
        ws_head_save,
        ws_head_delete,
        ws_substitutes,
        ws_events,
        ws_extra_save,
        ws_diary_add,
        ws_template_save,
        ws_template_delete,
        ws_template_draft,
        ws_shopping,
        ws_shopping_add,
        ws_set_todo_list,
        ws_set_view,
        ws_bag,
        ws_backup_export,
        ws_backup_preview,
        ws_backup_restore,
        ws_diary_delete,
        ws_diary_edit,
        ws_stats,
        ws_mix_share,
        ws_menu_save,
        ws_tips_save,
        ws_bin_empty,
        ws_bin_restore,
        ws_collection_delete,
        ws_collection_save,
        ws_mix_collections,
        ws_limit_save,
        ws_visit_add,
        ws_visit_end,
        ws_visit_list,
        ws_visit_read,
        ws_visit_remove,
        ws_visit_set,
        ws_tuning,
        ws_tuning_back,
        ws_tuning_decide,
        ws_care_save,
        ws_compare,
        ws_guest_said,
        ws_guess_keep,
        ws_guess_start,
        ws_guests_count,
        ws_guests_set,
        ws_supply_buy,
        ws_supply_delete,
        ws_supply_save,
        ws_supply_shop,
        ws_supply_undo,
        ws_supply_use,
        ws_care_delete,
        ws_care_done,
        ws_menu_wish,
        ws_menu_wish_done,
        ws_mix_decode,
        ws_mix_import,
        ws_opinion_save,
        ws_block,
        ws_mood,
        ws_habits_set,
        ws_unblock,
        ws_timer,
        ws_timer_diary,
        ws_timer_do,
        ws_timer_plan_delete,
        ws_timer_plan_save,
        ws_timer_settings,
        ws_timer_start,
        ws_timer_subscribe,
        ws_timer_targets,
        ws_timer_test,
    ):
        websocket_api.async_register_command(hass, handler)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/state"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Everything the panel needs to start."""
    store = _store(hass)
    await async_refresh(hass, store, force=True)
    known = store.tobaccos()
    tobaccos = [_tobacco_json(store, t) for t in known]
    infos, lasts = store.infos(), store.lasts(known, dt_util.utcnow())
    brought = store.brought()
    for tobacco, data in zip(known, tobaccos, strict=True):
        if tobacco.id in brought:
            data.update(brought=True, stock_g=None)  # only the friend has it
        data["low"] = store.is_low(tobacco, infos.get(tobacco.id))
        data["lasts_days"] = lasts.get(tobacco.id)
    connection.send_result(
        msg["id"],
        {
            "tobaccos": tobaccos,
            "products": {tid: _info_json(info) for tid, info in infos.items()},
            "larder": _larder_json(store, tobaccos),
            "notes": [
                {"key": key, "family": family_of(key), "de": label_of(key, "de"), "en": label_of(key, "en")}
                for key in sorted(NOTES, key=lambda k: (FAMILIES.index(family_of(k)), k))
            ],
            "mixes": _mixes_json(store),
            "smoked": store.last_smoked(),
            "heads": store.heads,
            "extras": store.extras,
            "eans": store.eans_of(),
            "codes": {"count": len(store.codes), "with_notes": sum(1 for c in store.codes.values() if c["notes"])},
            "unknown_packs": store.unknown_packs(),
            "packs": store.packs(),
            "places": store.places_of(),
            "own": store.own_json(),
            "pack_data": store.pack_data(),
            "bookings": store.bookings_json(),
            "diary_hints": store.diary_hints(),
            "taste": _taste_json(store),
            "habits": _habits_json(store),
            "families": list(FAMILIES),
            "templates": _templates_json(store),
            "bases": list(BASES),
            "strengths": list(STRENGTHS),
            "bowl_g": usual_bowl(store),
            "todo_list": store.todo_list,
            "ai": ai_state(hass, store),
            "mixer_view": store.mixer_view,
            "avoid": store.avoid,
            "guests": store.guests,
            "bag": store.bag,
            "boxes": store.boxes_json(),
            "ready": store.ready_json(),
            "menu": menu_state(store),
            "tips": store.tips,
            "guests_count": store.guests_count,
            "care": store.care_json(),
            "limit": store.limit_json(),
            "visit": store.visit_json(),
            "tuning_open": store.tuning_open(),
            "collections": store.collections,
            "bin": store.bin_json(),
            "supplies": store.supplies_json(),
            "box_notify": store.box_notify,
            "rest_phone": sum(not t["speaker"] for t in store.timer["targets"]),  # who is told when a mix has rested
            "tags": store.tags_on,
            "scan": store.recent_scan(),
            "opinions": store.opinions,
            "blocked": store.blocked,
            "classics": [{"id": cid, "notes": list(notes)} for cid, notes in CLASSIC_NOTES.items()],
            "cards": cards_state(store),
            "directions": [{"id": d, "want": list(MOODS[d].want)} for d in DIRECTIONS],
            "timer": store.clock.as_json(),
        },
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@websocket_api.require_admin
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tell an open dashboard when the stock in Larder changed."""

    @callback
    def changed() -> None:
        connection.send_event(msg["id"], {"changed": "stock"})

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_STOCK, changed)
    connection.send_result(msg["id"])
