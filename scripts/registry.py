#!/usr/bin/env python3
"""Build a static AniWatch catalog from a directory of packages."""
import argparse
import base64
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import tomllib

HOST_RE = re.compile(r"^[a-z0-9.-]{1,253}$")
ENV_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
BG_FILE_RE = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9._-]{0,127}$")
MAX_BG_BYTES = 4 << 20


def validate_bg_image(name: str, data: bytes) -> None:
    if (
        not BG_FILE_RE.match(name)
        or ".." in name
        or not name.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    ):
        raise ValueError(f"Invalid background filename: {name}")
    if not data or len(data) > MAX_BG_BYTES:
        raise ValueError(f"Background image {name} must be 1..={MAX_BG_BYTES} bytes")
    lower = name.lower()
    if lower.endswith((".jpg", ".jpeg")):
        ok = data.startswith(b"\xff\xd8\xff")
    elif lower.endswith(".png"):
        ok = data.startswith(b"\x89PNG\r\n\x1a\n")
    else:
        ok = len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if not ok:
        raise ValueError(f"Invalid image header for {name}")


def validate_host(host: str) -> None:
    if (
        not HOST_RE.match(host)
        or "." not in host
        or host.startswith(".")
        or host.endswith(".")
        or ".." in host
        or host == "localhost"
        or host.endswith((".localhost", ".local", ".internal"))
    ):
        raise ValueError(f"Invalid network host: {host}")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError(f"IP addresses are forbidden in permissions: {host}")
    for label in host.split("."):
        if not label or len(label) > 63 or label.startswith("-") or label.endswith("-"):
            raise ValueError(f"Invalid domain label in {host}")


def validate_manifest(data: dict, is_plugin: bool) -> None:
    tags = data.get("tags")
    if tags is not None:
        if not isinstance(tags, list) or len(tags) > 10 or not all(isinstance(t, str) and 1 <= len(t.strip()) <= 24 for t in tags):
            raise ValueError("tags must be a list of up to 10 short strings")
    icon_color = data.get("icon_color")
    if icon_color is not None:
        if not isinstance(icon_color, str) or not re.match(r"^#[0-9A-Fa-f]{6}$", icon_color.strip()):
            raise ValueError(f"Invalid icon_color: {icon_color}")
    if not is_plugin:
        bg = data.get("background")
        if bg is not None:
            if not isinstance(bg, dict):
                raise ValueError("[background] must be a table")
            extra = set(bg) - {"file", "fit", "opacity", "overlay"}
            if extra:
                raise ValueError(f"Unknown [background] fields: {sorted(extra)}")
            if not isinstance(bg.get("file"), str):
                raise ValueError("background.file must be a string")
        return
    kind = data.get("kind", "playback")
    if kind not in ("playback", "source", "manga-source", "video-source"):
        raise ValueError(f"Unsupported plugin kind: {kind}")
    perms = data.get("permissions")
    if kind == "playback":
        if perms is not None:
            raise ValueError("permissions are only allowed for kind = 'source' or 'video-source'")
        return
    if not isinstance(perms, dict):
        raise ValueError("kind = 'source' / 'video-source' requires a [permissions] table")
    allowed_keys = {"network_hosts", "api_host", "api_path_prefix", "api_key_env", "base_url", "adult"}
    extra = set(perms) - allowed_keys
    if extra:
        raise ValueError(f"Unknown permissions fields: {sorted(extra)}")
    hosts = perms.get("network_hosts")
    if not isinstance(hosts, list) or not (1 <= len(hosts) <= 16) or len(set(hosts)) != len(hosts):
        raise ValueError("network_hosts must be 1..=16 unique hostnames")
    for h in hosts:
        if not isinstance(h, str):
            raise ValueError("network_hosts entries must be strings")
        validate_host(h)
    api_host = perms.get("api_host")
    if api_host is not None:
        if not isinstance(api_host, str) or api_host not in hosts:
            raise ValueError("api_host must be listed in network_hosts")
    prefix = perms.get("api_path_prefix")
    if prefix is not None:
        if (
            not isinstance(prefix, str)
            or not prefix.startswith("/api/")
            or prefix.endswith("/")
            or len(prefix) > 64
            or ".." in prefix
            or any(ch in prefix for ch in "\\?#\r\n\t ")
        ):
            raise ValueError("api_path_prefix must start with /api/ and have no trailing /")
    env_name = perms.get("api_key_env")
    if env_name is not None:
        if not isinstance(env_name, str) or not ENV_RE.match(env_name):
            raise ValueError("Invalid api_key_env name")
        if api_host is None or prefix is None:
            raise ValueError("api_key_env requires explicit api_host and api_path_prefix")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
packages, ids = [], set()
for path in sorted(args.directory.iterdir()):
    if not path.is_dir():
        continue
    plugin = (path / "plugin.toml").is_file()
    raw = (path / ("plugin.toml" if plugin else "theme.toml")).read_bytes()
    wasm = (path / "plugin.wasm").read_bytes() if plugin else b""
    manifest = raw.decode("utf8")
    parsed = tomllib.loads(manifest)
    try:
        validate_manifest(parsed, plugin)
    except ValueError as exc:
        parser.error(f"Invalid manifest in {path.name}: {exc}")
    bg_bytes = b""
    if not plugin and isinstance(parsed.get("background"), dict):
        bg_name = parsed["background"]["file"]
        bg_path = path / bg_name
        if not bg_path.is_file() or bg_path.is_symlink():
            parser.error(f"Missing or invalid background file {bg_name} in {path.name}")
        bg_bytes = bg_path.read_bytes()
        try:
            validate_bg_image(bg_name, bg_bytes)
        except ValueError as exc:
            parser.error(f"Invalid background in {path.name}: {exc}")
    key = parsed["id"]
    if key in ids or len(raw) > 65536 or len(wasm) > 4 << 20:
        parser.error(f"Duplicate or oversized package {key}")
    ids.add(key)
    entry = dict(
        manifest=manifest,
        sha256=hashlib.sha256(raw + wasm + bg_bytes).hexdigest(),
    )
    if plugin:
        entry["wasm"] = base64.b64encode(wasm).decode("ascii")
    if bg_bytes:
        entry["background"] = base64.b64encode(bg_bytes).decode("ascii")
    packages.append(entry)
data = json.dumps(dict(schema_version=1, packages=packages), ensure_ascii=False).encode()
if len(data) > 16 << 20 or len(packages) > 128:
    parser.error("Catalog exceeds 16 MiB or 128 packages")
args.output.write_bytes(data)
