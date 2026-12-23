"""Scoped TLS transport profiles for standard requests."""

from __future__ import annotations

__version__ = "0.3.1"

from .adapter import Adapter
from .diagnostics import diagnostics, profile_info
from .headers import recommended_headers
from .patch import disable, enable
from .profiles import available_profiles
from .session import Session

__all__ = [
    "__version__",
    "enable",
    "disable",
    "Session",
    "available_profiles",
    "recommended_headers",
    "diagnostics",
    "Adapter",
    "profile_info",
]
