"""Per-user settings; no account details belong in the installation directory."""
from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
from string import Formatter
import sys

VERSION = "1.0.0"


def data_directory() -> Path:
    override = os.environ.get("DIBU_SHORTS_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    return base / "DibuAutoShorts"


DATA = data_directory()
CONFIG = DATA / "settings.json"
DEFAULTS = {
    "watch_folder": "", "channel_id": "", "channel_name": "",
    "privacy": "private", "title": "{filename} #Shorts",
    "description": "A highlight from my livestream.\n#Shorts",
    "game": "", "max_seconds": 30, "layout": "fit", "made_for_kids": False,
    "use_ai": False, "ai_model": "gpt-5.4-mini", "title_suffix": "",
}
FIELDS = {"filename", "game", "date", "time"}


def validate_template(template: str) -> None:
    try:
        for _, field, spec, conversion in Formatter().parse(template):
            if field is not None and (field not in FIELDS or spec or conversion):
                raise ValueError("Use only {filename}, {game}, {date}, or {time} in templates.")
    except (ValueError, TypeError) as error:
        raise ValueError("Invalid title/description template. Use {filename}, {game}, {date}, or {time}.") from error


def validate(settings: dict, *, ready: bool = False) -> dict:
    merged = {**DEFAULTS, **settings}
    for field in ("title", "description", "game", "ai_model", "title_suffix",
                  "watch_folder", "channel_id", "channel_name"):
        if not isinstance(merged[field], str):
            raise ValueError(f"{field} must be text.")
    if merged["privacy"] not in {"private", "unlisted", "public"}:
        raise ValueError("Choose Private, Unlisted, or Public.")
    if merged["layout"] not in {"fit", "crop"}:
        raise ValueError("Choose Fit or Crop.")
    if type(merged["max_seconds"]) is not int or not 1 <= merged["max_seconds"] <= 179:
        raise ValueError("Clip length must be a whole number from 1 to 179 seconds.")
    for field in ("made_for_kids", "use_ai"):
        if type(merged[field]) is not bool:
            raise ValueError(f"{field} must be true or false.")
    if not merged["title"].strip() or len(merged["title"]) > 100 or any(c in merged["title"] for c in "<>"):
        raise ValueError("Enter a title template of 1–100 characters without < or >.")
    if len(merged["description"].encode("utf-8")) > 5000 or any(c in merged["description"] for c in "<>"):
        raise ValueError("Description must fit within 5,000 UTF-8 bytes without < or >.")
    if len(merged["title_suffix"]) > 60 or any(c in merged["title_suffix"] for c in "<>"):
        raise ValueError("Title suffix must be at most 60 characters without < or >.")
    for field in ("title", "description"):
        validate_template(merged[field])
    if merged["channel_id"] and not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", merged["channel_id"]):
        raise ValueError("Reconnect YouTube to save a valid channel ID.")
    if ready:
        if not Path(merged["watch_folder"]).is_dir() or not merged["watch_folder"]:
            raise ValueError("Choose the existing folder where OBS/Aitum saves replays.")
        if not merged["channel_id"]:
            raise ValueError("Connect YouTube first.")
    return merged


def load_settings() -> dict:
    if not CONFIG.exists():
        return DEFAULTS.copy()
    return validate(json.loads(CONFIG.read_text(encoding="utf-8-sig")))


def save_settings(settings: dict) -> dict:
    settings = validate(settings)
    DATA.mkdir(parents=True, exist_ok=True)
    temporary = CONFIG.with_suffix(".tmp")
    temporary.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(CONFIG)
    return settings


def template_metadata(source: Path, settings: dict) -> dict:
    now = datetime.now()
    values = {"filename": source.stem, "game": settings["game"],
              "date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H-%M-%S")}
    title = " ".join(settings["title"].format_map(values).split()).replace("<", "").replace(">", "")[:100]
    if not title:
        title = "Stream highlight #Shorts"
    description = settings["description"].format_map(values).replace("<", "").replace(">", "")
    description = description.encode("utf-8")[:5000].decode("utf-8", errors="ignore")
    return {"title": title, "description": description}
