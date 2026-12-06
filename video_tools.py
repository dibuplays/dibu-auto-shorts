"""Download video tools for this user without changing system PATH."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import shutil
import tempfile
from urllib.request import urlopen
import zipfile

from app_config import DATA

FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"


def install_video_tools(report=print) -> None:
    tools = DATA / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ffmpeg-", dir=DATA) as tmp:
        archive = Path(tmp) / "ffmpeg.zip"
        report("Downloading the FFmpeg checksum…")
        with urlopen(FFMPEG_URL + ".sha256", timeout=30) as response:
            checksum_text = response.read(4096).decode("ascii")
        match = re.search(r"\b[a-fA-F0-9]{64}\b", checksum_text)
        if not match:
            raise ValueError("FFmpeg's publisher did not return a valid SHA-256 checksum.")
        report("Downloading video tools (about 120 MB). Please keep the app open…")
        digest = hashlib.sha256()
        with urlopen(FFMPEG_URL, timeout=120) as response, archive.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != match.group().lower():
            raise ValueError("FFmpeg checksum mismatch. Nothing was installed. Try again.")
        with zipfile.ZipFile(archive) as bundle:
            binaries = {}
            for name in ("ffmpeg.exe", "ffprobe.exe"):
                candidates = [n for n in bundle.namelist() if n.endswith("/bin/" + name)]
                if len(candidates) != 1:
                    raise ValueError("Unexpected FFmpeg archive contents.")
                binaries[name] = candidates[0]
            # Copy only the two named executables; never extract arbitrary archive paths.
            for name, member in binaries.items():
                target = tools / (name + ".tmp")
                with bundle.open(member) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
                target.replace(tools / name)
            for member in bundle.namelist():
                leaf = Path(member).name
                if leaf.lower() in {"license", "license.txt", "readme.txt", "readme.md"}:
                    (tools / leaf).write_bytes(bundle.read(member))
        (tools / "download-source.txt").write_text(
            f"Downloaded from {FFMPEG_URL}\nSHA-256: {digest.hexdigest()}\n"
            "Publisher and source links: https://www.gyan.dev/ffmpeg/builds/\n",
            encoding="utf-8",
        )
    report("Video tools installed. No PATH changes needed.")
