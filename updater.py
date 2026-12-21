"""
Self-updates for Lovedolly.

The installed app knows one link (resources/update.json -> "feed"): the shared Lovedolly-Setup.exe itself.
Every setup ends with a 512-byte trailer (added by build_app.py) holding its version, size and sha256, so
checking only reads those last 512 bytes, and publishing an update = uploading the new setup over the old one.
(A version.json link also works: {"version", "url", "sha256", "size", "notes"}.)
When that version is newer, the app offers an Update button. It downloads the setup, checks its
sha256 (a half-synced or broken file is ignored until it's complete), then runs it with --update,
which installs over the old copy and reopens Lovedolly. Profiles and mods are never touched.

OneDrive and Dropbox share links are turned into direct-download links automatically.
"""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse, urlencode, parse_qsl, urlunparse

import core
from setup_core import VERSION

UA = {"User-Agent": f"Lovedolly/{VERSION}"}


def feed_url() -> str:
    try:
        return str(json.loads((core.resource_dir() / "update.json").read_text("utf-8")).get("feed") or "")
    except (OSError, ValueError):
        return ""


def direct_url(link: str) -> str:
    """A share link from OneDrive or Dropbox -> a link that returns the file itself."""
    link = link.strip()
    host = (urlparse(link).hostname or "").lower()
    if host in ("1drv.ms", "onedrive.live.com") or host.endswith(".1drv.ms"):
        token = base64.urlsafe_b64encode(link.encode("utf-8")).decode("ascii").rstrip("=")
        return f"https://api.onedrive.com/v1.0/shares/u!{token}/root/content"
    if host.endswith("dropbox.com"):
        u = urlparse(link)
        q = dict(parse_qsl(u.query))
        q["dl"] = "1"
        return urlunparse(u._replace(query=urlencode(q)))
    return link


def parse_version(v: str) -> tuple[int, ...]:
    parts = []
    for piece in str(v).strip().split("."):
        digits = "".join(c for c in piece if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def newer(remote: str, local: str = VERSION) -> bool:
    return parse_version(remote) > parse_version(local)


def _get(url: str, timeout: int = 20):
    return urllib.request.urlopen(urllib.request.Request(direct_url(url), headers=UA), timeout=timeout)


TRAILER_SIZE = 512
TRAILER_MARK = b"#LOVEDOLLY-UPDATE#"


def make_trailer(setup_bytes: bytes, version: str, notes: str = "") -> bytes:
    info = {"version": version, "size": len(setup_bytes), "sha256": hashlib.sha256(setup_bytes).hexdigest(),
            "notes": notes[:300]}
    raw = TRAILER_MARK + json.dumps(info, ensure_ascii=True).encode("ascii")
    if len(raw) > TRAILER_SIZE:
        raise ValueError("update notes are too long")
    return raw.ljust(TRAILER_SIZE, b" ")


def read_trailer(tail: bytes) -> dict | None:
    i = tail.rfind(TRAILER_MARK)
    if i < 0:
        return None
    try:
        info = json.loads(tail[i + len(TRAILER_MARK):].decode("ascii").strip())
    except ValueError:
        return None
    return info if isinstance(info, dict) and info.get("version") and info.get("sha256") else None


def check(feed: str | None = None) -> dict | None:
    """Returns the update info if a newer Lovedolly is published, otherwise None."""
    feed = feed if feed is not None else feed_url()
    if not feed:
        return None
    if urlparse(feed).path.lower().endswith(".json"):
        with _get(feed) as r:
            info = json.loads(r.read().decode("utf-8-sig"))
        if not isinstance(info, dict) or not info.get("url") or not info.get("sha256"):
            return None
    else:
        # only the last 512 bytes of the shared setup
        req = urllib.request.Request(direct_url(feed), headers=dict(UA, Range=f"bytes=-{TRAILER_SIZE}"))
        with urllib.request.urlopen(req, timeout=20) as r:
            if r.status != 206:   # the host ignored the range: don't pull 70+ MB just to check
                return None
            info = read_trailer(r.read(TRAILER_SIZE * 2))
        if not info:
            return None
        info["url"] = feed
    return info if newer(str(info.get("version", "0"))) else None


def download(info: dict, progress=None) -> Path:
    """Downloads the new setup into Lovedolly's temp folder and checks it. progress(fraction)."""
    tmp = core.data_dir() / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    dest = tmp / f"Lovedolly-Setup-{'.'.join(map(str, parse_version(info['version'])))}.exe"
    part = dest.with_suffix(".part")
    want = str(info["sha256"]).lower()
    checked = int(info.get("size") or 0)   # the hash covers the setup without its trailer
    h = hashlib.sha256()
    with _get(info["url"], timeout=60) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or checked or 0)
        got = 0
        while chunk := r.read(1 << 16):
            f.write(chunk)
            h.update(chunk[:max(0, checked - got)] if checked else chunk)
            got += len(chunk)
            if progress and total:
                progress(min(got / total, 1.0))
    if (checked and got < checked) or h.hexdigest() != want:
        part.unlink(missing_ok=True)
        raise RuntimeError("The update isn't fully uploaded yet. Try again in a few minutes.")
    part.replace(dest)
    return dest


def apply(setup: Path) -> None:
    """Starts the downloaded setup in update mode. The caller should quit right after."""
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen([str(setup), "--update"], cwd=str(setup.parent), creationflags=flags, close_fds=True)


def cleanup() -> None:
    """Removes downloaded setups from earlier updates."""
    tmp = core.data_dir() / "tmp"
    for f in list(tmp.glob("Lovedolly-Setup-*")) if tmp.exists() else []:
        try:
            f.unlink()
        except OSError:
            pass
