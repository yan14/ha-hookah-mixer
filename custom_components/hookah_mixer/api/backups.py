"""Commands to save and restore the data."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration

from .. import backup
from ..const import DOMAIN
from ..larder_source import async_refresh
from .common import _store


# ---- backup and restore ----
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_export"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_backup_export(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Everything the user entered as the content of one file."""
    integration = await async_get_integration(hass, DOMAIN)
    connection.send_result(msg["id"], {"backup": backup.export(_store(hass), str(integration.version or ""))})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_preview", vol.Required("backup"): dict})
@websocket_api.require_admin
@callback
def ws_backup_preview(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """What is in a backup file next to what is there now; nothing is changed."""
    try:
        connection.send_result(msg["id"], backup.preview(_store(hass), msg["backup"]))
    except backup.BackupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/backup_restore",
        vol.Required("backup"): dict,
        vol.Required("confirm"): vol.All(bool, True),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_backup_restore(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Replace the user's data by a backup file. Larder is not touched."""
    store = _store(hass)
    try:
        data = backup.read(msg["backup"])
    except backup.BackupError as err:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, str(err))
        return
    store.restore(data)
    await async_refresh(hass, store, force=True)
    connection.send_result(msg["id"], {"restored": backup.counts(store.user_data())})
