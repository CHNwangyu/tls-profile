"""Runtime compatibility checks for the user's installed requests stack."""

from __future__ import annotations

import re


SUPPORTED_REQUESTS = ((2, 30), (2, 35))
SUPPORTED_URLLIB3 = ((2, 0, 2), (2, 9))


def _release(version: str) -> tuple[int, ...]:
    match = re.match(r"^\s*(\d+)\.(\d+)(?:\.(\d+))?", version)
    if match is None:
        raise RuntimeError(f"Unrecognized package version: {version!r}")
    return tuple(int(value) for value in match.groups(default="0"))


def _check_range(
    package: str,
    version: str,
    supported: tuple[tuple[int, ...], tuple[int, ...]],
) -> None:
    parsed = _release(version)
    lower, upper_exclusive = supported
    if not (lower <= parsed < upper_exclusive):
        raise RuntimeError(
            f"{package} {version} is outside the supported range "
            f"{'.'.join(map(str, lower))} <= version < "
            f"{'.'.join(map(str, upper_exclusive))}"
        )


def check_runtime() -> None:
    import requests
    import urllib3

    _check_range("requests", requests.__version__, SUPPORTED_REQUESTS)
    _check_range("urllib3", urllib3.__version__, SUPPORTED_URLLIB3)
