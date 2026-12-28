"""Choose a safe output file name for a download."""

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10)}


def safe_filename(url: str, server_name: str = "") -> str:
    name = server_name or unquote(urlsplit(url).path)
    # The name comes from the server, so never let it choose a folder.
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r'[<>:"|?*\x00-\x1f]', "_", name).strip(" .")[:180]
    if not name:
        return "download.bin"
    if name.split(".")[0].upper() in RESERVED:
        name = "_" + name
    return name


def _partial_url(path: Path):
    """The link a half-finished download at this path belongs to, if any."""
    try:
        manifest = Path(str(path) + ".netfuse_temp") / "manifest.json"
        return json.loads(manifest.read_text(encoding="utf-8")).get("url")
    except (OSError, ValueError):
        return None


def output_path_for(folder, filename: str, url: str = "") -> Path:
    """
    Never overwrite a finished file or another link's partial download.
    The same link gets the same path back, so it resumes.
    """
    folder = Path(folder)
    stem, suffix = Path(filename).stem, Path(filename).suffix
    candidate = folder / filename
    number = 1
    while candidate.exists() or _partial_url(candidate) not in (None, url):
        candidate = folder / f"{stem} ({number}){suffix}"
        number += 1
    return candidate
