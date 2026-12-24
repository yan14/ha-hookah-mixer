"""Commands to share a mix and to read a shared one."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN, SHARE_URL
from ..engine import tobacco_id
from ..share import decode as decode_share, encode as encode_share, share_text
from ..store import HookahStore
from ..store.common import entry_key, mix_key
from .common import MAX_SELECTION, _entry_json, _pick, _store


def _share_items(
    store: HookahStore, ids: list[str], shares: list[float] | None
) -> list[tuple[str, str, float | None]] | None:
    chosen = _pick(store, ids)
    if chosen is None or len(set(ids)) != len(ids):
        return None
    use = shares if shares is not None and len(shares) == len(ids) else [None] * len(ids)
    return [(t.brand, t.name, None if s is None else round(float(s), 1)) for t, s in zip(chosen, use, strict=True)]


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_share",
        vol.Required("ids"): vol.All([str], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Optional("shares"): vol.All([vol.Coerce(float)], vol.Length(min=2, max=MAX_SELECTION)),
        vol.Optional("total_g"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=500)),
        vol.Optional("name", default=""): vol.All(str, vol.Length(max=60)),
        vol.Optional("note", default=""): vol.All(str, vol.Length(max=300)),
        vol.Optional("lang", default="en"): vol.In(["de", "en"]),
    }
)
@websocket_api.require_admin
@callback
def ws_mix_share(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A text and a compact code for a mix: names, shares, grams and the note if there is one."""
    items = _share_items(_store(hass), msg["ids"], msg.get("shares"))
    if items is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown tobacco")
        return
    name, note = " ".join(msg["name"].split()), msg["note"].strip()
    text = share_text(items, name, note, msg.get("total_g"), msg["lang"])
    # the dashboard sends the note only when it is ticked: then the QR code has it as well
    short = encode_share(items, name, note, msg.get("total_g"))
    connection.send_result(
        msg["id"],
        {"text": text, "code": text.rsplit(": ", 1)[-1], "qr_code": short, "qr_link": f"{SHARE_URL}#{short}"},
    )


def _preview(store: HookahStore, text: str) -> dict[str, Any]:
    mix = decode_share(text)
    known = {tobacco_id(t.brand, t.name): t.id for t in store.tobaccos()}
    for item in mix["items"]:
        item["id"] = known.get(tobacco_id(item["brand"], item["name"]))
    ids = [i["id"] or tobacco_id(i["brand"], i["name"]) for i in mix["items"]]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate tobacco")
    return {**mix, "unknown": sum(1 for i in mix["items"] if i["id"] is None)}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mix_decode", vol.Required("text"): str})
@websocket_api.require_admin
@callback
def ws_mix_decode(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Read a shared mix and say which tobaccos are known; nothing is saved."""
    try:
        connection.send_result(msg["id"], _preview(_store(hass), msg["text"]))
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/mix_import",
        vol.Required("text"): str,
        vol.Optional("add_unknown", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_mix_import(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a shared mix to "My mixes". Unknown tobaccos are only added (without notes, not on the shelf) when asked."""
    store = _store(hass)
    try:
        preview = _preview(store, msg["text"])
    except ValueError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    if preview["unknown"] and not msg["add_unknown"]:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "unknown tobaccos")
        return
    if preview["unknown"]:
        store.import_entries([{"brand": i["brand"], "name": i["name"]} for i in preview["items"] if i["id"] is None])
    ids = [i["id"] or tobacco_id(i["brand"], i["name"]) for i in preview["items"]]
    shares = [i["share"] for i in preview["items"]]
    given = None if any(s is None for s in shares) else shares
    name = preview["name"] or "Imported mix"
    # a saved mix of the same tobaccos keeps its shares, name and note: the shared one goes next to it
    kept = "new"
    entry = store.mixes.get(mix_key(ids))
    if entry is not None and not entry["suggested"]:
        kept = "same"
        if given is not None:
            try:
                beside = f"{name} (2)" if name == entry["name"] else name
                entry = store.save_variant(mix_key(ids), ids, given, preview["total_g"], beside)
                kept = "beside"
                if preview["note"]:
                    entry = store.save_mix(ids, note=preview["note"], key=entry_key(entry))
            except ValueError:  # the same shares, or too many variations
                kept = "same"
    else:
        entry = store.save_mix(ids, shares=given, total_g=preview["total_g"], name=name, note=preview["note"])
    connection.send_result(msg["id"], {"mix": _entry_json(entry), "added": preview["unknown"], "kept": kept})
