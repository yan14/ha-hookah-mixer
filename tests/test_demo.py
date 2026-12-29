"""The online demo: only made-up data, nothing from elsewhere, and the same rules as the integration."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

from custom_components.hookah_mixer.engine.taxonomy import NOTES
from custom_components.hookah_mixer.share import decode, encode

from .test_block12 import node

ROOT = Path(__file__).parent.parent
DEMO = ROOT / "docs" / "demo"
INTEGRATION = ROOT / "custom_components" / "hookah_mixer"


def engine(script: str) -> object:
    """Run the demo engine outside of Home Assistant, with the stand-ins of the demo."""
    code = f"""
import asyncio, importlib.machinery, json, pathlib, sys, types
sys.path.insert(0, {str(DEMO / "py")!r})
for name, path in (("custom_components", {str(INTEGRATION.parent)!r}), ("custom_components.hookah_mixer", {str(INTEGRATION)!r})):
    module = types.ModuleType(name); module.__path__ = [path]; sys.modules[name] = module
from custom_components.hookah_mixer.engine import catalog
from demo_data import catalog as made_up
from custom_components.hookah_mixer import store
store.load_catalog = lambda: [catalog.entry_to_tobacco(e) for e in made_up()]
from demo_engine import Demo
events = []
async def main():
    demo = Demo(lambda i, e: events.append(e))
    await demo.start("de", 60)
    count = 0
    async def ask(kind, **data):
        nonlocal count
        count += 1
        return json.loads(await demo.call(json.dumps({{"id": count, "type": f"hookah_mixer/{{kind}}", **data}})))
{script}
print(json.dumps(asyncio.run(main())))
"""
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False, cwd="/")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.splitlines()[-1])


def test_the_real_code_answers_in_the_demo() -> None:
    out = engine("""
    state = (await ask("state"))["result"]
    await ask("subscribe")
    mix = (await ask("mix_and_match", size=3))["result"]["mix"]
    items = [{"tobacco_id": mix["ids"][0], "grams": 5}]
    taken = (await ask("take_grams", items=items))["result"]
    undone = (await ask("undo_take", booking=taken["booking"]))["result"]
    wrong = await ask("grams", ids=["a"], total_g=20)
    return [state["larder"]["status"], len(state["mixes"]), state["low"] if "low" in state else 0, mix["ids"], taken, undone, wrong, len(events)]
    """)
    status, mixes, _, ids, taken, undone, wrong, events = out
    assert status == "ok" and mixes == 5 and len(ids) == 3
    assert taken["results"][0]["taken"] == 5 and "error" not in undone["results"][0]
    assert not wrong["ok"] and wrong["code"] == "invalid_format"
    assert events >= 2  # the dashboard hears about both changes


def test_everything_in_the_demo_is_made_up() -> None:
    sys.path.insert(0, str(DEMO / "py"))
    try:
        from demo_data import catalog
    finally:
        sys.path.pop(0)
    demo = catalog()
    real = json.loads((INTEGRATION / "data" / "flavors.json").read_text(encoding="utf-8"))
    brands = {e["brand"] for e in real}
    assert not {e["brand"] for e in demo} & brands
    assert not [n for e in demo for n in e["notes"] if n not in NOTES]
    build = (ROOT / "scripts" / "build_demo.py").read_text(encoding="utf-8")
    assert "json.dumps(catalog()" in build and 'SOURCE / "data"' not in build
    files = [*DEMO.rglob("*.*")]
    text = "\n".join(f.read_text(encoding="utf-8") for f in files if f.suffix in {".py", ".js", ".html", ".css"})
    assert not [b for b in brands if re.search(rf"\b{re.escape(b)}\b", text)]


def test_demo_loads_nothing_from_elsewhere() -> None:
    for page in ("index.html", "mix.html"):
        source = (DEMO / page).read_text(encoding="utf-8")
        policy = re.search(r'Content-Security-Policy" content="([^"]+)"', source)
        assert policy and "default-src 'none'" in policy.group(1) and "http" not in policy.group(1)
        assert not re.findall(r'(?:src|href)="(?:https?:)?/', source)  # it lives below /ha-hookah-mixer/
    for script in DEMO.glob("*.js"):
        assert "innerHTML" not in script.read_text(encoding="utf-8")  # a shared mix is only ever shown as text


GOOD = [
    encode([("A", "Mint", 60.0), ("B", "Größe <b>", 40.0)], "Abend & Co", "", 20.0),
    encode([("", "x" * 90, None), ("B", "y", None)], "", "a note", None),
    "https://example.org/mix.html#" + encode([("A", "Mint", 50.0), ("B", "Ice", 50.0)], "", "", None),
]


@pytest.mark.parametrize("text", GOOD)
def test_page_reads_a_mix_like_the_integration(text: str) -> None:
    module = (DEMO / "mix-code.js").as_uri()
    got = node(
        f"const {{ decodeMix }} = await import({json.dumps(module)}); console.log(JSON.stringify(decodeMix({json.dumps(text)})));"
    )
    want, keys = decode(text), ("name", "note", "total_g", "items")
    assert {k: got[k] for k in keys} == {k: want[k] for k in keys}


def test_page_refuses_what_the_integration_refuses() -> None:
    import base64

    raw = ["{}", '{"t":[["a","b",1]]}', '{"t":[["a","",1],["a","b",1]]}', '{"t":[["a","b",101],["a","c",1]]}']
    raw += ['{"t":[["a","b",null],["a","c",1]]}', '{"t":[["a","b",1],["a","c",1]],"g":9999}', '{"t":[["a","b"],["c"]]}']
    codes = [
        "",
        "mxm1.%%%%%%%%%%",
        "mxm1.abcdefghijk",
        *("mxm1." + base64.urlsafe_b64encode(x.encode()).decode().rstrip("=") for x in raw),
    ]
    for code in codes:
        with pytest.raises(ValueError):
            decode(code)
    module = (DEMO / "mix-code.js").as_uri()
    got = node(
        f"const {{ decodeMix }} = await import({json.dumps(module)});"
        f"console.log(JSON.stringify({json.dumps(codes)}.map((c) => {{ try {{ decodeMix(c); return 1; }} catch (e) {{ return 0; }} }})));"
    )
    assert got == [0] * len(codes)


def test_tour_speaks_both_languages_and_names_real_buttons() -> None:
    tour = (DEMO / "tour.js").read_text(encoding="utf-8")
    texts = (INTEGRATION / "frontend" / "panel" / "texts.js").read_text(encoding="utf-8")
    german, english = tour.split("  en: {")[0], tour.split("  en: {")[1].split("const MATCH")[0]
    names = re.findall(r"\{([a-zA-Z]{2,})\}", german)
    assert names == re.findall(r"\{([a-zA-Z]{2,})\}", english) and len(names) >= 7
    for name in names:
        assert len(re.findall(rf"[ {{,]{name}: \"", texts)) == 2, name
    assert len(re.findall(r"^      \[", german, re.M)) == len(re.findall(r"^      \[", english, re.M)) == 6
    # only in the demo, and nothing is kept
    assert "Storage" not in tour and "fetch" not in tour and "http" not in tour
    assert not [f for f in INTEGRATION.rglob("*.js") if "tourmark" in f.read_text(encoding="utf-8")]
    for page in ("README.md", "README.de.md"):
        assert "&tour=1" in (ROOT / page).read_text(encoding="utf-8")
