"""Keep third-party distribution notices in Windows installer/portable builds."""
import importlib.metadata
from pathlib import Path
import re
import shutil
import sys

target = Path("dist/DibuAutoShorts/THIRD_PARTY_LICENSES")
target.mkdir(parents=True, exist_ok=True)
for distribution in importlib.metadata.distributions():
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", distribution.metadata["Name"])
    for file in distribution.files or []:
        if file.name.lower().startswith(("license", "copying", "notice")):
            source = distribution.locate_file(file)
            if source.is_file():
                folder = target / name
                folder.mkdir(exist_ok=True)
                # Preserve relative hierarchy to retain multiple distinct licenses.
                relative = Path(*[part for part in file.parts if part not in {"..", "."}])
                destination = folder / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)
for source in (Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "lib/python3.12/LICENSE.txt"):
    if source.is_file():
        shutil.copyfile(source, target / "PYTHON-LICENSE.txt")
        break
else:
    raise RuntimeError("Python's license file is missing; add it before distributing this build.")
