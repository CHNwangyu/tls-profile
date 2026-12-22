"""Public profile names and validation."""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
from secrets import choice
from types import MappingProxyType
from typing import Mapping

from ._templates import _TLSConfig, _parse_config


_PROFILE_FILE = Path(__file__).with_name("PROFILES.txt")
_METADATA_FILE = Path(__file__).with_name("PROFILE_METADATA.json")


@lru_cache(maxsize=1)
def _profile_engines() -> Mapping[str, str]:
    profiles: dict[str, str] = {}
    for line in _PROFILE_FILE.read_text(encoding="utf-8").splitlines():
        name, separator, engine = line.partition(":")
        if not separator:
            continue
        profile = name.strip()
        runtime_engine = engine.strip()
        if profile and runtime_engine:
            profiles[profile] = runtime_engine
    if not profiles:
        raise RuntimeError(f"No profiles found in {_PROFILE_FILE}")
    return MappingProxyType(profiles)


def available_profiles() -> dict[str, str]:
    """Return a caller-owned profile map that cannot mutate library state."""
    return dict(_profile_engines())


def validate_profile(profile: str) -> str:
    if not isinstance(profile, str) or not profile.strip():
        raise ValueError("profile must be a non-empty string")
    value = profile.strip().lower()
    if value not in _profile_engines():
        raise ValueError(f"unknown TLS profile: {value!r}")
    return value


@lru_cache(maxsize=1)
def _profile_metadata() -> dict[str, dict[str, object]]:
    data = json.loads(_METADATA_FILE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise RuntimeError(f"Invalid profile metadata: {_METADATA_FILE}")
    expected_profiles = set(_profile_engines())
    if set(data) != expected_profiles:
        raise RuntimeError("Profile metadata does not match PROFILES.txt")

    for name, row in data.items():
        if not isinstance(row, dict):
            raise RuntimeError(f"Invalid metadata row for {name!r}")
        if row.get("engine") != _profile_engines()[name]:
            raise RuntimeError(f"Runtime engine mismatch for {name!r}")
        alpn = row.get("alpn")
        if not isinstance(alpn, list) or any(
            not isinstance(protocol, str) for protocol in alpn
        ):
            raise RuntimeError(f"Invalid ALPN metadata for {name!r}")
        if len(set(alpn)) != len(alpn):
            raise RuntimeError(f"Duplicate ALPN protocol for {name!r}")
        if row.get("min_version") not in {"1.2", "1.3"}:
            raise RuntimeError(f"Invalid minimum TLS version for {name!r}")
        if row.get("max_version") not in {"1.2", "1.3"}:
            raise RuntimeError(f"Invalid maximum TLS version for {name!r}")
        if row["min_version"] > row["max_version"]:
            raise RuntimeError(f"Inverted TLS version range for {name!r}")
    return data


def _random_profile(previous: str | None) -> str:
    """Select a browser template, skipping aliases of the last JA4 baseline."""
    metadata = _profile_metadata()
    last_ja4 = metadata[previous].get("expected_ja4") if previous else None
    candidates = [
        name for name, row in metadata.items()
        if name.startswith(("chrome", "edge", "firefox", "safari"))
        and row.get("expected_ja4")
        and row["expected_ja4"] != last_ja4
    ]
    if not candidates:
        raise RuntimeError("no distinct browser profile is available")
    return choice(candidates)


def profile_metadata() -> dict[str, dict[str, object]]:
    """Return a caller-owned snapshot with the original JSON data types."""
    return deepcopy(_profile_metadata())


def alpn_for_profile(profile: str) -> tuple[str, ...]:
    profile = validate_profile(profile)
    values = _profile_metadata()[profile].get("alpn", [])
    if not isinstance(values, list):
        raise RuntimeError(f"Invalid ALPN metadata for {profile!r}")
    return tuple(str(item) for item in values)


def h2_profile_for_profile(profile: str) -> str | None:
    profile = validate_profile(profile)
    value = _profile_metadata()[profile].get("h2_profile")
    return str(value) if value else None


_TLS_VERSIONS = {"1.2": 0x303, "1.3": 0x304}


def tls_version_range(profile: str) -> tuple[int, int]:
    profile = validate_profile(profile)
    metadata = _profile_metadata()[profile]
    return _TLS_VERSIONS[metadata["min_version"]], _TLS_VERSIONS[metadata["max_version"]]
