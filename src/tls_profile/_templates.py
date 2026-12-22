"""Validation and immutable transport settings shared by names and mappings."""
from __future__ import annotations

import json
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple


@lru_cache(maxsize=1)
def _templates():
    from .profiles import _profile_metadata
    rows = json.loads(Path(__file__).with_name("TLS_TEMPLATES.json").read_text(encoding="utf-8"))
    meta = _profile_metadata()
    if rows.keys() != meta.keys():
        raise RuntimeError("TLS template names differ from PROFILE_METADATA")
    for name, row in rows.items():
        ref = meta[name]
        if (row["base"] != name or row["alpn"] != ref["alpn"]
                or row["tls_min"] != ref["min_version"] or row["tls_max"] != ref["max_version"]):
            raise RuntimeError(f"TLS template metadata mismatch: {name}")
    return rows


def _int(value, key, lo=0, hi=65535):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{key} requires an integer in {lo}..{hi}")
    return value


def _bool(value, key):
    if type(value) is not bool:
        raise ValueError(f"{key} must be a boolean")
    return value


def _validate_transport_options(tls_error_retry, legacy_server_connect, allow_unsafe_legacy_renegotiation):
    # Do not let truthy strings such as "false" enable a compatibility flag.
    _bool(tls_error_retry, "tls_error_retry")
    _bool(legacy_server_connect, "legacy_server_connect")
    _bool(allow_unsafe_legacy_renegotiation, "allow_unsafe_legacy_renegotiation")


def _overlay(base, obj, key):
    if not isinstance(obj, Mapping):
        raise ValueError(f"{key} must be an object")
    extra = obj.keys() - base.keys()
    if extra:
        raise ValueError(f"unknown {key} field(s): {', '.join(sorted(map(str, extra)))}")
    return {**base, **obj}


class _HTTP2(NamedTuple):
    settings: tuple[tuple[int, int], ...]
    window_increment: int
    header_order: str
    priority_weight: int | None
    priority_exclusive: bool
    priority_depends_on: int
    initial_stream_id: int
    priority_tree: tuple[tuple[int, int, int], ...]
    firefox_headers: bool

    def as_transport(self):
        values = self._asdict()
        values["settings"] = dict(self.settings)
        values["empty_settings"] = not self.settings
        if self.priority_weight is None:
            del values["priority_weight"]
        return values


_H2_LIMITS = {1: (0, 65536), 2: (0, 1), 3: (0, 0xffffffff),
              4: (1, 0x7fffffff), 5: (16384, 16777215), 6: (1, 0xffffffff),
              8: (0, 1), 9: (0, 1)}


def _http2(base, override):
    if base is None:
        if override is not None:
            raise ValueError("http2 requires a base with HTTP/2 support")
        return None
    data = _overlay(base, override, "http2")
    pairs = data["settings"]
    if not isinstance(pairs, list) or len(pairs) > len(_H2_LIMITS):
        raise ValueError("http2.settings requires an ordered list of [id, value] pairs")
    settings = {}
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("http2.settings entries must be [id, value]")
        k = _int(pair[0], "http2.settings id")
        if k not in _H2_LIMITS or k in settings:
            raise ValueError(f"unsupported or duplicate http2.settings id: {k}")
        settings[k] = _int(pair[1], f"http2.settings[{k}]", *_H2_LIMITS[k])
    inc = _int(data["window_increment"], "http2.window_increment", 0, 0x7fffffff - 65535)
    order = data["header_order"]
    if not isinstance(order, str) or sorted(order) != list("amps"):
        raise ValueError("http2.header_order must be a permutation of masp")
    weight = data["priority_weight"]
    if weight is not None:
        _int(weight, "http2.priority_weight", 1, 256)
    exclusive = _bool(data["priority_exclusive"], "http2.priority_exclusive")
    if exclusive and weight is None:
        raise ValueError("http2.priority_exclusive requires priority_weight")
    tree = data["priority_tree"]
    if not isinstance(tree, list) or len(tree) > 32:
        raise ValueError("http2.priority_tree must contain at most 32 rows")
    ids = {0}
    result = []
    for row in tree:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("http2.priority_tree rows must be [stream, parent, weight]")
        stream = _int(row[0], "http2.priority_tree stream", 1, 0x7ffffffd)
        parent = _int(row[1], "http2.priority_tree parent", 0, 0x7ffffffd)
        w = _int(row[2], "http2.priority_tree weight", 1, 256)
        if stream % 2 != 1 or stream <= max(ids) or parent not in ids:
            raise ValueError("http2.priority_tree requires increasing odd IDs and earlier parents")
        ids.add(stream)
        result.append((stream, parent, w))
    first = data["initial_stream_id"]
    if first is None:
        first = max(ids) + 2 if result else 1
    else:
        _int(first, "http2.initial_stream_id", 1, 0x7fffffff)
        if first % 2 != 1 or first <= max(ids):
            raise ValueError("http2.initial_stream_id must be odd and greater than every priority_tree ID")
    depends = _int(data["priority_depends_on"], "http2.priority_depends_on", 0, 0x7ffffffd)
    if depends not in ids or (depends and weight is None):
        raise ValueError("http2.priority_depends_on requires priority_weight and a stream in priority_tree")
    if settings.get(9) == 1 and (result or weight is not None):
        raise ValueError("http2.settings[9]=1 conflicts with HTTP/2 priorities")
    return _HTTP2(tuple(settings.items()), inc, order, weight, exclusive, depends, first, tuple(result),
                  _bool(data["firefox_headers"], "http2.firefox_headers"))


class _TLSConfig(NamedTuple):
    base: str
    tls_min: int
    tls_max: int
    alpn: tuple[str, ...]
    cipher_suites: tuple[int, ...]
    signature_algorithms: tuple[int, ...]
    supported_groups: tuple[int, ...]
    key_share_groups: tuple[int, ...]
    extension_order: tuple[int, ...]
    options: tuple[int, int, int]
    point_formats: tuple[int, ...]
    grease_extensions: tuple[int, ...]
    native_extensions: tuple[int, ...]
    http2: _HTTP2 | None
    automatic_padding: bool
    grease_version: int
    grease_lengths: tuple[int, ...]
    compression: tuple[int, ...]
    post_handshake_auth: bool
    ech_size: int
    permute_extensions: bool


_TLS12_CIPHERS = {
    49195: "ECDHE-ECDSA-AES128-GCM-SHA256", 49196: "ECDHE-ECDSA-AES256-GCM-SHA384",
    49199: "ECDHE-RSA-AES128-GCM-SHA256", 49200: "ECDHE-RSA-AES256-GCM-SHA384",
    52392: "ECDHE-RSA-CHACHA20-POLY1305", 52393: "ECDHE-ECDSA-CHACHA20-POLY1305",
    49171: "ECDHE-RSA-AES128-SHA", 49172: "ECDHE-RSA-AES256-SHA",
    49161: "ECDHE-ECDSA-AES128-SHA", 49162: "ECDHE-ECDSA-AES256-SHA",
    49191: "ECDHE-RSA-AES128-SHA256", 49192: "ECDHE-RSA-AES256-SHA384",
    49187: "ECDHE-ECDSA-AES128-SHA256", 49188: "ECDHE-ECDSA-AES256-SHA384",
    156: "AES128-GCM-SHA256", 157: "AES256-GCM-SHA384", 47: "AES128-SHA", 53: "AES256-SHA",
}
_TLS13_CIPHERS = {4865, 4866, 4867}
_GROUP_NAMES = {
    29: "X25519", 23: "P-256", 24: "P-384", 25: "P-521", 30: "X448",
    4587: "SecP256r1MLKEM768", 4588: "X25519MLKEM768", 4589: "SecP384r1MLKEM1024",
    256: "ffdhe2048", 257: "ffdhe3072", 258: "ffdhe4096", 259: "ffdhe6144", 260: "ffdhe8192",
}
_SIGNATURE_IDS = {1027, 1283, 1539, 2052, 2053, 2054, 2055, 2056, 2057,
                  2058, 2059, 1025, 1281, 1537}
_GREASE = frozenset(range(0x0a0a, 0xfb00, 0x1010))
_FLAGS = ("extended_master_secret", "encrypt_then_mac", "renegotiation_info",
          "session_ticket", "psk_key_exchange_modes", "signed_certificate_timestamp",
          "status_request", "certificate_compression", "ech_grease")
_NATIVE_IDS = {15, 17, 28, 34, 49, 50, 13172, 30031, 30032, 51764}
_EXTENSION_IDS = {0, 5, 10, 11, 13, 16, 18, 21, 22, 23, 27, 35, 43, 45, 51,
                  17513, 17613, 65037, 65281} | _NATIVE_IDS | _GREASE
_HELLO_FIELDS = {
    "cipher_suites": _TLS12_CIPHERS.keys() | _TLS13_CIPHERS | _GREASE | {255},
    "signature_algorithms": _SIGNATURE_IDS,
    "supported_groups": _GROUP_NAMES.keys() | _GREASE,
    "key_share_groups": _GROUP_NAMES.keys() | _GREASE,
    "extension_order": _EXTENSION_IDS,
    "grease_extensions": _GREASE, "point_formats": {0, 1, 2},
    "certificate_compression": {1, 2, 3, 65535}, "native_extensions": _NATIVE_IDS,
}


def _ids(data, key, base, *, empty=False):
    values = data[key]
    if not isinstance(values, list) or len(values) > 128 or (not empty and not values):
        raise ValueError(f"{key} requires {'a' if empty else 'a non-empty'} list of up to 128 IDs")
    for i, value in enumerate(values):
        _int(value, f"{key}[{i}]")
    # Native historical lists may include old, non-negotiable wire IDs, or a
    # repeated signature. Only the complete, unchanged vector can retain them.
    if values != base[key]:
        for i, value in enumerate(values):
            if value not in _HELLO_FIELDS[key]:
                raise ValueError(f"unsupported {key}[{i}]: {value}; only the original list can retain legacy IDs")
        if len(set(values)) != len(values):
            raise ValueError(f"{key} must not contain duplicates")
    return tuple(values)



def _parse_config(config: Mapping[str, object]) -> _TLSConfig:
    from .profiles import validate_profile
    options = dict(config)
    if not isinstance(options.get("base"), str):
        raise ValueError("TLS config requires a non-empty 'base' profile name")
    name = validate_profile(options["base"])
    base = _templates()[name]
    data = _overlay(base, options, "TLS config")
    low, high = data["tls_min"], data["tls_max"]
    for field in ("tls_min", "tls_max"):
        if data[field] not in ("1.2", "1.3"):
            raise ValueError(f"{field} must be '1.2' or '1.3'")
    if not base["tls_min"] <= low <= high <= base["tls_max"]:
        raise ValueError(f"invalid tls_min/tls_max range for {name!r}")
    tls12, tls13 = low == "1.2", high == "1.3"
    protocols = data["alpn"]
    if not isinstance(protocols, list) or any(type(x) is not str for x in protocols):
        raise ValueError("alpn must be a list of strings")
    if protocols != base["alpn"] and (len(set(protocols)) != len(protocols)
            or not set(protocols) <= set(base["alpn"]) & {"h2", "http/1.1"}):
        raise ValueError(f"alpn requires a subset of the HTTP protocols in {name!r}")

    def changed(key):
        return data[key] != base[key]

    # A complete catalog copy is editable: untouched defaults are inherited
    # when the TLS range or ALPN is narrowed. In a partial override, fields
    # the caller actually supplied must not disappear just because they happen
    # to have the same value as the base.
    complete = options.keys() == base.keys()

    def explicit(key):
        return key in options and (not complete or changed(key))

    ciphers = _ids(data, "cipher_suites", base)
    sigs = _ids(data, "signature_algorithms", base)
    groups = _ids(data, "supported_groups", base)
    order = _ids(data, "extension_order", base)
    narrowed = changed("tls_min") or changed("tls_max")
    if changed("cipher_suites") or (narrowed and explicit("cipher_suites")):
        if tls12 != any(c in _TLS12_CIPHERS for c in ciphers):
            raise ValueError("cipher_suites must match the enabled TLS 1.2 range")
        if tls13 != any(c in _TLS13_CIPHERS for c in ciphers):
            raise ValueError("cipher_suites must match the enabled TLS 1.3 range")
        if 255 in ciphers and not tls12:
            raise ValueError("cipher_suites: SCSV requires TLS 1.2")
    if changed("signature_algorithms") and tls13 and not set(sigs) - {1025, 1281, 1537}:
        raise ValueError("signature_algorithms lacks a TLS 1.3 signature scheme")
    if tls12 and changed("cipher_suites") and changed("signature_algorithms"):
        ec_sigs = {1027, 1283, 1539, 2055, 2056}
        if not any(("ECDSA" in _TLS12_CIPHERS[c]) == (v in ec_sigs)
                   for c in ciphers if c in _TLS12_CIPHERS for v in sigs):
            raise ValueError("signature_algorithms cannot authenticate the TLS 1.2 cipher_suites")
    if changed("supported_groups"):
        usable = set(groups) - _GREASE
        if not usable or (tls12 and not usable.intersection({23, 24, 25, 29, 30})):
            raise ValueError("supported_groups requires a usable group for each enabled TLS version")
        if "key_share_groups" not in options:
            data["key_share_groups"] = []
    if not tls13 and explicit("supported_groups") and set(groups) & {4587, 4588, 4589}:
        raise ValueError("supported_groups includes a TLS 1.3-only group")
    shares = _ids(data, "key_share_groups", base, empty=True)
    if "key_share_groups" in options:
        if not tls13 and shares and explicit("key_share_groups"):
            raise ValueError("key_share_groups requires TLS 1.3")
        if tls13 and not shares:
            raise ValueError("key_share_groups cannot be empty for TLS 1.3")
        marker = bool(shares and shares[0] in _GREASE)
        if (marker and len(shares) == 1) or any(g in _GREASE for g in shares[1:]):
            raise ValueError("key_share_groups allows one leading GREASE ID followed by real shares")
        if len(shares) - marker > 4 or (shares and ("supported_groups" not in options
                or tuple(g for g in groups if g in shares) != shares)):
            raise ValueError("key_share_groups must be an ordered subset of explicit supported_groups (max 4)")
    if changed("key_share_groups") and set(groups) - _GROUP_NAMES.keys() - _GREASE:
        raise ValueError("key_share_groups requires supported_groups with negotiable IDs")
    for flag in _FLAGS:
        if flag != "certificate_compression":
            _bool(data[flag], flag)
    compression = _ids(data, "certificate_compression", base, empty=True)
    if 65535 in compression and len(compression) > 1:
        raise ValueError("certificate_compression cannot combine the placeholder with real algorithms")
    if not tls13 or compression == (65535,):
        compression = ()
    formats = _ids(data, "point_formats", base)
    if 0 not in formats:
        raise ValueError("point_formats must include uncompressed (0)")
    padding = data["padding_bytes"]
    auto_pad = padding == "auto"
    if auto_pad:
        padding = None
    if padding is not None:
        _int(padding, "padding_bytes", 0, 4096)
    extras = _ids(data, "native_extensions", base, empty=True)
    # New requests for PHA use OpenSSL's standard extension and state machine.
    # Historical bases retain their native slot and original wire semantics.
    pha = 49 in extras and 49 not in base["native_extensions"]
    if pha:
        if not tls13:
            raise ValueError("native_extensions: post-handshake authentication (49) requires TLS 1.3")
        extras = tuple(n for n in extras if n != 49)
    if not set(extras) <= set(base["native_extensions"]):
        raise ValueError(f"native_extensions must be supplied by {name!r}")
    grease = _ids(data, "grease_extensions", base, empty=True)
    if len(grease) + len(set(extras) - {34, 28, 51764}) > 2:
        raise ValueError("grease_extensions and native_extensions exceed two native slots")
    lengths = data["grease_extension_lengths"]
    if not isinstance(lengths, list) or (lengths and len(lengths) != len(grease)):
        raise ValueError("grease_extension_lengths must be [] or match grease_extensions")
    lengths = tuple(_int(n, "grease_extension_lengths", 0, 1) for n in lengths)
    version = data["grease_version"]
    if version == "auto":
        version = 0
    elif version is None:
        version = 65535
    elif _int(version, "grease_version") not in _GREASE or not tls13:
        raise ValueError("grease_version requires a GREASE ID and TLS 1.3")
    ech_size = data["ech_grease_size"]
    if ech_size is not None and (type(ech_size) is not int or ech_size not in (186, 218, 250, 282)
                                 or not tls13 or not data["ech_grease"]):
        raise ValueError("ech_grease_size requires TLS 1.3, ech_grease and 186, 218, 250 or 282 bytes")
    permute = _bool(data["permute_extensions"], "permute_extensions")
    alps = data["alps"]
    if alps is not None and (type(alps) is not int or alps not in (17513, 17613)):
        raise ValueError("alps requires 17513, 17613 or null")
    if alps and (not tls13 or "h2" not in protocols or 28 in extras):
        if explicit("alps"):
            raise ValueError("alps requires TLS 1.3, h2 and an unused native extension slot (28)")
        alps = None
    if not tls13:
        for key in ("ech_grease", "psk_key_exchange_modes", "certificate_compression"):
            if explicit(key) and data[key]:
                raise ValueError(f"{key} requires TLS 1.3")
            data[key] = False
    if not tls12:
        if explicit("renegotiation_info") and data["renegotiation_info"]:
            raise ValueError("renegotiation_info requires TLS 1.2")
        data["renegotiation_info"] = False
    if tls12 and not data["renegotiation_info"] and 255 not in ciphers:
        raise ValueError("TLS 1.2 requires renegotiation_info or SCSV (255)")
    # Priority is independent of enablement. An optional extension may
    # remain in the order when disabled, but opaque IDs must exist on this base.
    invalid = (set(order) & _NATIVE_IDS) - set(base["native_extensions"]) - {49}
    if invalid:
        raise ValueError(f"extension_order references unsupported native extensions: {sorted(invalid)}")
    h2 = _http2(base["http2"], data["http2"])
    if h2 is not None and "h2" not in protocols and "http2" in options:
        # Older complete copies may omit newly introduced optional fields.
        if not complete or h2 != _http2(base["http2"], {}):
            raise ValueError("http2 settings require h2 in alpn")
    flags = sum(1 << i for i, key in enumerate(_FLAGS) if data[key])
    # Unmodified vectors use the native policy including historical wire-only
    # IDs. Explicit replacements are checked and also restrict negotiation.
    return _TLSConfig(
        name, 0x303 if tls12 else 0x304, 0x304 if tls13 else 0x303, tuple(protocols),
        ciphers if changed("cipher_suites") else (),
        sigs if changed("signature_algorithms") else (),
        groups if changed("supported_groups") or changed("key_share_groups") else (),
        shares, order, (flags, 65535 if padding is None else padding, alps or 0),
        formats, grease, extras, h2, auto_pad, version, lengths, compression, pha, ech_size or 0, permute,
    )


@lru_cache(maxsize=64)
def _named_config(name: str) -> _TLSConfig:
    return _parse_config({"base": name})

