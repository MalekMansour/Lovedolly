"""
Lovedolly core: games, profiles, the shared mod library, share links and launching.

Layout of the data folder (%LOCALAPPDATA%\\Lovedolly, or $LOVEDOLLY_DATA for tests):

    settings.json                         game folder overrides
    games/<game>/library/<mod id>/        every mod you added, stored once
    games/<game>/profiles/<pid>/profile.json
    games/<game>/profiles/<pid>/Mods/     what the game loads for this profile:
                                          junctions into the library + the Easy Cheats mod

Stardew is started through SMAPI with --mods-path pointing at the profile's Mods folder,
so the game's own Mods folder is never touched.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

APP_NAME = "Lovedolly"
LINK_PREFIX = "lovedolly://p/"
CHEATS_FOLDER = "LovedollyEasyCheats"
PARTNER_FOLDER = "LovedollyPartner"
OWN_FOLDERS = {CHEATS_FOLDER, PARTNER_FOLDER}
# NSFW tab switches -> the partner mod's config keys
NSFW_SWITCHES = [("partners", "Partners Mod", "PartnersEnabled"), ("kiss", "Kiss Mod", "KissEnabled"),
                 ("sex", "Sex Mod", "SexEnabled")]


def resource_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "resources"


def data_dir() -> Path:
    env = os.environ.get("LOVEDOLLY_DATA")
    if env:
        return Path(env)
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME


# ----------------------------------------------------------------- lenient JSON

def loads_lenient(text: str):
    """Parse JSON that may have a BOM, // or /* */ comments and trailing commas (common in mod manifests)."""
    text = text.lstrip("\ufeff")
    out, i, n = [], 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
        elif c == '"':
            in_str = True
            out.append(c)
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    cleaned = re.sub(r",(\s*[}\]])", r"\1", "".join(out))
    return json.loads(cleaned)


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


# ----------------------------------------------------------------- games

@dataclass
class CheatDef:
    key: str
    label: str
    desc: str
    kind: str = "toggle"          # "toggle" or "minutes"
    default: float | bool = False
    minimum: int = 0
    maximum: int = 0


@dataclass
class GameDef:
    id: str
    name: str
    steam_folder: str
    game_exe: str
    loader_exe: str
    loader_name: str
    loader_url: str
    cheats_resource: str
    partner_resource: str = ""
    poster: str = ""
    cheats: list[CheatDef] = field(default_factory=list)

    def cheat_defaults(self) -> dict:
        return {c.key: c.default for c in self.cheats}


STARDEW = GameDef(
    id="stardew",
    name="Stardew Valley",
    steam_folder="Stardew Valley",
    game_exe="Stardew Valley.exe",
    loader_exe="StardewModdingAPI.exe",
    loader_name="SMAPI",
    loader_url="https://smapi.io/",
    cheats_resource="stardew_cheats",
    partner_resource="stardew_partner",
    poster="stardew_poster.jpg",
    cheats=[
        CheatDef("InfiniteEnergy", "Infinite Energy", "Your energy bar stays full, so you never pass out from exhaustion."),
        CheatDef("InfiniteHealth", "Infinite Health", "Your health refills instantly, so monsters can't knock you out."),
        CheatDef("DayLengthMinutes", "Day length", "How many real minutes one full day (6am to 2am) lasts.",
                 kind="minutes", default=14, minimum=3, maximum=60),
        CheatDef("AutoWater", "Auto-Water Plants", "Every crop and garden pot gets watered for you, every day."),
    ],
)

GAMES: dict[str, GameDef] = {STARDEW.id: STARDEW}


def steam_libraries() -> list[Path]:
    roots = [Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")]
    libs: list[Path] = []
    for root in roots:
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            try:
                for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                    libs.append(Path(m.group(1).replace("\\\\", "\\")))
            except OSError:
                pass
        libs.append(root)
    seen, result = set(), []
    for lib in libs:
        key = str(lib).lower()
        if key not in seen:
            seen.add(key)
            result.append(lib)
    return result


class Settings:
    def __init__(self) -> None:
        self.path = data_dir() / "settings.json"
        self.data = read_json(self.path, {}) or {}

    def save(self) -> None:
        write_json(self.path, self.data)

    def game_path(self, game: GameDef) -> Path | None:
        override = (self.data.get("game_paths") or {}).get(game.id)
        if override and (Path(override) / game.game_exe).exists():
            return Path(override)
        for lib in steam_libraries():
            p = lib / "steamapps" / "common" / game.steam_folder
            if (p / game.game_exe).exists():
                return p
        for p in (Path(r"C:\Program Files (x86)\GOG Galaxy\Games") / game.steam_folder,
                  Path(r"C:\GOG Games") / game.steam_folder):
            if (p / game.game_exe).exists():
                return p
        return None

    def set_game_path(self, game: GameDef, path: Path) -> None:
        self.data.setdefault("game_paths", {})[game.id] = str(path)
        self.save()


def loader_version(game: GameDef, game_path: Path | None) -> str | None:
    """SMAPI's version, or None when it isn't installed."""
    if not game_path or not (game_path / game.loader_exe).exists():
        return None
    dll = game_path / "StardewModdingAPI.dll"
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-Item $env:P).VersionInfo.ProductVersion"],
            capture_output=True, text=True, timeout=10, env=dict(os.environ, P=str(dll)),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        return out.split("+")[0] or "installed"
    except (OSError, subprocess.SubprocessError):
        return "installed"


# ----------------------------------------------------------------- installing SMAPI

SMAPI_RELEASES_API = "https://api.github.com/repos/Pathoschild/SMAPI/releases/latest"
_SMAPI_ASSET = re.compile(r"^SMAPI-[\d.]+-installer\.zip$")
_SMAPI_HOSTS = ("https://github.com/", "https://objects.githubusercontent.com/",
                "https://release-assets.githubusercontent.com/")


def latest_smapi_release() -> tuple[str, str]:
    """(version, download url) of the official SMAPI installer zip on GitHub."""
    import urllib.request
    req = urllib.request.Request(SMAPI_RELEASES_API, headers={"User-Agent": "Lovedolly", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        release = json.loads(r.read().decode("utf-8"))
    for asset in release.get("assets") or []:
        url = str(asset.get("browser_download_url") or "")
        if _SMAPI_ASSET.match(str(asset.get("name") or "")) and url.startswith(_SMAPI_HOSTS[0]):
            return str(release.get("tag_name") or "?"), url
    raise RuntimeError("Couldn't find the SMAPI installer on its GitHub release page.")


def find_smapi_installer(root: Path) -> Path:
    hits = sorted(root.rglob("SMAPI.Installer.exe"), key=lambda p: ("windows" not in str(p).lower(), len(str(p))))
    if not hits:
        raise RuntimeError("The SMAPI download doesn't contain its Windows installer.")
    return hits[0]


def _writable(folder: Path) -> bool:
    probe = folder / ".lovedolly-write-test"
    try:
        probe.write_bytes(b"")
        probe.unlink()
        return True
    except OSError:
        return False


def _run_elevated(cmd: list[str], cwd: str) -> int:
    """Games in Program Files need admin to change: Windows asks the user for permission first."""
    ps = ("$p = Start-Process -FilePath $env:LD_EXE -ArgumentList $env:LD_ARGS -WorkingDirectory $env:LD_CWD "
          "-Verb RunAs -Wait -PassThru; exit $p.ExitCode")
    args = subprocess.list2cmdline(cmd[1:])
    env = dict(os.environ, LD_EXE=cmd[0], LD_ARGS=args, LD_CWD=cwd)
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, timeout=900,
                       capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0 and b"canceled by the user" in (r.stderr or b"").lower():
        raise RuntimeError("SMAPI needs admin permission to install into this game folder, and it was declined.")
    return r.returncode


def install_smapi(game: GameDef, game_path: Path, runner=None, downloader=None) -> str:
    """Download the latest official SMAPI and run its own installer (unattended) on game_path. Returns the version."""
    import urllib.request
    version, url = latest_smapi_release()
    tmp_root = data_dir() / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp_root) as tmp:
        zip_path = Path(tmp) / url.rsplit("/", 1)[-1]
        if downloader:
            downloader(url, zip_path)
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "Lovedolly"})
            with urllib.request.urlopen(req, timeout=60) as r:
                if not r.geturl().startswith(_SMAPI_HOSTS):
                    raise RuntimeError("The SMAPI download was redirected somewhere unexpected, so it was stopped.")
                with open(zip_path, "wb") as f:
                    shutil.copyfileobj(r, f)
        dest = (Path(tmp) / "x").resolve()
        with zipfile.ZipFile(zip_path) as zf:
            for info in zf.infolist():
                if not str((dest / info.filename).resolve()).startswith(str(dest)):
                    raise RuntimeError("The SMAPI download has unsafe file paths, so it was stopped.")
            zf.extractall(dest)
        exe = find_smapi_installer(dest)
        cmd = [str(exe), "--install", "--game-path", str(game_path), "--no-prompt"]
        # its own console window shows the progress; nothing waits for input thanks to --no-prompt
        run = runner or (_run_elevated if not _writable(game_path) else
                         (lambda c, cwd: subprocess.run(c, cwd=cwd, timeout=600,
                                                        creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0)).returncode))
        code = run(cmd, str(exe.parent))
        if code != 0:
            raise RuntimeError(f"SMAPI's installer stopped with an error (code {code}). Try closing the game and "
                               f"running it again, or install it from {game.loader_url}")
    if not (game_path / game.loader_exe).exists():
        raise RuntimeError(f"SMAPI's installer finished but {game.loader_exe} isn't in the game folder.")
    return version


# ----------------------------------------------------------------- mods

def _version_str(v) -> str:
    if isinstance(v, dict):
        parts = [str(v.get(k, 0)) for k in ("MajorVersion", "MinorVersion", "PatchVersion")]
        build = v.get("Build")
        return ".".join(parts) + (f"-{build}" if build else "")
    return str(v or "?")


@dataclass
class Dependency:
    id: str
    required: bool = True


@dataclass
class Mod:
    id: str
    name: str
    author: str
    version: str
    description: str
    folder: Path
    update_keys: list[str]
    dependencies: list[Dependency]

    @property
    def link_key(self) -> str:
        for key in self.update_keys:
            if share_url(key, self.name):
                return key
        return ""


def read_manifest(folder: Path) -> Mod | None:
    try:
        m = loads_lenient((folder / "manifest.json").read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    if not isinstance(m, dict):
        return None
    uid = str(m.get("UniqueID") or "").strip()
    if not uid:
        return None
    deps: list[Dependency] = []
    for d in m.get("Dependencies") or []:
        if isinstance(d, dict) and d.get("UniqueID"):
            deps.append(Dependency(str(d["UniqueID"]), bool(d.get("IsRequired", True))))
    cpf = m.get("ContentPackFor")
    if isinstance(cpf, dict) and cpf.get("UniqueID"):
        deps.append(Dependency(str(cpf["UniqueID"]), True))
    keys = [str(k) for k in (m.get("UpdateKeys") or []) if isinstance(k, (str, int))]
    return Mod(uid, str(m.get("Name") or uid), str(m.get("Author") or "unknown"), _version_str(m.get("Version")),
               str(m.get("Description") or ""), folder, keys, deps)


def find_mod_dirs(root: Path) -> list[Path]:
    """Same rule SMAPI uses: a folder with manifest.json is a mod; other folders are searched inside."""
    if (root / "manifest.json").is_file():
        return [root]
    found: list[Path] = []
    try:
        children = sorted(p for p in root.iterdir() if p.is_dir())
    except OSError:
        return found
    for child in children:
        if child.name.startswith(".") or child.name == "__MACOSX":
            continue
        found.extend(find_mod_dirs(child))
    return found


def safe_name(uid: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", uid)[:120] or "mod"


def share_url(update_key: str, name: str = "") -> str:
    """Turn a manifest update key (e.g. 'Nexus:1915') into a download page, or '' if unknown."""
    site, _, rest = update_key.partition(":")
    rest = rest.split("@")[0].strip()
    site = site.strip().lower()
    if site == "nexus" and rest.isdigit() and int(rest) > 0:
        return f"https://www.nexusmods.com/stardewvalley/mods/{rest}"
    if site == "moddrop" and rest.isdigit() and int(rest) > 0:
        return f"https://www.moddrop.com/stardew-valley/mods/{rest}"
    if site == "github" and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", rest):
        return f"https://github.com/{rest}/releases"
    if site == "curseforge" and rest.isdigit():
        return f"https://www.curseforge.com/projects/{rest}"
    return ""


def search_url(name: str) -> str:
    from urllib.parse import quote
    return f"https://www.nexusmods.com/stardewvalley/search/?gsearch={quote(name)}"


class Library:
    """All mods added for one game, each stored once and shared by profiles through junctions."""

    def __init__(self, game: GameDef) -> None:
        self.game = game
        self.root = data_dir() / "games" / game.id / "library"
        self.root.mkdir(parents=True, exist_ok=True)
        self.mods: dict[str, Mod] = {}
        self.refresh()

    def refresh(self) -> None:
        self.mods = {}
        for folder in sorted(p for p in self.root.iterdir() if p.is_dir()):
            mod = read_manifest(folder)
            if mod:
                self.mods[mod.id.lower()] = mod

    def get(self, uid: str) -> Mod | None:
        return self.mods.get(uid.lower())

    def import_paths(self, paths: list[Path]) -> tuple[list[Mod], list[str]]:
        """Add zips and/or folders. Returns (mods added or updated, problems)."""
        added: list[Mod] = []
        problems: list[str] = []
        for path in paths:
            try:
                if path.is_dir():
                    added.extend(self._import_tree(path, path.name, problems))
                elif path.suffix.lower() == ".zip":
                    tmp_root = data_dir() / "tmp"
                    tmp_root.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(dir=tmp_root) as tmp:
                        with zipfile.ZipFile(path) as zf:
                            dest = Path(tmp).resolve()
                            for info in zf.infolist():
                                target = (dest / info.filename).resolve()
                                if not str(target).startswith(str(dest)):
                                    raise ValueError("the zip has unsafe file paths")
                            zf.extractall(dest)
                        added.extend(self._import_tree(Path(tmp), path.name, problems))
                elif path.name.lower() == "manifest.json":
                    added.extend(self._import_tree(path.parent, path.parent.name, problems))
                else:
                    problems.append(f"{path.name}: only .zip files and folders are supported "
                                    f"(extract .rar/.7z first)")
            except (OSError, ValueError, zipfile.BadZipFile) as e:
                problems.append(f"{path.name}: {e}")
        self.refresh()
        fresh = [self.get(m.id) for m in added]
        return [m for m in fresh if m], problems

    def _import_tree(self, root: Path, label: str, problems: list[str]) -> list[Mod]:
        dirs = find_mod_dirs(root)
        if not dirs:
            problems.append(f"{label}: no manifest.json found, so this isn't a SMAPI mod")
            return []
        result = []
        for d in dirs:
            mod = read_manifest(d)
            if not mod:
                problems.append(f"{label}/{d.name}: manifest.json is missing a UniqueID")
                continue
            if mod.id.lower() == "mingo.lovedollycheats":
                continue
            dest = self.root / safe_name(mod.id)
            if dest.exists():
                try:
                    shutil.rmtree(dest)
                except OSError as e:
                    problems.append(f"{mod.name}: couldn't replace the old copy (is the game running?) {e}")
                    continue
            shutil.copytree(d, dest)
            result.append(mod)
        return result

    def remove(self, uid: str) -> None:
        mod = self.get(uid)
        if mod and mod.folder.parent == self.root:
            shutil.rmtree(mod.folder)
        self.refresh()


# ----------------------------------------------------------------- profiles

class Profile:
    def __init__(self, game: GameDef, folder: Path, data: dict) -> None:
        self.game = game
        self.folder = folder
        self.data = data
        self.data.setdefault("mods", {})
        self.data.setdefault("wanted", [])
        self.data.setdefault("cheats_enabled", True)
        cheats = game.cheat_defaults()
        cheats.update(self.data.get("cheats") or {})
        self.data["cheats"] = cheats

    # basic fields
    @property
    def id(self) -> str:
        return self.folder.name

    @property
    def name(self) -> str:
        return self.data.get("name") or "Profile"

    @name.setter
    def name(self, value: str) -> None:
        self.data["name"] = value.strip()[:60] or "Profile"

    @property
    def mods_dir(self) -> Path:
        return self.folder / "Mods"

    @property
    def cheats(self) -> dict:
        return self.data["cheats"]

    def save(self) -> None:
        self.data["updated"] = time.time()
        write_json(self.folder / "profile.json", self.data)

    def is_on(self, uid: str) -> bool:
        return bool(self.data["mods"].get(uid.lower()))

    def set_mod(self, uid: str, on: bool) -> None:
        self.data["mods"][uid.lower()] = bool(on)
        self.data["wanted"] = [w for w in self.data["wanted"] if w.get("id", "").lower() != uid.lower()]

    def enabled_ids(self, library: Library) -> list[str]:
        return [uid for uid, on in self.data["mods"].items() if on and library.get(uid)]

    def cheats_on_count(self) -> int:
        if not self.data["cheats_enabled"]:
            return 0
        n = 0
        for c in self.game.cheats:
            v = self.cheats.get(c.key, c.default)
            n += (v != c.default) if c.kind == "minutes" else bool(v)
        return n

    def resolve_wanted(self, library: Library) -> bool:
        """Mods from a shared link that are now in the library get switched on."""
        changed = False
        still = []
        for w in self.data["wanted"]:
            if library.get(str(w.get("id", ""))):
                self.data["mods"][str(w["id"]).lower()] = True
                changed = True
            else:
                still.append(w)
        self.data["wanted"] = still
        return changed

    def missing_dependencies(self, library: Library) -> dict[str, list[str]]:
        """For each enabled mod, required mods that aren't on in this profile (by id)."""
        enabled = {u.lower() for u in self.enabled_ids(library)}
        enabled.add("mingo.lovedollycheats")
        result: dict[str, list[str]] = {}
        for uid in enabled:
            mod = library.get(uid)
            if not mod:
                continue
            gaps = [d.id for d in mod.dependencies if d.required and d.id.lower() not in enabled
                    and not d.id.lower().startswith("smapi.")]
            if gaps:
                result[uid] = gaps
        return result

    # ------------------------------------------------ sync into the Mods folder
    def sync(self, library: Library) -> list[str]:
        """Make the profile's Mods folder match its settings. Returns problems (usually none)."""
        problems: list[str] = []
        mods_dir = self.mods_dir
        mods_dir.mkdir(parents=True, exist_ok=True)
        want = {safe_name(library.get(u).id): library.get(u).folder for u in self.enabled_ids(library)}

        for entry in list(mods_dir.iterdir()):
            if entry.name in OWN_FOLDERS:
                continue
            if os.path.isjunction(entry):
                target = want.get(entry.name)
                try:
                    same = target is not None and os.path.samefile(entry, target)
                except OSError:
                    same = False
                if not same:
                    try:
                        os.rmdir(entry)  # removes the link only, never the library copy
                    except OSError as e:
                        problems.append(f"couldn't unlink {entry.name}: {e}")
                else:
                    want.pop(entry.name)

        import _winapi
        for name, target in want.items():
            link = mods_dir / name
            if link.exists() or os.path.isjunction(link):
                problems.append(f"{name}: a non-Lovedolly folder is in the way")
                continue
            try:
                _winapi.CreateJunction(str(target), str(link))
            except OSError as e:
                problems.append(f"couldn't link {name}: {e}")

        problems += self._sync_cheats()
        problems += self.sync_partner()
        return problems

    @staticmethod
    def _install_own_mod(src: Path, dst: Path, cfg: dict, label: str) -> list[str]:
        """Copy one of Lovedolly's own mods into the profile and write its config.json (only when changed)."""
        if not src.is_dir():
            return [f"the {label} mod is missing from Lovedolly's install"]
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.rglob("*"):
            if not f.is_file():
                continue
            target = dst / f.relative_to(src)
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists() or target.read_bytes() != f.read_bytes():
                    shutil.copy2(f, target)
            except OSError:
                pass  # the game has the dll open; the current copy keeps working
        text = json.dumps(cfg, indent=2)
        cfg_path = dst / "config.json"
        try:
            if not cfg_path.exists() or cfg_path.read_text(encoding="utf-8") != text:
                cfg_path.write_text(text, encoding="utf-8")
        except OSError as e:
            return [f"couldn't save {label} settings: {e}"]
        return []

    def _sync_cheats(self) -> list[str]:
        cfg = {"Enabled": bool(self.data["cheats_enabled"])}
        for c in self.game.cheats:
            v = self.cheats.get(c.key, c.default)
            cfg[c.key] = float(v) if c.kind == "minutes" else bool(v)
        return self._install_own_mod(resource_dir() / self.game.cheats_resource, self.mods_dir / CHEATS_FOLDER,
                                     cfg, "Easy Cheats")

    @property
    def nsfw(self) -> dict:
        """NSFW tab switches: partners / kiss / sex (all off until turned on)."""
        current = self.data.get("nsfw") if isinstance(self.data.get("nsfw"), dict) else {}
        self.data["nsfw"] = {key: bool(current.get(key, False)) for key, _, _ in NSFW_SWITCHES}
        return self.data["nsfw"]

    def sync_partner(self) -> list[str]:
        """The partner mod stays in the folder once added (it keeps your pairing there); switches go in its config."""
        if not self.game.partner_resource:
            return []
        dst = self.mods_dir / PARTNER_FOLDER
        nsfw = self.nsfw
        if not any(nsfw.values()) and not dst.exists():
            return []
        cfg = {cfg_key: nsfw[key] for key, _, cfg_key in NSFW_SWITCHES}
        cfg.update({"KissKey": "K", "SexKey": "L"})
        return self._install_own_mod(resource_dir() / self.game.partner_resource, dst, cfg, "Partner")

    # ------------------------------------------------ sharing
    def share_link(self, library: Library) -> str:
        mods = []
        for uid in self.enabled_ids(library):
            m = library.get(uid)
            mods.append([m.id, m.name, m.version, m.link_key])
        for w in self.data["wanted"]:
            mods.append([w.get("id", ""), w.get("name", ""), w.get("version", ""), w.get("key", "")])
        payload = {"v": 1, "g": self.game.id, "n": self.name, "ce": bool(self.data["cheats_enabled"]),
                   "c": self.cheats, "m": mods, "x": self.nsfw}
        raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        data = base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode("ascii").rstrip("=")
        return LINK_PREFIX + data


def decode_link(text: str) -> dict:
    """Parse a Lovedolly link (or the text around it). Raises ValueError when it isn't one."""
    text = (text or "").strip()
    m = re.search(r"lovedolly://p/([A-Za-z0-9_\-]+)", text)
    data = m.group(1) if m else re.sub(r"\s+", "", text)
    if not data or not re.fullmatch(r"[A-Za-z0-9_\-]+", data) or len(data) > 200_000:
        raise ValueError("That doesn't look like a Lovedolly profile link.")
    try:
        raw = zlib.decompress(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)), bufsize=65536)
        if len(raw) > 2_000_000:
            raise ValueError
        payload = json.loads(raw.decode("utf-8"))
    except Exception:
        raise ValueError("That link is damaged or incomplete. Make sure you copied all of it.")
    if not isinstance(payload, dict) or payload.get("g") not in GAMES:
        raise ValueError("That link is for a game Lovedolly doesn't support yet.")
    game = GAMES[payload["g"]]
    cheats_in = payload.get("c") if isinstance(payload.get("c"), dict) else {}
    cheats = game.cheat_defaults()
    for c in game.cheats:
        v = cheats_in.get(c.key)
        if c.kind == "minutes" and isinstance(v, (int, float)) and not isinstance(v, bool):
            cheats[c.key] = max(c.minimum, min(c.maximum, round(float(v))))
        elif c.kind == "toggle" and isinstance(v, bool):
            cheats[c.key] = v
    mods = []
    for item in (payload.get("m") or [])[:1000]:
        if isinstance(item, list) and len(item) >= 4 and all(isinstance(x, str) for x in item[:4]) and item[0]:
            mods.append({"id": item[0][:200], "name": item[1][:200] or item[0][:200],
                         "version": item[2][:40], "key": item[3][:200]})
    nsfw_in = payload.get("x") if isinstance(payload.get("x"), dict) else {}
    return {"game": game, "name": str(payload.get("n") or "Shared profile")[:60],
            "cheats_enabled": bool(payload.get("ce", True)), "cheats": cheats, "mods": mods,
            "nsfw": {key: nsfw_in.get(key) is True for key, _, _ in NSFW_SWITCHES}}


class Profiles:
    def __init__(self, game: GameDef) -> None:
        self.game = game
        self.root = data_dir() / "games" / game.id / "profiles"
        self.root.mkdir(parents=True, exist_ok=True)

    def all(self) -> list[Profile]:
        items = []
        for folder in self.root.iterdir():
            data = read_json(folder / "profile.json")
            if isinstance(data, dict):
                items.append(Profile(self.game, folder, data))
        return sorted(items, key=lambda p: p.data.get("created", 0))

    def unique_name(self, name: str) -> str:
        names = {p.name.lower() for p in self.all()}
        base, n, result = name.strip() or "Profile", 2, name.strip() or "Profile"
        while result.lower() in names:
            result = f"{base} ({n})"
            n += 1
        return result

    def create(self, name: str, data: dict | None = None) -> Profile:
        folder = self.root / uuid.uuid4().hex[:10]
        body = dict(data or {})
        body["name"] = self.unique_name(name)[:60]
        body["created"] = time.time()
        p = Profile(self.game, folder, body)
        p.save()
        return p

    def duplicate(self, profile: Profile) -> Profile:
        data = json.loads(json.dumps(profile.data))
        return self.create(f"{profile.name} copy", data)

    def delete(self, profile: Profile) -> None:
        mods_dir = profile.mods_dir
        if mods_dir.is_dir():
            for entry in list(mods_dir.iterdir()):
                if os.path.isjunction(entry):
                    os.rmdir(entry)  # never follow links into the library
        shutil.rmtree(profile.folder)

    def import_link(self, parsed: dict, library: Library) -> Profile:
        mods, wanted = {}, []
        for m in parsed["mods"]:
            if library.get(m["id"]):
                mods[m["id"].lower()] = True
            else:
                wanted.append(m)
        return self.create(parsed["name"], {"mods": mods, "wanted": wanted,
                                            "cheats": parsed["cheats"], "cheats_enabled": parsed["cheats_enabled"],
                                            "nsfw": parsed.get("nsfw", {})})


# ----------------------------------------------------------------- launching

def launch(game: GameDef, game_path: Path, profile: Profile, library: Library) -> subprocess.Popen:
    problems = profile.sync(library)
    if any("missing from Lovedolly" in p for p in problems):
        raise RuntimeError(problems[0])
    exe = game_path / game.loader_exe
    if not exe.exists():
        raise RuntimeError(f"{game.loader_name} isn't installed in {game_path}.")
    return subprocess.Popen([str(exe), "--mods-path", str(profile.mods_dir)], cwd=str(game_path))


# ----------------------------------------------------------------- link protocol

def register_protocol(exe: Path) -> None:
    """Make lovedolly:// links open this app (per-user, no admin needed)."""
    import winreg
    base = r"Software\Classes\lovedolly"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "URL:Lovedolly Profile")
        winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\DefaultIcon") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{exe}",0')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\shell\open\command") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{exe}" "%1"')
