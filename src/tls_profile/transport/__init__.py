"""Profile-owned urllib3 transport classes."""

import warnings

from .connectionpool import H2_AVAILABLE
from .poolmanager import PoolManager, ProxyManager, socks_proxy_manager_class

if not H2_AVAILABLE:
    warnings.warn(
        "h2 is unavailable; TLS profiles will negotiate HTTP/1.1 and "
        "the JA4 in profile_info() may differ from the negotiated configuration. Reinstall "
        "tls-profile with dependencies enabled.",
        RuntimeWarning,
        stacklevel=2,
    )

__all__ = ["PoolManager", "ProxyManager", "socks_proxy_manager_class"]
