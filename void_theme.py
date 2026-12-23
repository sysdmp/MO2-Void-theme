"""Check Void.qss, or expand its annotated colors after editing the palette."""

import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

DEFAULT = Path(__file__).resolve().parent / "stylesheets" / "Void.qss"
HEX = r"#[0-9a-fA-F]{6}\b"
ROLE = r"[a-z][a-z-]*"
BINDING = re.compile(r"/\* @(" + ROLE + r") \*/$")
PROPERTIES = set("""
    alternate-background-color background border border-bottom border-bottom-left-radius
    border-bottom-right-radius border-radius border-right border-top-left-radius
    border-top-right-radius color font-size gridline-color height image margin
    margin-bottom margin-right margin-top max-height min-height min-width padding padding-bottom
    padding-left padding-right qproperty-icon qproperty-iconSize selection-background-color
    selection-color show-decoration-selected subcontrol-origin subcontrol-position
    text-align top width
""".split())


def expand(text):
    """Lint Void's one-declaration-per-line format, not arbitrary Qt stylesheets."""
    header, marker, body = text.partition("/* ---- Foundation ---- */")
    if not marker or len(header.splitlines()) < 3 or not re.match(r"^/\* mo2-base-style: [\w-]+ \*/$", header.splitlines()[2]):
        raise ValueError("missing theme header or Foundation section")
    palette = {}
    for role, color in re.findall(r"^ +(" + ROLE + r") +(" + HEX + r") +", header, re.M):
        if role in palette:
            raise ValueError(f"duplicate color {role}")
        palette[role] = color.upper()

    used = set()
    seen = set()
    selectors = []
    inside = False
    result = [header, marker]
    for n, line in enumerate(body.splitlines(keepends=True), header.count("\n") + 1):
        s = line.strip()
        if not s or (s.startswith("/*") and s.endswith("*/")):
            pass
        elif not inside and s.endswith((",", "{")):
            selectors.append(s[:-1].strip())
            inside = s.endswith("{")
        elif inside and s == "}":
            selectors.clear()
            inside = False
        elif inside:
            prop, sep, value = s.partition(": ")
            if not sep or prop not in PROPERTIES or not value.partition(" /*")[0].endswith(";"):
                raise ValueError(f"line {n} invalid declaration {s}")
            for selector in selectors:
                key = (selector, prop)
                if key in seen:
                    raise ValueError(f"line {n} duplicate {key}")
                seen.add(key)
            binding = BINDING.search(s)
            if binding or "#" in value:
                if not binding or binding[1] not in palette or len(re.findall(HEX, value)) != 1:
                    raise ValueError(f"line {n} invalid palette binding {s}")
                used.add(binding[1])
                line = re.sub(HEX, palette[binding[1]], line)
        else:
            raise ValueError(f"line {n} unexpected syntax {s}")
        result.append(line)
    if selectors or not seen or not palette or palette.keys() != used:
        raise ValueError(f"incomplete sheet or unused colors {palette.keys() - used}")
    return "".join(result)


def check_assets(text, directory):
    paths = re.findall(r'url\("\./(Void/[^"]+\.svg)"\)', text)
    groups = {Path(path).parts[1] for path in paths}
    if groups & {"dark", "light"}:
        if groups not in ({"dark", "shared"}, {"light", "shared"}):
            raise ValueError("unexpected theme asset mix")
    else:
        groups = {""}
    files = {p.relative_to(directory).as_posix(): p for group in groups
             for p in (directory / "Void" / group).rglob("*.svg")}
    if not paths or len(paths) != text.count("url(") or set(paths) != files.keys():
        raise ValueError(f"invalid URL or SVG mismatch {set(paths) ^ files.keys()}")
    for path in files.values():
        if ET.parse(path).getroot().tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError(f"invalid SVG {path}")
    return len(paths), len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--apply", action="store_true", help="write expanded colors to the sheet")
    args = parser.parse_args()
    path = args.sheet
    original = path.read_bytes()
    text = original.decode("utf-8").replace("\r\n", "\n")
    try:
        updated = expand(text)
        urls, icons = check_assets(updated, path.parent)
    except (ValueError, ET.ParseError) as exc:
        parser.error(str(exc))
    if updated != text:
        if not args.apply:
            parser.error("palette drift detected, use --apply to refresh colors")
        if path.read_bytes() != original:
            parser.error("sheet changed during check")
        path.write_bytes(updated.replace("\n", "\r\n" if b"\r\n" in original else "\n").encode())
        print("Applied palette")
    print(f"Void OK | {urls} references | {icons} SVGs")


if __name__ == "__main__":
    main()
