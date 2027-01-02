"""Build the online demo (GitHub Pages): the real dashboard and the real Python code, with made-up data.

    python scripts/build_demo.py _site

Needs ``npm`` and ``pip`` for three pinned packages, which become part of the site; visitors load nothing
from elsewhere. The dataset of the integration (real brands) is never copied.
"""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "custom_components" / "hookah_mixer"
DEMO = ROOT / "docs" / "demo"
PAGES = (
    "index.html",
    "mix.html",
    "demo.css",
    "demo.js",
    "demo-worker.js",
    "tour.js",
    "common.js",
    "mix.js",
    "mix-code.js",
    "menu.html",
    "menu.js",
    "menu-code.js",
)
PYODIDE = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
MODULES = (
    "asking",
    "backup",
    "const",
    "evening",
    "larder_source",
    "larder_tins",
    "mixer_data",
    "mixing",
    "plain_words",
    "session_helper",
    "session_notify",
    "session_timer",
    "share",
    "shelf_list",
    "stats",
    "year",
)
PACKAGES = ("api", "engine", "store")
NPM = {
    "pyodide@314.0.8": "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb",
    "@mdi/js@7.4.47": "83c7da0af018050b208e61629bbfb549bfad2eed57482e0923eff2eeaeb12d93",
}
WHEEL = ("voluptuous==0.15.2", "016348bc7788a9af9520b1764ebd4de0df41fe2138ebe9e06fa036bf86a65566")

ICON_JS = """// The icons of the dashboard (Material Design Icons, Apache License 2.0, https://pictogrammers.com)
const PATHS = %s;
class DemoIcon extends HTMLElement {
  static observedAttributes = ["icon"];
  connectedCallback() { this.draw(); }
  attributeChangedCallback() { this.draw(); }
  draw() {
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>:host { display:inline-flex; align-items:center; justify-content:center; vertical-align:middle; width:var(--mdc-icon-size, 24px); height:var(--mdc-icon-size, 24px); } svg { width:100%%; height:100%%; fill:currentColor; }</style><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${PATHS[this.getAttribute("icon")] || ""}"/></svg>`;
  }
}
customElements.define("ha-icon", DemoIcon);
"""


def checked(path: Path, digest: str) -> Path:
    """Stop when a downloaded package is not the one we know."""
    found = hashlib.sha256(path.read_bytes()).hexdigest()
    if found != digest:
        raise SystemExit(f"{path.name}: unexpected content ({found})")
    return path


def npm(package: str, folder: Path) -> Path:
    """Download and unpack an npm package."""
    out = subprocess.run(["npm", "pack", package, "--silent"], cwd=folder, capture_output=True, text=True, check=True)
    archive = checked(folder / out.stdout.strip().splitlines()[-1], NPM[package])
    target = folder / archive.stem
    with tarfile.open(archive) as tar:
        tar.extractall(target, filter="data")
    return target / "package"


def icons(mdi: Path) -> str:
    """Only the icons the dashboard uses."""
    folder = SOURCE / "frontend"
    code = "".join(f.read_text("utf-8") for f in [folder / "hookah-mixer-panel.js", *folder.glob("panel/*.js")])
    names = sorted(set(re.findall(r"mdi:[a-z0-9-]+", code)))
    source = (mdi / "mdi.js").read_text("utf-8")
    paths = {}
    for name in names:
        key = "mdi" + "".join(part.capitalize() for part in name[4:].split("-"))
        found = re.search(rf'export var {key} = "([^"]+)"', source)
        if found is None:
            raise SystemExit(f"unknown icon {name}")
        paths[name] = found.group(1)
    return ICON_JS % json.dumps(paths, indent=1)


def notes_js() -> str:
    """The flavours for the page of a menu: key -> German, English, family. The link only holds the keys."""
    sys.path.insert(0, str(SOURCE))
    from engine.taxonomy import NOTES, family_of, label_of

    rows = {n: [label_of(n, "de"), label_of(n, "en"), family_of(n)] for n in NOTES}
    return f"export const NOTES = {json.dumps(rows, ensure_ascii=False)};\n"


def engine(target: Path, wheel: Path) -> None:
    """The Python code of the integration with the dataset of the demo."""
    sys.path.insert(0, str(DEMO / "py"))
    from demo_data import catalog

    package = "custom_components/hookah_mixer"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("custom_components/__init__.py", "")
        out.writestr(f"{package}/__init__.py", "")  # the real one sets up Home Assistant
        packages = [file for name in PACKAGES for file in sorted((SOURCE / name).glob("*.py"))]
        for file in [*(SOURCE / f"{m}.py" for m in MODULES), *packages]:
            out.write(file, f"{package}/{file.relative_to(SOURCE).as_posix()}")
        out.write(SOURCE / "manifest.json", f"{package}/manifest.json")
        out.writestr(f"{package}/data/flavors.json", json.dumps(catalog(), ensure_ascii=False))
        for file in sorted((DEMO / "py").rglob("*.py")):
            out.write(file, file.relative_to(DEMO / "py").as_posix())
        with zipfile.ZipFile(wheel) as source:
            for name in source.namelist():
                if name.endswith(".py") or "licen" in name.lower() or "copying" in name.lower():
                    out.writestr(name, source.read(name))


def build(site: Path) -> None:
    """Put everything together."""
    if site.exists():
        shutil.rmtree(site)
    (site / "pyodide").mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        pyodide, mdi = npm("pyodide@314.0.8", folder), npm("@mdi/js@7.4.47", folder)
        pip = [sys.executable, "-m", "pip", "download", "--quiet", "--no-deps", "--only-binary=:all:", "-d", tmp]
        subprocess.run([*pip, WHEEL[0]], check=True)
        engine(site / "engine.zip", checked(next(folder.glob("voluptuous-*.whl")), WHEEL[1]))
        for name in PYODIDE:
            shutil.copyfile(pyodide / name, site / "pyodide" / name)
        (site / "icons.js").write_text(icons(mdi), "utf-8")
        shutil.copyfile(mdi / "LICENSE", site / "icons-LICENSE.txt")
    shutil.copytree(SOURCE / "frontend", site / "app")
    shutil.copyfile(SOURCE / "brand" / "icon.png", site / "app" / "icon.png")
    (site / "notes.js").write_text(notes_js(), "utf-8")
    for name in PAGES:
        shutil.copyfile(DEMO / name, site / name)
    # the version at the address of every module: a browser that knows the last demo does not mix old and new ones
    version = json.loads((SOURCE / "manifest.json").read_text("utf-8"))["version"]
    for file in [site / "demo.js", site / "app" / "hookah-mixer-panel.js", *(site / "app" / "panel").glob("*.js")]:
        code = re.sub(r'(["(]\./(?:app/|panel/)?[a-z-]+\.js)"', rf'\1?v={version}"', file.read_text("utf-8"))
        file.write_text(code, "utf-8")
    # GitHub Pages sends the files compressed
    size = sum(
        len(gzip.compress(f.read_bytes(), 6))
        for f in [
            site / "engine.zip",
            *(site / "pyodide").iterdir(),
            *(site / "app").iterdir(),
            *(site / "app" / "panel").iterdir(),
        ]
        if f.is_file()
    )
    script = site / "demo.js"
    script.write_text(script.read_text("utf-8").replace("__MB__", str(round(size / 1e6))), "utf-8")
    (site / ".nojekyll").touch()
    print(f"{site}: {sum(1 for f in site.rglob('*') if f.is_file())} files, {size / 1e6:.1f} MB for a visit")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve())
