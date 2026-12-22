"""Opt-in browser header hints for a selected TLS profile."""

from __future__ import annotations

import re

from .profiles import _profile_metadata, validate_profile


_FIREFOX_ENGINES = {
    "firefox120_auto",
    "firefox133",
    "firefox135",
    "firefox144",
    "firefox147",
    "firefox148",
    "tor145",
}
_SAFARI_ENGINES = {
    "safari16_auto",
    "safari180_ios",
    "safari18_macos",
    "safari26_macos",
    "safari_ios26",
    "safari_ios_18_0",
    "safari_ios_26_0",
    "ios12_1",
    "ios13",
    "ios14",
}
_OKHTTP_ENGINES = {
    "android11_okhttp",
    "okhttp_android7",
    "okhttp_android8",
    "okhttp_android9",
    "okhttp_android10",
}
_MODERN_SAFARI = {
    "safari18_macos", "safari26_macos", "safari180_ios",
    "safari_ios26", "safari_ios_18_0", "safari_ios_26_0",
}
# Paired Chromium / Edge builds from the Windows navigation samples.
_EDGE_BUILDS = {
    "99": ("99.0.4844.51", "99.0.1150.30"),
    "101": ("101.0.4951.64", "101.0.1210.47"),
}


def _family(profile: str) -> str:
    engine = str(_profile_metadata()[profile]["engine"])
    if engine in _FIREFOX_ENGINES:
        return "firefox"
    if profile.startswith("edge"):
        return "edge"
    if engine.startswith("chrome"):
        return "chrome"
    if engine in _SAFARI_ENGINES:
        return "safari"
    if engine in _OKHTTP_ENGINES:
        return "okhttp"
    if profile == "go_net_http":
        return "go"
    if profile in {"java8_jsse", "java17_jsse"}:
        return "java"
    if profile in {"httpx_h1", "httpx_h2"}:
        return "httpx"
    if profile in {"python_stock", "requests_313"}:
        return "python"
    return "generic"


_DESKTOP_PLATFORMS = {
    "windows": ("Windows", "Windows NT 10.0; Win64; x64"),
    "linux": ("Linux", "X11; Linux x86_64"),
    "macos": ("macOS", "Macintosh; Intel Mac OS X 10_15_7"),
}


_ANDROID = ("android", "android_tablet")


def _platforms(profile: str) -> tuple[str, ...]:
    if profile.startswith(("chrome", "firefox")):
        return (*_DESKTOP_PLATFORMS, *_ANDROID)
    if profile.startswith("edge"):
        return tuple(_DESKTOP_PLATFORMS)
    return ("default",)


def _platform_key(profile: str, platform: str | None) -> str:
    choices = _platforms(profile)
    if platform is None:
        return choices[0]
    if not isinstance(platform, str) or platform.lower() not in choices:
        raise ValueError(f"unsupported UA platform {platform!r} for {profile}; choose from {choices}")
    return platform.lower()


def _ua_platforms(profile: str) -> list[str]:
    """List only platforms with a UA example for this validated profile."""
    return [key for key in _platforms(profile) if _user_agent(profile, key)]


def _user_agent(profile: str, key: str) -> str | None:
    family = _family(profile)
    if key in _DESKTOP_PLATFORMS:
        os_name = _DESKTOP_PLATFORMS[key][1]
        if key == "macos" and family == "firefox":
            os_name = "Macintosh; Intel Mac OS X 10.15"
    if profile == "tor145":
        # curl_cffi tor145 wire reference (peet, 2026-11-29).
        return (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:128.0) "
            "Gecko/20100101 Firefox/128.0"
        )
    if family == "firefox":
        match = re.match(r"firefox(\d+)", profile)
        if match is None:
            return None
        version = match.group(1)
        if key in _ANDROID:
            form = "Mobile" if key == "android" else "Tablet"
            return (
                f"Mozilla/5.0 (Android 14; {form}; rv:{version}.0) "
                f"Gecko/{version}.0 Firefox/{version}.0"
            )
        return (
            f"Mozilla/5.0 ({os_name}; rv:"
            f"{version}.0) Gecko/20100101 Firefox/{version}.0"
        )
    if family == "edge":
        match = re.search(r"edge(\d+)", profile)
        if match is None:
            return None
        version = match.group(1)
        reduced = f"{version}.0.0.0"
        chrome_build, edge_build = _EDGE_BUILDS.get(version, (reduced, reduced))
        return (
            f"Mozilla/5.0 ({os_name}) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            f"Chrome/{chrome_build} Safari/537.36 Edg/{edge_build}"
        )
    if family == "chrome":
        version = profile.removeprefix("chrome")
        if key in _ANDROID:
            # Reduced UA starting at Chrome 110. Tablets omit the Mobile token.
            os_name = "Linux; Android 10; K"
        mobile = " Mobile" if key == "android" else ""
        return (
            f"Mozilla/5.0 ({os_name}) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            f"Chrome/{version}.0.0.0{mobile} Safari/537.36"
        )
    if family == "safari":
        versions = {
            "safari16_auto": "16.0",
            "safari180_ios": "18.0",
            "safari18_macos": "18.0",
            "safari26_macos": "26.0",
            "safari_ios26": "26.0",
            "safari_ios_18_0": "18.0",
            "safari_ios_26_0": "26.0",
            "ios12_1": "12.1",
            "ios13": "13.0",
            "ios14": "14.0",
            "ios_app13": "13.0",
        }
        version = versions.get(profile)
        if version is None:
            return None
        if "ios" in profile:
            return (
                "Mozilla/5.0 (iPhone; CPU iPhone OS "
                f"{'18_6' if version == '26.0' else version.replace('.', '_')} like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                f"Version/{version} Mobile/15E148 Safari/604.1"
            )
        return (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) "
            f"Version/{version} Safari/605.1.15"
        )
    if family == "okhttp":
        # The Android OS version does not identify the app's OkHttp release.
        return "okhttp/4.12.0"
    if profile in {"curl_openssl", "windows_curl_schannel"}:
        return "curl/8.22.0"
    if profile == "node_h1":
        return "node"
    if family == "go":
        return "Go-http-client/2.0"  # Example for the preferred HTTP/2 protocol.
    if family == "java":
        # Explicit URLConnection examples, not an identity implied by JSSE.
        return "Java/17" if profile == "java17_jsse" else "Java/1.8.0_181"
    if family == "httpx":
        return "python-httpx/0.28.1"
    if family == "python":
        from requests.utils import default_user_agent

        return default_user_agent()
    return None


def header_order(profile: str) -> tuple[str, ...]:
    profile = validate_profile(profile)
    family = _family(profile)
    if family == "httpx":
        return ("Host", "Accept", "Accept-Encoding", "Connection", "User-Agent")
    if family == "python":
        return ("Host", "User-Agent", "Accept-Encoding", "Accept", "Connection")
    if family in {"chrome", "edge"}:
        return (
            "Host",
            "Connection",
            "sec-ch-ua",
            "sec-ch-ua-mobile",
            "sec-ch-ua-platform",
            "upgrade-insecure-requests",
            "User-Agent",
            "Accept",
            "Sec-Fetch-Site",
            "Sec-Fetch-Mode",
            "Sec-Fetch-User",
            "Sec-Fetch-Dest",
            "Accept-Encoding",
            "Accept-Language",
            "priority",
        )
    if family == "firefox":
        return (
            "Host",
            "Connection",
            "User-Agent",
            "Accept",
            "Accept-Language",
            "Accept-Encoding",
            "Sec-GPC",
            "Upgrade-Insecure-Requests",
            "Sec-Fetch-Dest",
            "Sec-Fetch-Mode",
            "Sec-Fetch-Site",
            "Sec-Fetch-User",
            "priority",
            "TE",
        )
    if profile in _MODERN_SAFARI:
        return (
            "Host", "Connection", "Sec-Fetch-Dest", "User-Agent", "Accept",
            "Sec-Fetch-Site", "Sec-Fetch-Mode", "Accept-Language", "priority",
            "Accept-Encoding",
        )
    if family == "safari":
        return (
            "Host",
            "Connection",
            "User-Agent",
            "Accept",
            "Sec-Fetch-Dest",
            "Sec-Fetch-Mode",
            "Sec-Fetch-Site",
            "Accept-Encoding",
            "Accept-Language",
        )
    if profile == "node_h1":
        return ("Host", "Connection", "Accept", "Accept-Language", "Sec-Fetch-Mode", "User-Agent", "Accept-Encoding")
    if family == "okhttp":
        return ("Host", "Connection", "Accept-Encoding", "User-Agent")
    if family == "go":
        return ("Host", "Accept-Encoding", "User-Agent")
    if family == "java":
        return ("Host", "User-Agent", "Accept", "Connection", "Accept-Encoding")
    return ("Host", "Connection", "User-Agent", "Accept", "Accept-Encoding")


def _chromium_brands(version: int, family: str) -> str:
    """Versioned UA-CH hint; legacy Edge values follow curl_cffi captures.

    Modern brands follow Chromium user_agent_utils.cc's GREASE generation
    and ShuffleBrandList destination-index permutation. This is a hint,
    not evidence of a real-browser capture for every supported version.
    """
    if family == "edge" and version in {99, 101}:
        return (
            f'" Not A;Brand";v="99", "Chromium";v="{version}", '
            f'"Microsoft Edge";v="{version}"'
        )
    characters = " (:-./);=?_"
    grease_brand = (
        f"Not{characters[version % len(characters)]}A"
        f"{characters[(version + 1) % len(characters)]}Brand"
    )
    grease_version = ("8", "99", "24")[version % 3]
    brand = "Microsoft Edge" if family == "edge" else "Google Chrome"
    brands = (
        f'"{grease_brand}";v="{grease_version}"',
        f'"Chromium";v="{version}"',
        f'"{brand}";v="{version}"',
    )
    orders = ((0, 1, 2), (0, 2, 1), (1, 0, 2),
              (1, 2, 0), (2, 0, 1), (2, 1, 0))
    shuffled = ["", "", ""]
    for value, destination in zip(brands, orders[version % 6]):
        shuffled[destination] = value
    return ", ".join(shuffled)


# RFC 9110 language ranges (basic filtering) and qvalues.
_LANGUAGE = re.compile(
    r"(?:\*|[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*)"
    r"(?:[ \t]*;[ \t]*[qQ]=(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?))?"
)


def _check_language(value: str) -> str:
    if not isinstance(value, str) or value != value.strip() or not all(
        _LANGUAGE.fullmatch(item.strip(" \t")) for item in value.split(",")
    ):
        raise ValueError("accept_language must be an HTTP language list, e.g. 'zh-CN,zh;q=0.9'")
    return value


def recommended_headers(
    profile: str,
    *,
    include_user_agent: bool = True,
    platform: str | None = None,
    user_agent: str | None = None,
    accept_language: str | None = None,
    request_kind: str | None = None,
    include_client_hints: bool = True,
) -> dict[str, str]:
    """Build a fresh, ordered header example including the profile UA when available.

    Set include_user_agent=False to omit the suggested UA. Explicit user_agent wins.

    Browser examples default to direct HTTPS navigation. Use request_kind="api"
    to omit navigation metadata and use a neutral Accept. The caller supplies
    origin, referrer, body headers and any application-specific preferences.
    """
    profile = validate_profile(profile)
    family = _family(profile)
    values: dict[str, str] = {}
    key = _platform_key(profile, platform)
    if request_kind not in (None, "navigation", "api"):
        raise ValueError("request_kind must be 'navigation', 'api' or None")
    if request_kind == "navigation" and family not in {"chrome", "edge", "firefox", "safari"}:
        raise ValueError(f"{profile} has no browser navigation preset")
    if not isinstance(include_client_hints, bool):
        raise TypeError("include_client_hints must be a bool")
    if user_agent is not None:
        if not isinstance(user_agent, str) or not user_agent.strip() or (
            user_agent[0].isspace() or re.search(r"[\x00-\x1f\x7f]", user_agent)
        ):
            raise ValueError("user_agent must be a non-empty HTTP header value")
        user_agent.encode("latin-1")
    elif include_user_agent:
        user_agent = _user_agent(profile, key)
    if user_agent is not None:
        values["User-Agent"] = user_agent
    values["Connection"] = "keep-alive"

    if family in {"chrome", "edge"}:
        match = re.search(r"(\d+)", profile)
        version = int(match.group(1)) if match else 0
        if include_client_hints:
            values["sec-ch-ua"] = _chromium_brands(version, family)
            values["sec-ch-ua-mobile"] = "?1" if key == "android" else "?0"
            platform_name = "Android" if key in _ANDROID else _DESKTOP_PLATFORMS[key][0]
            values["sec-ch-ua-platform"] = f'"{platform_name}"'
        values["upgrade-insecure-requests"] = "1"
        values["Accept"] = (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,image/apng,*/*;q=0.8,"
            "application/signed-exchange;v=b3;q=0.7"
        )
        values["Sec-Fetch-Site"] = "none"
        values["Sec-Fetch-Mode"] = "navigate"
        values["Sec-Fetch-User"] = "?1"
        values["Sec-Fetch-Dest"] = "document"
        if family == "edge" and version in {99, 101}:
            values["Accept"] = (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/webp,image/apng,*/*;q=0.8,"
                "application/signed-exchange;v=b3;q=0.9"
            )
        if family == "chrome" and version >= 155:
            values["Accept"] = values["Accept"].replace("image/avif,", "image/jxl,image/avif,")
        values["Accept-Encoding"] = (
            "gzip, deflate, br, zstd" if version >= 123 else "gzip, deflate, br"
        )
        values["Accept-Language"] = "en-US,en;q=0.9"
        if version >= 124:
            values["priority"] = "u=0, i"
    elif family == "firefox":
        match = re.search(r"(\d+)", profile)
        version = 128 if profile == "tor145" else int(match.group(1))
        values["Accept"] = (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,*/*;q=0.8"
        )
        values["Accept-Language"] = "en-US,en;q=0.5"
        if version >= 132:
            values["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        values["Accept-Encoding"] = (
            "gzip, deflate, br, zstd" if version >= 126 else "gzip, deflate, br"
        )
        values["Upgrade-Insecure-Requests"] = "1"
        values["Sec-Fetch-Dest"] = "document"
        values["Sec-Fetch-Mode"] = "navigate"
        values["Sec-Fetch-Site"] = "none"
        values["Sec-Fetch-User"] = "?1"
        if version >= 128:
            values["priority"] = "u=0, i"
        values["TE"] = "trailers"
        if profile == "tor145":
            values["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
            values["Sec-GPC"] = "1"
    elif family == "safari":
        values["Accept"] = (
            "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        )
        if profile in _MODERN_SAFARI:
            values["priority"] = "u=0, i"
            values["Sec-Fetch-Dest"] = "document"
            values["Sec-Fetch-Mode"] = "navigate"
            values["Sec-Fetch-Site"] = "none"
        values["Accept-Encoding"] = "gzip, deflate, br"
        values["Accept-Language"] = "en-US,en;q=0.9"
    elif family == "okhttp":
        values["Connection"] = "Keep-Alive"
        values["Accept-Encoding"] = "gzip"
    elif profile == "node_h1":
        values.update({"Accept": "*/*", "Accept-Language": "*", "Sec-Fetch-Mode": "cors",
                       "Accept-Encoding": "gzip, deflate"})
    elif profile in {"curl_openssl", "windows_curl_schannel"}:
        values.pop("Connection")
        values["Accept"] = "*/*"
        values["Accept-Encoding"] = "identity"
    elif family == "go":
        values.pop("Connection")
        values["Accept-Encoding"] = "gzip"
    elif family == "java":
        values["Accept"] = (
            "text/html, image/gif, image/jpeg, *; q=.2, */*; q=.2"
            if profile == "java8_jsse"
            else "text/html, image/gif, image/jpeg, */*; q=0.2"
        )
        values["Accept-Encoding"] = "identity"
    elif family == "httpx":
        values["Accept"] = "*/*"
        values["Accept-Encoding"] = "gzip, deflate, br, zstd"
    elif family == "python":
        from requests.utils import default_headers

        defaults = default_headers()
        defaults.pop("User-Agent", None)
        values.update(defaults)
    else:
        # TLS engines and app-specific templates do not define HTTP identity.
        # This is a minimal Requests-compatible application example, not a
        # claim about native Node/.NET/curl/360/Mesh/MMS default headers.
        values["Accept"] = "*/*"
        values["Accept-Encoding"] = "identity"

    if request_kind == "api":
        for name in tuple(values):
            if name.lower().startswith("sec-fetch-") or name.lower() in {
                "upgrade-insecure-requests", "priority",
            }:
                del values[name]
        values["Accept"] = "*/*"
    if accept_language is not None:
        values["Accept-Language"] = _check_language(accept_language)

    if "Accept-Encoding" in values:
        from urllib3.response import BaseHTTPResponse

        supported = BaseHTTPResponse.CONTENT_DECODERS
        values["Accept-Encoding"] = ", ".join(
            coding for coding in values["Accept-Encoding"].split(", ")
            if coding == "identity" or coding in supported
        )

    # Keep optional application fields that do not have a native order slot.
    ordered = {name: values.pop(name) for name in header_order(profile) if name in values}
    ordered.update(values)
    return ordered
