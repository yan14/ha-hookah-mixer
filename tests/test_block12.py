"""Block B12: shelf and list of kinds, taking a tobacco out of a mix, QR codes (made-up data)."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from custom_components.hookah_mixer.const import SHARE_URL
from custom_components.hookah_mixer.share import decode, encode
from homeassistant.core import HomeAssistant

from .test_ha import FakeLarder, call, product, ready  # noqa: F401

FRONTEND = Path(__file__).parent.parent / "custom_components" / "hookah_mixer" / "frontend"
KNOWN = {"brand": "Aino", "name": "Smash", "aromas": ["kiwi"], "on_stock": True}
UNKNOWN = {"brand": "Nordlicht", "name": "Mango Tango", "aromas": ["mango"], "on_stock": True}


def node(script: str):
    """Run a module in Node and return what it printed as JSON."""
    exe = shutil.which("node")
    if exe is None:
        pytest.skip("node is not installed")
    done = subprocess.run([exe, "--input-type=module", "-e", script], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def panel_part(start: str, end: str) -> str:
    source = (FRONTEND / "hookah-mixer-panel.js").read_text(encoding="utf-8")
    return source[source.index(start) : source.index(end)]


# ---- shelf ----
async def shelf(client) -> dict[str, dict]:
    return {t["name"]: t for t in (await call(client, "state"))["result"]["tobaccos"] if t["owned"]}


async def test_new_kind_does_not_go_on_the_shelf_unless_bought(hass, ready, hass_ws_client) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    kind = {"brand": "Nordlicht", "notes": ["mango"]}
    assert (await call(client, "save", name="Only Known", on_shelf=False, **kind))["success"]
    bought = (await call(client, "save", name="Bought", **kind))["result"]["id"]
    assert set(await shelf(client)) == {"Bought"}
    # changing the flavours later does not move anything
    await call(client, "set_owned", ids=[bought], owned=False)
    assert (await call(client, "save", tobacco_id=bought, name="Bought", **kind))["success"]
    assert not await shelf(client)


async def test_shelf_export_holds_only_the_shelf(hass, ready, hass_ws_client) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    await call(client, "set_owned", ids=["aino-smash"], owned=True)
    items = (await call(client, "shelf_export"))["result"]["tobaccos"]
    assert [(i["name"], i["on_stock"], "stock_g" in i) for i in items] == [("Smash", True, False)]
    # the file also fits the import of kinds
    plan = (await call(client, "import_preview", items=items))["result"]["items"]
    assert [(p["status"], p["on_stock"]) for p in plan] == [("same", True)]


async def test_shelf_import_asks_before_it_creates(hass, ready, hass_ws_client) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    before = {t["id"]: t["notes"] for t in (await call(client, "state"))["result"]["tobaccos"]}
    items = [KNOWN, UNKNOWN, {"brand": "Nordlicht", "name": "Sold", "on_stock": False}]
    plan = (await call(client, "shelf_import", items=items))["result"]
    assert [p["name"] for p in plan["put"]] == ["Smash"] and [p["name"] for p in plan["unknown"]] == ["Mango Tango"]
    assert not await shelf(client)  # only looked at
    known = plan["put"][0]["key"]
    assert (await call(client, "shelf_import", items=items, apply=[known]))["result"] == {"put": 1, "created": 0}
    after = {t["id"]: t["notes"] for t in (await call(client, "state"))["result"]["tobaccos"]}
    assert after == before  # nothing created, no flavours changed
    result = await call(client, "shelf_import", items=items, apply=[plan["unknown"][0]["key"], "nonsense"])
    assert result["result"] == {"put": 0, "created": 1}
    assert set(await shelf(client)) == {"Smash", "Mango Tango"}  # and nothing left the shelf
    again = (await call(client, "shelf_import", items=items))["result"]
    assert len(again["there"]) == 2 and not again["put"] and not again["unknown"]


async def test_shelf_with_larder(hass: HomeAssistant, ready, hass_ws_client) -> None:  # noqa: F811
    FakeLarder(hass, [product("Aino", "Smash", 37.5)])
    client = await hass_ws_client(hass)
    assert (await call(client, "state"))["result"]["larder"]["status"] == "ok"
    items = (await call(client, "shelf_export"))["result"]["tobaccos"]
    assert [(i["name"], i["stock_g"]) for i in items] == [("Smash", 37.5)]
    assert not any("price" in k for i in items for k in i)
    assert not (await call(client, "shelf_import", items=[KNOWN]))["success"]  # Larder is the source


# ---- taking a tobacco out ----
def test_taking_one_out_keeps_the_proportions() -> None:
    func = panel_part("function dropShare", "// Changing one share")
    cases = "[[[50,30,20],0],[[33.4,33.3,33.3],1],[[60,40],0],[[100,0,0],0],[[25,25,25,25],3]]"
    out = node(func + f"console.log(JSON.stringify({cases}.map(([a,b])=>dropShare(a,b))));")
    assert out[0] == [60, 40]
    assert out[2] is None and out[3] is None  # one left, or nothing to go by
    assert all(abs(sum(x) - 100) < 1e-9 for x in out if x)


# ---- QR codes ----
LONG = [("Brand with a long name " * 2, "Tobacco with a rather long name " + "x" * 30, 16.7)] * 6


async def test_share_offers_code_and_link_without_the_note(hass, ready, hass_ws_client) -> None:  # noqa: F811
    client = await hass_ws_client(hass)
    ids = ["aino-smash", "nameless-black-nana"]
    out = (await call(client, "mix_share", ids=ids, shares=[60, 40], total_g=20, name="Abend", note="privat"))["result"]
    assert out["qr_link"] == f"{SHARE_URL}#{out['qr_code']}"
    assert decode(out["code"])["note"] == "privat"
    assert decode(out["qr_code"])["note"] == ""
    assert decode(out["qr_link"]) == decode(out["qr_code"])  # the import field takes the link as well
    read = (await call(client, "mix_decode", text=out["qr_link"]))["result"]
    assert read["name"] == "Abend" and read["unknown"] == 0


@pytest.mark.parametrize("text", [encode([("A", "Mint", 60.0), ("B", "Größe", 40.0)], "Abend", "", 20.0), None])
def test_qr_code_can_be_read_again(text: str | None) -> None:
    """What the one library draws, the other one reads: a small mix and the longest possible one."""
    text = f"{SHARE_URL}#{text or encode(LONG, 'n' * 60, '', 20.0)}"
    libs = (FRONTEND / "qr").as_uri()
    out = node(f"""
      const make = (await import("{libs}/qrcode.js")).default; const read = (await import("{libs}/jsQR.js")).default;
      const text = {json.dumps(text)}, code = make(0, text.length > 700 ? "L" : "M");
      code.addData(text, "Byte"); code.make();
      const n = code.getModuleCount(), px = 4, size = (n + 8) * px, data = new Uint8ClampedArray(size * size * 4).fill(255);
      for (let y = 0; y < n * px; y++) for (let x = 0; x < n * px; x++) if (code.isDark(Math.floor(y / px), Math.floor(x / px)))
        data.set([0, 0, 0], ((y + 4 * px) * size + x + 4 * px) * 4);
      console.log(JSON.stringify({{ n, text: read(data, size, size)?.data ?? "" }}));""")
    assert out["text"] == text
    assert decode(out["text"])["items"]


def test_qr_libraries_come_with_their_licences() -> None:
    assert "Apache License" in (FRONTEND / "qr" / "jsQR-LICENSE.txt").read_text(encoding="utf-8")
    assert "MIT license" in (FRONTEND / "qr" / "qrcode.js").read_text(encoding="utf-8")


@pytest.mark.parametrize(("filler", "level"), [(0, "Q"), (330, "M")])
def test_qr_code_can_be_read_with_the_logo(filler: int, level: str) -> None:
    """The logo covers the middle (`qrLogo` modules wide): the rest is enough to read the code."""
    code = encode([("A", "Mint", 60.0), ("B", "Größe", 40.0)], "Abend", "", 20.0)
    text = f"{SHARE_URL}#{code}" + "x" * filler
    source = (FRONTEND / "hookah-mixer-panel.js").read_text(encoding="utf-8")
    helpers = "\n".join(x for x in source.splitlines() if x.startswith(("const qrLevel", "const qrLogo")))
    libs = (FRONTEND / "qr").as_uri()
    out = node(f"""
      const make = (await import("{libs}/qrcode.js")).default; const read = (await import("{libs}/jsQR.js")).default;
      {helpers}
      const text = {json.dumps(text)}, level = qrLevel(text, true), code = make(0, level);
      code.addData(text, "Byte"); code.make();
      const n = code.getModuleCount(), k = qrLogo(n), from = (n - k) / 2, px = 4, size = (n + 8) * px;
      const data = new Uint8ClampedArray(size * size * 4).fill(255), logo = (v) => v >= from && v < from + k;
      for (let y = 0; y < n * px; y++) for (let x = 0; x < n * px; x++) {{
        const r = Math.floor(y / px), c = Math.floor(x / px);
        if (logo(r) && logo(c) ? true : code.isDark(r, c)) data.set([0, 0, 0], ((y + 4 * px) * size + x + 4 * px) * 4);
      }}
      console.log(JSON.stringify({{ level, odd: k % 2, text: read(data, size, size)?.data ?? "" }}));""")
    assert out == {"level": level, "odd": 1, "text": text}
