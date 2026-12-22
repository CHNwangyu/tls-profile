"""Pool managers that bind every connection pool to one profile."""

from __future__ import annotations

from typing import Any
from contextvars import ContextVar

from urllib3.poolmanager import PoolManager as _PoolManager
from urllib3.poolmanager import ProxyManager as _ProxyManager

from ..profiles import _TLSConfig
from .connectionpool import (
    _TLSRetryMixin,
    HTTPConnectionPool,
    H2_AVAILABLE,
    HTTP2Connection,
    HTTPSConnectionPool,
    HTTPSProxyConnectionPool,
)


_LEGACY_TLS_SETTINGS: ContextVar[dict[str, Any] | None] = ContextVar(
    "tls_profile_legacy_request_trust", default=None
)


def _bind_legacy_pool_keys(manager: Any) -> None:
    if getattr(manager, "_tls_profile_legacy_keys", False):
        return
    original = manager.key_fn_by_scheme
    manager._tls_profile_original_key_functions = original
    manager.key_fn_by_scheme = dict(original)
    for scheme, key_fn in original.items():
        if scheme != "https":
            continue
        def contextual_key(context: dict[str, Any], original_key: Any = key_fn) -> Any:
            settings = _LEGACY_TLS_SETTINGS.get()
            if settings is not None:
                context.update(settings)
            return original_key(context)
        manager.key_fn_by_scheme[scheme] = contextual_key
    manager._tls_profile_legacy_keys = True


def _unbind_legacy_pool_keys(manager: Any) -> None:
    original = getattr(manager, "_tls_profile_original_key_functions", None)
    if original is not None:
        manager.key_fn_by_scheme = original
        del manager._tls_profile_original_key_functions
        del manager._tls_profile_legacy_keys


_POOL_CLASSES = {
    "http": HTTPConnectionPool,
    "https": HTTPSConnectionPool,
}
_PROXY_POOL_CLASSES = {
    "http": HTTPConnectionPool,
    "https": HTTPSProxyConnectionPool,
}
_SOCKS_PROXY_MANAGER: type[Any] | None = None
_SOCKS_PROXY_POOL_CLASSES: dict[str, type[Any]] | None = None


def _application_context(context: dict[str, Any]) -> Any:
    from requests import adapters

    supplied = context.get("ssl_context")
    # Some 2.32.x releases inject Requests' shared public CA context.
    if supplied is getattr(adapters, "_preloaded_ssl_context", None):
        return None
    return supplied


def _ssl_context_from_pool_kwargs(
    *,
    profile: str,
    config: _TLSConfig | None = None,
    allow_h2: bool,
    legacy_server_connect: bool,
    allow_unsafe_legacy_renegotiation: bool,
    context: dict[str, Any],
) -> Any:
    supplied = _application_context(context)
    if supplied is not None:
        return supplied

    from requests.certs import where as requests_ca_bundle

    from .._native_bridge import create_default_context

    from os.path import exists

    # requests normally checks these after pool lookup; contexts load them here.
    for field, label in (("ca_certs", "a suitable TLS CA certificate bundle"),
                         ("ca_cert_dir", "a suitable TLS CA certificate bundle"),
                         ("cert_file", "the TLS certificate file"),
                         ("key_file", "the TLS key file")):
        path = context.get(field)
        if path and not exists(path):
            raise OSError(f"Could not find {label}, invalid path: {path}")

    capath = context.get("ca_cert_dir")
    ssl_context = create_default_context(
        profile=profile,
        config=config,
        allow_h2=allow_h2,
        cert_reqs=context.get("cert_reqs"),
        cert_file=context.get("cert_file"),
        key_file=context.get("key_file"),
        legacy_server_connect=legacy_server_connect,
        allow_unsafe_legacy_renegotiation=(
            allow_unsafe_legacy_renegotiation
        ),
        cafile=context.get("ca_certs") or (None if capath else requests_ca_bundle()),
        capath=capath,
    )
    ssl_context.tls_profile_name = profile
    return ssl_context


def socks_proxy_manager_class() -> type[Any]:
    global _SOCKS_PROXY_MANAGER, _SOCKS_PROXY_POOL_CLASSES
    if _SOCKS_PROXY_MANAGER is not None:
        return _SOCKS_PROXY_MANAGER

    try:
        from urllib3.contrib.socks import (
            SOCKSHTTPConnectionPool as _SOCKSHTTPConnectionPool,
        )
        from urllib3.contrib.socks import (
            SOCKSHTTPSConnectionPool as _SOCKSHTTPSConnectionPool,
        )
        from urllib3.contrib.socks import (
            SOCKSHTTPSConnection as _SOCKSHTTPSConnection,
        )
        from urllib3.contrib.socks import (
            SOCKSProxyManager as _SOCKSProxyManager,
        )
    except ImportError as exc:
        raise ImportError(
            "SOCKS proxy support requires PySocks; install "
            "'tls-profile[socks]'"
        ) from exc

    if H2_AVAILABLE:
        class SOCKSHTTP2Connection(_SOCKSHTTPSConnection, HTTP2Connection):
            pass

        socks_https_connection_cls = SOCKSHTTP2Connection
    else:
        socks_https_connection_cls = _SOCKSHTTPSConnection

    class SOCKSHTTPConnectionPool(_SOCKSHTTPConnectionPool):
        def __init__(
            self,
            *args: Any,
            tls_profile_name: str,
            **kwargs: Any,
        ) -> None:
            self.tls_profile_name = tls_profile_name
            super().__init__(*args, **kwargs)

    class SOCKSHTTPSConnectionPool(_TLSRetryMixin, _SOCKSHTTPSConnectionPool):
        ConnectionCls = socks_https_connection_cls

        def __init__(
            self,
            *args: Any,
            tls_profile_name: str,
            **kwargs: Any,
        ) -> None:
            self.tls_profile_name = tls_profile_name
            super().__init__(*args, **kwargs)
            if H2_AVAILABLE:
                self.conn_kw["tls_profile_name"] = tls_profile_name

    _SOCKS_PROXY_POOL_CLASSES = {
        "http": SOCKSHTTPConnectionPool,
        "https": SOCKSHTTPSConnectionPool,
    }

    class SOCKSProxyManager(_SOCKSProxyManager):
        def __init__(
            self,
            *,
            profile: str,
            proxy_url: str,
            legacy_server_connect: bool = False,
            allow_unsafe_legacy_renegotiation: bool = False,
            num_pools: int = 10,
            headers: Any = None,
            **connection_pool_kw: Any,
        ) -> None:
            self.tls_profile_name = profile
            self.legacy_server_connect = legacy_server_connect
            self.allow_unsafe_legacy_renegotiation = (
                allow_unsafe_legacy_renegotiation
            )
            super().__init__(
                proxy_url=proxy_url,
                num_pools=num_pools,
                headers=headers,
                **connection_pool_kw,
            )
            self.pool_classes_by_scheme = dict(_SOCKS_PROXY_POOL_CLASSES)
            _bind_legacy_pool_keys(self)

        def _new_pool(
            self,
            scheme: str,
            host: str,
            port: int,
            request_context: dict[str, Any] | None = None,
        ) -> Any:
            context = dict(request_context or self.connection_pool_kw)
            context["tls_profile_name"] = self.tls_profile_name
            if scheme == "https":
                ssl_context = _ssl_context_from_pool_kwargs(
                    profile=self.tls_profile_name,
                    allow_h2=H2_AVAILABLE,
                    legacy_server_connect=self.legacy_server_connect,
                    allow_unsafe_legacy_renegotiation=(
                        self.allow_unsafe_legacy_renegotiation
                    ),
                    context=context,
                )
                context["ssl_context"] = ssl_context
            return super()._new_pool(
                scheme,
                host,
                port,
                request_context=context,
            )

    _SOCKS_PROXY_MANAGER = SOCKSProxyManager
    return SOCKSProxyManager


def socks_proxy_pool_classes() -> dict[str, type[Any]]:
    socks_proxy_manager_class()
    assert _SOCKS_PROXY_POOL_CLASSES is not None
    return dict(_SOCKS_PROXY_POOL_CLASSES)


class PoolManager(_PoolManager):
    def __init__(
        self,
        *,
        profile: str,
        config: _TLSConfig | None = None,
        legacy_server_connect: bool = False,
        allow_unsafe_legacy_renegotiation: bool = False,
        num_pools: int = 10,
        headers: Any = None,
        **connection_pool_kw: Any,
    ) -> None:
        self.tls_profile_name = profile
        self._tls_profile_config = config
        self.legacy_server_connect = legacy_server_connect
        self.allow_unsafe_legacy_renegotiation = (
            allow_unsafe_legacy_renegotiation
        )
        super().__init__(
            num_pools=num_pools,
            headers=headers,
            **connection_pool_kw,
        )
        self.pool_classes_by_scheme = dict(_POOL_CLASSES)
        _bind_legacy_pool_keys(self)

    def _new_pool(
        self,
        scheme: str,
        host: str,
        port: int,
        request_context: dict[str, Any] | None = None,
    ) -> Any:
        context = dict(request_context or self.connection_pool_kw)
        context["tls_profile_name"] = self.tls_profile_name
        if scheme == "https":
            ssl_context = _ssl_context_from_pool_kwargs(
                profile=self.tls_profile_name,
                config=self._tls_profile_config,
                allow_h2=H2_AVAILABLE,
                legacy_server_connect=self.legacy_server_connect,
                allow_unsafe_legacy_renegotiation=(
                    self.allow_unsafe_legacy_renegotiation
                ),
                context=context,
            )
            context["ssl_context"] = ssl_context
        return super()._new_pool(
            scheme,
            host,
            port,
            request_context=context,
        )


class ProxyManager(_ProxyManager):
    def __init__(
        self,
        *,
        profile: str,
        proxy_url: str,
        legacy_server_connect: bool = False,
        allow_unsafe_legacy_renegotiation: bool = False,
        num_pools: int = 10,
        headers: Any = None,
        **connection_pool_kw: Any,
    ) -> None:
        self.tls_profile_name = profile
        self.legacy_server_connect = legacy_server_connect
        self.allow_unsafe_legacy_renegotiation = (
            allow_unsafe_legacy_renegotiation
        )
        super().__init__(
            proxy_url=proxy_url,
            num_pools=num_pools,
            headers=headers,
            **connection_pool_kw,
        )
        self.pool_classes_by_scheme = dict(_PROXY_POOL_CLASSES)
        _bind_legacy_pool_keys(self)

    def _new_pool(
        self,
        scheme: str,
        host: str,
        port: int,
        request_context: dict[str, Any] | None = None,
    ) -> Any:
        context = dict(request_context or self.connection_pool_kw)
        context["tls_profile_name"] = self.tls_profile_name
        if scheme == "https":
            ssl_context = _ssl_context_from_pool_kwargs(
                profile=self.tls_profile_name,
                allow_h2=H2_AVAILABLE,
                legacy_server_connect=self.legacy_server_connect,
                allow_unsafe_legacy_renegotiation=(
                    self.allow_unsafe_legacy_renegotiation
                ),
                context=context,
            )
            context["ssl_context"] = ssl_context
        return super()._new_pool(
            scheme,
            host,
            port,
            request_context=context,
        )
