"""Generate standalone Void themes. The default mode checks for drift."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from void_theme import check_assets, expand

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "theme"
STYLES = ROOT / "stylesheets"


def linen_icon(text, palette):
    # Only change painted colors. Geometry and opacity stay identical.
    mapping = {
        "B6A1F2": palette["accent"], "C4BDD9": "514B68", "DFDEE8": palette["ink"],
        "211D31": "FFFFFF", "1B1D21": palette["surface"], "A9A2C0": "726C89",
        "777887": "797986", "413951": "EFEAF9", "F1E9FF": "57419C",
        "E1D5FF": "473482",
    }
    return re.sub(
        r"#[0-9a-fA-F]{6}\b",
        lambda m: "#" + mapping.get(m[0][1:].upper(), m[0][1:]),
        text,
    )


def render():
    template = (SOURCE / "Void.qss.in").read_text(encoding="utf-8")
    icons = SOURCE / "icons"
    refs = set(re.findall(r'url\("\./Void/([^"]+)"\)', template))
    files = {}
    palettes = {mode: json.loads((SOURCE / f"{mode}.json").read_text())
                for mode in ("dark", "light")}
    paths = {"dark": {}, "light": {}}
    used = set()
    for key in sorted(refs):
        # The pale hover marks from Pearl also work on both teal selections.
        src = icons / key.replace("-selected.svg", "-hover.svg")
        used.add(src)
        dark = src.read_text(encoding="utf-8")
        fixed = key.endswith("-selected.svg") or key == "actions/run.svg"
        light = dark if fixed else linen_icon(dark, palettes["light"])
        for mode, svg in (("dark", dark), ("light", light)):
            if dark == light or (mode == "dark" and key.startswith("indicators/checkbox-")
                                 and key.endswith("-hover.svg")):
                dest = "Void/shared/" + key.replace("-hover.svg", "-selected.svg")
            else:
                dest = f"Void/{mode}/{key}"
            paths[mode][key] = dest
            data = svg.encode("utf-8")
            ET.fromstring(data)
            if files.setdefault(dest, data) != data:
                raise ValueError(f"conflicting SVG outputs for {dest}")
    if used != set(icons.rglob("*.svg")):
        raise ValueError("unused SVG source")
    for mode, name in (("dark", "Void.qss"), ("light", "Void Light.qss")):
        palette = palettes[mode]
        if set(re.findall(r"\$([a-z-]+)", template)) != palette.keys():
            raise ValueError(f"{mode} palette does not match the template")
        text = re.sub(r"\$([a-z-]+)", lambda m: "#" + palette[m[1]], template)
        text = re.sub(r'"\./Void/([^"]+)"', lambda m: '"./' + paths[mode][m[1]] + '"', text)
        if expand(text) != text:
            raise ValueError(f"{name} has inconsistent roles")
        files[name] = text.replace("\n", "\r\n").encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate outputs")
    parser.add_argument("--output", type=Path, default=STYLES)
    args = parser.parse_args()
    files = render()
    stale = []
    for key, data in files.items():
        path = args.output / key
        if not path.is_file() or path.read_bytes() != data:
            if args.write:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            else:
                stale.append(key)
    if stale:
        parser.error(f"regenerate {len(stale)} files, starting with {stale[0]}")
    extra = {p.relative_to(args.output).as_posix()
             for p in (args.output / "Void").rglob("*.svg")} - files.keys()
    if extra:
        parser.error(f"review obsolete outputs {sorted(extra)}")
    for name in ("Void.qss", "Void Light.qss"):
        print(name, check_assets(files[name].decode(), args.output))


if __name__ == "__main__":
    main()
