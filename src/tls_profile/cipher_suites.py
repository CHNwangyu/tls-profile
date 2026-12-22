"""OpenSSL cipher configuration matching each public profile family."""

from __future__ import annotations

from .profiles import _profile_metadata, validate_profile


CHROME_CIPHERS = (
    "ECDHE-ECDSA-AES128-GCM-SHA256:"
    "ECDHE-RSA-AES128-GCM-SHA256:"
    "ECDHE-ECDSA-AES256-GCM-SHA384:"
    "ECDHE-RSA-AES256-GCM-SHA384:"
    "ECDHE-ECDSA-CHACHA20-POLY1305:"
    "ECDHE-RSA-CHACHA20-POLY1305:"
    "ECDHE-RSA-AES128-SHA:"
    "ECDHE-RSA-AES256-SHA:"
    "AES128-GCM-SHA256:"
    "AES256-GCM-SHA384:"
    "AES128-SHA:"
    "AES256-SHA"
)
SAFARI_CIPHERS = (
    "ECDHE-ECDSA-AES256-GCM-SHA384:"
    "ECDHE-ECDSA-AES128-GCM-SHA256:"
    "ECDHE-ECDSA-CHACHA20-POLY1305:"
    "ECDHE-RSA-AES256-GCM-SHA384:"
    "ECDHE-RSA-AES128-GCM-SHA256:"
    "ECDHE-RSA-CHACHA20-POLY1305:"
    "ECDHE-ECDSA-AES256-SHA:"
    "ECDHE-ECDSA-AES128-SHA:"
    "ECDHE-RSA-AES256-SHA:"
    "ECDHE-RSA-AES128-SHA:"
    "AES256-GCM-SHA384:"
    "AES128-GCM-SHA256:"
    "AES256-SHA:"
    "AES128-SHA:"
    "ECDHE-ECDSA-DES-CBC3-SHA:"
    "ECDHE-RSA-DES-CBC3-SHA:"
    "DES-CBC3-SHA"
)
FIREFOX_CIPHERS = (
    "ECDHE-ECDSA-AES128-GCM-SHA256:"
    "ECDHE-RSA-AES128-GCM-SHA256:"
    "ECDHE-ECDSA-CHACHA20-POLY1305:"
    "ECDHE-RSA-CHACHA20-POLY1305:"
    "ECDHE-ECDSA-AES256-GCM-SHA384:"
    "ECDHE-RSA-AES256-GCM-SHA384:"
    "ECDHE-ECDSA-AES256-SHA:"
    "ECDHE-ECDSA-AES128-SHA:"
    "ECDHE-RSA-AES128-SHA:"
    "ECDHE-RSA-AES256-SHA:"
    "AES128-GCM-SHA256:"
    "AES256-GCM-SHA384:"
    "AES128-SHA:"
    "AES256-SHA"
)


def cipher_string_for_profile(profile: str) -> str:
    profile = validate_profile(profile)
    engine = str(_profile_metadata()[profile]["engine"])
    if engine in {"python_stock", "requests_313", "httpx_h1", "httpx_h2"}:
        # Match CPython's default pre-TLS 1.3 cipher policy.
        import ssl
        return ssl._DEFAULT_CIPHERS
    if engine == "360_7_5":
        # The TLS 1.2 ClientHello offers 0xc027 and 0xc023. The default
        # Safari policy lacks both, so OpenSSL rejects a valid selection.
        return SAFARI_CIPHERS + ":ECDHE-RSA-AES128-SHA256:ECDHE-ECDSA-AES128-SHA256"
    if engine.startswith("chrome") or engine == "edge101":
        return CHROME_CIPHERS
    if engine in {
        "firefox120_auto",
        "firefox133",
        "firefox135",
        "firefox144",
        "firefox147",
        "firefox148",
        "tor145",
    }:
        return FIREFOX_CIPHERS
    if engine in {
        "safari16_auto",
        "safari180_ios",
        "safari18_macos",
        "safari26_macos",
        "safari_ios26",
        "safari_ios_18_0",
        "safari_ios_26_0",
    }:
        return SAFARI_CIPHERS
    return SAFARI_CIPHERS
