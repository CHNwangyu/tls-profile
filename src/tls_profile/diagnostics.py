"""Read-only diagnostics for the scoped transport."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from .headers import _ua_platforms
from .profiles import _profile_metadata, validate_profile


def profile_info(profile: str) -> dict[str, object]:
    """Return a caller-owned snapshot of profile references, not a live measurement."""
    name = validate_profile(profile)
    row = _profile_metadata()[name]
    h2 = row.get("expected_h2")
    return {
        "profile": name,
        "engine": row["engine"],
        "ja3": row.get("expected_ja3"),
        "ja4": row.get("expected_ja4"),
        "h2": h2,
        "h2_hash": hashlib.md5(str(h2).encode("ascii"), usedforsecurity=False).hexdigest() if h2 else None,
        "alpn": list(row["alpn"]),
        "tls_min": row["min_version"],
        "tls_max": row["max_version"],
        "platforms": _ua_platforms(name),
    }


def _module_path(module: object) -> str | None:
    # Built-in modules (notably _ssl in standalone CPython) have no file.
    path = getattr(module, "__file__", None)
    return str(Path(path).resolve()) if path else None


def diagnostics() -> dict[str, object]:
    """Report global patch state and versions of loaded dependencies."""
    import requests
    import urllib3
    from .patch import _patch_snapshot

    ssl_module = sys.modules.get("ssl")
    native_ssl_module = sys.modules.get("_ssl")
    private_ssl_module = sys.modules.get("tls_profile._tls_profile_ssl")
    bridge_module = sys.modules.get("tls_profile._native_bridge")
    profile_control = getattr(bridge_module, "_PROFILE_CONTROL", None)
    try:
        import h2

        h2_version = h2.__version__
    except ImportError:
        h2_version = None
    selected_profile, config = _patch_snapshot()
    custom = None
    if config is not None:
        # These are configured bounds, not a measurement of a live connection.
        versions = {0x0303: "1.2", 0x0304: "1.3"}
        custom = {
            "base": config.base,
            "tls_min": versions[config.tls_min],
            "tls_max": versions[config.tls_max],
            "alpn": list(config.alpn),
        }
        if config.base is None:
            custom["name"] = config.name
            if config.native_profile is not None:
                # Multiple presets can share the same policy. There is no
                # uniquely identifiable source name in an exported object.
                custom["native_policy"] = "historical"
    return {
        "python": sys.version,
        "requests": {
            "version": requests.__version__,
            "file": str(Path(requests.__file__).resolve()),
        },
        "urllib3": {
            "version": urllib3.__version__,
            "file": str(Path(urllib3.__file__).resolve()),
        },
        "ssl": {
            "loaded": ssl_module is not None,
            "file": _module_path(ssl_module),
        },
        "_ssl": {
            "loaded": native_ssl_module is not None,
            "file": _module_path(native_ssl_module),
        },
        "native_openssl": {
            "loaded": private_ssl_module is not None,
            "version": getattr(private_ssl_module, "OPENSSL_VERSION", None),
            "file": getattr(private_ssl_module, "__file__", None),
        },
        "native_profile_control": {
            "loaded": profile_control is not None,
            "file": getattr(profile_control, "_name", None),
        },
        "h2": {
            "available": h2_version is not None,
            "version": h2_version,
        },
        "active_profile": selected_profile,
        "custom_config": custom,
        "patched": selected_profile is not None,
    }
