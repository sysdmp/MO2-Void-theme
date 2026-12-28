"""Build the MO2 payload from verified theme outputs."""
import os
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_void import render

helper = "plugins/Void-theme.py"
files = {"stylesheets/" + name: data for name, data in render().items()}
files[helper] = (ROOT / helper).read_bytes()
files["stylesheets/Void/LICENSE"] = (ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n")
match = re.search(rb"mobase\.VersionInfo\((\d+), (\d+), (\d+)\)", files[helper])
version = ".".join(part.decode() for part in match.groups())
tag = "v" + version
if os.getenv("GITHUB_REF_TYPE") == "tag" and os.environ["GITHUB_REF_NAME"] != tag:
    raise SystemExit(f"Expected tag {tag}")
repo = os.getenv("GITHUB_REPOSITORY", "sysdmp/MO2-Void-theme")
archive = Path(sys.argv[1]) / f"MO2-Void-theme-{version}.zip"
archive.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(archive, "w") as package:
    for name, data in sorted(files.items()):
        if not name.endswith("/LICENSE") and (ROOT / name).read_bytes() != data:
            raise SystemExit(f"Stale asset {name}")
        package.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
with ZipFile(archive) as package:
    if package.namelist() != sorted(files) or any(package.read(k) != v for k, v in files.items()):
        raise SystemExit("Release archive verification failed")
archive.with_suffix(".zip.meta").write_text(
    f"""[General]
directURL=https://github.com/{repo}/releases/download/{tag}/{archive.name}
version={version}
modName=Void Theme
removed=false
installed=false
uninstalled=false
""", encoding="utf-8", newline="\n"
)
print(archive, len(files), "files")
