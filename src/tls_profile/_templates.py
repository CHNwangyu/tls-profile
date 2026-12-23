"""Validation and immutable transport settings shared by names and mappings."""
from __future__ import annotations

import json
import re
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
    base: str | None
    name: str
    native_profile: str | None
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
_TLS13_ONLY_GROUPS = {4587, 4588, 4589}
_GROUP_NAMES = {
    29: "X25519", 23: "P-256", 24: "P-384", 25: "P-521", 30: "X448",
    4587: "SecP256r1MLKEM768", 4588: "X25519MLKEM768", 4589: "SecP384r1MLKEM1024",
    256: "ffdhe2048", 257: "ffdhe3072", 258: "ffdhe4096", 259: "ffdhe6144", 260: "ffdhe8192",
}
_SIGNATURE_NAMES = {
    1027: "ecdsa_secp256r1_sha256", 1283: "ecdsa_secp384r1_sha384", 1539: "ecdsa_secp521r1_sha512",
    2052: "rsa_pss_rsae_sha256", 2053: "rsa_pss_rsae_sha384", 2054: "rsa_pss_rsae_sha512",
    2055: "ed25519", 2056: "ed448", 2057: "rsa_pss_pss_sha256", 2058: "rsa_pss_pss_sha384",
    2059: "rsa_pss_pss_sha512", 1025: "rsa_pkcs1_sha256", 1281: "rsa_pkcs1_sha384", 1537: "rsa_pkcs1_sha512",
}
_SIGNATURE_IDS = set(_SIGNATURE_NAMES)
_CIPHER_NAMES = {
    **_TLS12_CIPHERS, 4865: "TLS_AES_128_GCM_SHA256", 4866: "TLS_AES_256_GCM_SHA384",
    4867: "TLS_CHACHA20_POLY1305_SHA256",
}
_VECTOR_NAMES = {
    "cipher_suites": _CIPHER_NAMES, "supported_groups": _GROUP_NAMES, "key_share_groups": _GROUP_NAMES,
    "signature_algorithms": _SIGNATURE_NAMES, "certificate_compression": {1: "zlib", 2: "brotli", 3: "zstd"},
}
_VECTOR_IDS = {key: {name: i for i, name in names.items()} for key, names in _VECTOR_NAMES.items()}
# Accepted input spellings only. The native API still gets the same vetted IDs.
_VECTOR_IDS["cipher_suites"].update({
    "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256": 49195,
    "TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384": 49196,
    "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256": 49199,
    "TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384": 49200,
    "TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256": 52392,
    "TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256": 52393,
    "TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA": 49171,
    "TLS_ECDHE_RSA_WITH_AES_256_CBC_SHA": 49172,
    "TLS_ECDHE_ECDSA_WITH_AES_128_CBC_SHA": 49161,
    "TLS_ECDHE_ECDSA_WITH_AES_256_CBC_SHA": 49162,
    "TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA256": 49191,
    "TLS_ECDHE_RSA_WITH_AES_256_CBC_SHA384": 49192,
    "TLS_ECDHE_ECDSA_WITH_AES_128_CBC_SHA256": 49187,
    "TLS_ECDHE_ECDSA_WITH_AES_256_CBC_SHA384": 49188,
    "TLS_RSA_WITH_AES_128_GCM_SHA256": 156,
    "TLS_RSA_WITH_AES_256_GCM_SHA384": 157,
    "TLS_RSA_WITH_AES_128_CBC_SHA": 47,
    "TLS_RSA_WITH_AES_256_CBC_SHA": 53,
})
for _key in ("supported_groups", "key_share_groups"):
    _VECTOR_IDS[_key].update({
        "x25519": 29, "x448": 30, "secp256r1": 23, "prime256v1": 23,
        "secp384r1": 24, "secp521r1": 25,
    })


def _normalize_vectors(options):
    # Normalize before looking up historical vectors or comparing overrides.
    # Never pass arbitrary strings to the native cipher/group parsers.
    for key, names in _VECTOR_IDS.items():
        values = options.get(key)
        if not isinstance(values, list) or len(values) > 128:
            continue
        result = []
        for pos, value in enumerate(values):
            if isinstance(value, str):
                if value not in names:
                    raise ValueError(f"unsupported {key}[{pos}] name: {value!r}")
                value = names[value]
            result.append(value)
        options[key] = result


_GREASE = frozenset(range(0x0a0a, 0xfb00, 0x1010))
_FLAGS = ("extended_master_secret", "encrypt_then_mac", "renegotiation_info",
          "session_ticket", "psk_key_exchange_modes", "signed_certificate_timestamp",
          "status_request", "certificate_compression", "ech_grease")
_NATIVE_IDS = {15, 17, 28, 34, 49, 50, 13172, 30031, 30032, 51764}
# 28 occupies the native ALPS slot, which is emitted only when offering TLS 1.3.
# 34 (delegated credentials) and 49 (post-handshake auth) also need TLS 1.3.
_NATIVE_NEEDS_TLS13 = {28, 34, 49}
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
    if base is None or values != base[key]:
        for i, value in enumerate(values):
            if value not in _HELLO_FIELDS[key]:
                hint = "; only the original list can retain legacy IDs" if base is not None else ""
                raise ValueError(f"unsupported {key}[{i}]: {value}{hint}")
        if len(set(values)) != len(values):
            raise ValueError(f"{key} must not contain duplicates")
    return tuple(values)


@lru_cache(maxsize=1)
def _standalone_defaults():
    path = Path(__file__).with_name("TLS_DEFAULTS.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _standalone_name(value):
    from .profiles import _profile_engines

    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value):
        raise ValueError("name must start with a letter or digit and use 1–64 ASCII letters, digits, ._-")
    if value.lower() == "random" or value.lower() in _profile_engines():
        raise ValueError("name is reserved for a built-in profile or random selection")
    return value


_POLICY_FIELDS = ("tls_min", "tls_max", "cipher_suites", "signature_algorithms",
                  "supported_groups", "native_extensions")


def _historical_policy(options):
    """Only fixed vectors need a common native policy.

    Match the TLS bounds and the non-portable lists together. Ordinary lists
    are explicit overrides, just as they are for an inherited configuration.
    A key share is never an opaque vector; validate it against the final groups.
    """
    if not all(key in options for key in _POLICY_FIELDS):
        return None
    fixed = []
    for key in _POLICY_FIELDS[2:]:
        values = options[key]
        if not isinstance(values, list) or len(values) > 128 or any(type(i) is not int for i in values):
            return None
        allowed = {49} if key == "native_extensions" else _HELLO_FIELDS[key]
        if len(set(values)) != len(values) or set(values) - allowed:
            fixed.append(key)
    if not fixed:
        return None
    required = ("tls_min", "tls_max", *fixed)
    matches = [row for row in _templates().values()
               if all(row[key] == options[key] for key in required)]
    if not matches:
        raise ValueError("no matching native policy for historical fields: " + ", ".join(fixed))
    # Prefer the full export before considering any edited portable lists.
    return max(matches, key=lambda row: (
        sum(row[key] == options[key] for key in _POLICY_FIELDS),
        row["alpn"] == options.get("alpn"),
        row["extension_order"] == options.get("extension_order"),
    ))


def _parse_config(config: Mapping[str, object]) -> _TLSConfig:
    from .profiles import validate_profile

    options = dict(config)
    if not options:
        raise ValueError("TLS config must be a non-empty object")
    _normalize_vectors(options)
    standalone = "base" not in options
    if standalone:
        name = _standalone_name(options.pop("name", "custom"))
        base = _standalone_defaults()
        policy = _historical_policy(options)
    else:
        if "name" in options:
            raise ValueError("name is only valid without base")
        if not isinstance(options["base"], str):
            raise ValueError("base must be a non-empty profile name")
        name = validate_profile(options["base"])
        base = policy = _templates()[name]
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
    historical_alpn = policy is not None and protocols == policy["alpn"]
    if not historical_alpn and (len(set(protocols)) != len(protocols)
            or not set(protocols) <= set(base["alpn"]) & {"h2", "http/1.1"}):
        raise ValueError(f"alpn requires a subset of the HTTP protocols in {name!r}")

    if standalone:
        # Adapt omitted defaults only. Explicit values must agree with the range.
        if "cipher_suites" not in options:
            data["cipher_suites"] = [c for c in base["cipher_suites"]
                                     if (tls12 and c in _TLS12_CIPHERS)
                                     or (tls13 and c in _TLS13_CIPHERS)]

    def ids(key, *, empty=False):
        return _ids(data, key, policy, empty=empty)

    def changed(key):
        return policy is None or data[key] != policy[key]

    # A complete catalog copy is editable: untouched defaults are inherited
    # when the TLS range or ALPN is narrowed. In a partial override, fields
    # the caller actually supplied must not disappear just because they happen
    # to have the same value as the base.
    complete = not standalone and options.keys() == base.keys()

    def explicit(key):
        return key in options and (not complete or changed(key))

    ciphers = ids("cipher_suites")
    sigs = ids("signature_algorithms")
    groups = ids("supported_groups")
    order = ids("extension_order")
    narrowed = changed("tls_min") or changed("tls_max")
    check_ciphers = changed("cipher_suites")
    check_sigs = changed("signature_algorithms")
    check_groups = changed("supported_groups")
    if check_ciphers or (narrowed and explicit("cipher_suites")):
        if tls12 != any(c in _TLS12_CIPHERS for c in ciphers):
            raise ValueError("cipher_suites must match the enabled TLS 1.2 range")
        if tls13 != any(c in _TLS13_CIPHERS for c in ciphers):
            raise ValueError("cipher_suites must match the enabled TLS 1.3 range")
        if 255 in ciphers and not tls12:
            raise ValueError("cipher_suites: SCSV requires TLS 1.2")
    if check_sigs and tls13 and not set(sigs) - {1025, 1281, 1537}:
        raise ValueError("signature_algorithms lacks a TLS 1.3 signature scheme")
    if tls12 and check_ciphers and check_sigs:
        ec_sigs = {1027, 1283, 1539, 2055, 2056}
        if not any(("ECDSA" in _TLS12_CIPHERS[c]) == (v in ec_sigs)
                   for c in ciphers if c in _TLS12_CIPHERS for v in sigs):
            raise ValueError("signature_algorithms cannot authenticate the TLS 1.2 cipher_suites")
    if check_groups:
        usable = set(groups) - _GREASE
        if not usable or (tls12 and not usable.intersection({23, 24, 25, 29, 30})):
            raise ValueError("supported_groups requires a usable group for each enabled TLS version")
    if "key_share_groups" not in options:
        if not tls13 or (check_groups and "supported_groups" in options):
            data["key_share_groups"] = []
        elif policy is not None:
            data["key_share_groups"] = policy["key_share_groups"]
    shares = ids("key_share_groups", empty=True)
    if not tls13:
        # The native profile can still contain TLS 1.3 groups after narrowing.
        # Remove inherited defaults, but do not silently discard caller input.
        if _TLS13_ONLY_GROUPS.intersection(groups):
            if explicit("supported_groups"):
                raise ValueError("supported_groups includes a TLS 1.3-only group")
            groups = tuple(g for g in groups if g not in _TLS13_ONLY_GROUPS)
            check_groups = True
        if shares and explicit("key_share_groups"):
            raise ValueError("key_share_groups requires TLS 1.3")
        shares = ()
    elif "key_share_groups" in options:
        if not shares:
            raise ValueError("key_share_groups cannot be empty for TLS 1.3")
        marker = bool(shares and shares[0] in _GREASE)
        if (marker and len(shares) == 1) or any(g in _GREASE for g in shares[1:]):
            raise ValueError("key_share_groups allows one leading GREASE ID followed by real shares")
        if len(shares) - marker > 4 or tuple(g for g in groups if g in shares) != shares:
            raise ValueError("key_share_groups must be an ordered subset of supported_groups (max 4)")
    native_groups = bool(set(groups) - _GROUP_NAMES.keys() - _GREASE)
    if tls13 and native_groups and changed("key_share_groups"):
        raise ValueError("key_share_groups requires supported_groups with negotiable IDs")
    # The compiled group string can predate an updated JSON share list. Pass
    # every portable TLS 1.3 group policy, including unchanged catalog rows.
    explicit_groups = check_groups or (tls13 and not native_groups)
    for flag in _FLAGS:
        if flag != "certificate_compression":
            _bool(data[flag], flag)
    compression = ids("certificate_compression", empty=True)
    if 65535 in compression and len(compression) > 1:
        raise ValueError("certificate_compression cannot combine the placeholder with real algorithms")
    if not tls13 or compression == (65535,):
        compression = ()
    formats = ids("point_formats")
    if 0 not in formats:
        raise ValueError("point_formats must include uncompressed (0)")
    padding = data["padding_bytes"]
    auto_pad = padding == "auto"
    if auto_pad:
        padding = None
    if padding is not None:
        _int(padding, "padding_bytes", 0, 4096)
    extras = ids("native_extensions", empty=True)
    # New requests for PHA use OpenSSL's standard extension and state machine.
    # Historical bases retain their native slot and original wire semantics.
    available_extras = set(policy["native_extensions"]) if policy else set()
    if not tls13:
        incompatible = _NATIVE_NEEDS_TLS13.intersection(extras)
        if incompatible and explicit("native_extensions"):
            raise ValueError(f"native_extensions {sorted(incompatible)} require TLS 1.3 in this runtime")
        extras = tuple(n for n in extras if n not in _NATIVE_NEEDS_TLS13)
    pha = 49 in extras and 49 not in available_extras
    if pha:
        extras = tuple(n for n in extras if n != 49)
    if not set(extras) <= available_extras:
        raise ValueError("native_extensions other than 49 require a matching native policy")
    grease = ids("grease_extensions", empty=True)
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
    invalid = (set(order) & _NATIVE_IDS) - available_extras - {49}
    if invalid:
        raise ValueError(f"extension_order references unsupported native extensions: {sorted(invalid)}")
    if "h2" in protocols:
        h2 = _http2(base["http2"], data["http2"])
    else:
        if options.get("http2") is not None:
            # A full preset copy may still contain the unmodified h2 defaults.
            if not complete or _http2(base["http2"], data["http2"]) != _http2(base["http2"], {}):
                raise ValueError("http2 settings require h2 in alpn")
        h2 = None
    flags = sum(1 << i for i, key in enumerate(_FLAGS) if data[key])
    # Unmodified vectors use the native policy including historical wire-only
    # IDs. Explicit replacements are checked and also restrict negotiation.
    return _TLSConfig(
        None if standalone else name, name, policy["base"] if policy else None,
        0x303 if tls12 else 0x304, 0x304 if tls13 else 0x303, tuple(protocols),
        ciphers if check_ciphers else (),
        sigs if check_sigs else (),
        groups if explicit_groups else (),
        shares, order, (flags, 65535 if padding is None else padding, alps or 0),
        formats, grease, extras, h2, auto_pad, version, lengths, compression, pha, ech_size or 0, permute,
    )


@lru_cache(maxsize=64)
def _named_config(name: str) -> _TLSConfig:
    return _parse_config({"base": name})

