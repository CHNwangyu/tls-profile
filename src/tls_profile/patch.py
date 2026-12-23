"""Install the scoped TLS transport as a requests HTTPAdapter patch."""

from __future__ import annotations

import threading
import weakref
from collections.abc import Mapping, MutableMapping
from types import MethodType
from typing import Any

from .adapter import Adapter
from ._compat import check_runtime
from ._templates import _validate_transport_options
from .profiles import _TLSConfig, _parse_config, _random_profile, validate_profile


_LOCK = threading.RLock()
_IN_FLIGHT_DONE = threading.Condition(_LOCK)
_PATCHED_SEND: Any = None
_LOCAL = threading.local()
_ACTIVE_PROFILE: str | None = None
_ACTIVE_CONFIG: _TLSConfig | None = None
# Keep the previous choice across disable() without keeping the patch active.
_LAST_ENABLED_PROFILE: str | None = None
_ACTIVE_TLS_ERROR_RETRY = False
_ACTIVE_LEGACY_SERVER_CONNECT = False
_ACTIVE_UNSAFE_LEGACY_RENEGOTIATION = False
_IN_FLIGHT_SENDS = 0
_DISABLING = False
# HTTPAdapter subclasses can be unhashable or compare equal by value.
_UPGRADED_ADAPTERS: weakref.WeakValueDictionary[int, Any] = weakref.WeakValueDictionary()
_MANAGED = (
    "poolmanager", "init_poolmanager", "proxy_manager_for", "tls_profile_name",
    "legacy_server_connect", "allow_unsafe_legacy_renegotiation",
    "_tls_profile_pool_kwargs", "_tls_profile_original", "_tls_profile_config",
)


def _clear_proxy_managers(adapter: Any) -> None:
    managers = getattr(adapter, "proxy_manager", None)
    if managers is None:
        return
    error = None
    for manager in tuple(managers.values()):
        try:
            _restore_profile_proxy_manager(manager, adapter)
            manager.clear()
        except Exception as exc:
            if error is None:
                error = exc
    managers.clear()
    if error is not None:
        raise error


def _restore_profile_proxy_manager(manager: Any, adapter: Any) -> None:
    if getattr(manager, "_tls_profile_adapter", None) is not adapter:
        return
    from .transport.poolmanager import _unbind_legacy_pool_keys
    _unbind_legacy_pool_keys(manager)
    if manager._tls_profile_mode == "public-pool-factory":
        for pool in manager._tls_profile_pools:
            if pool._tls_profile_adapter is not adapter:
                continue
            pool.conn_kw.clear()
            pool.conn_kw.update(pool._tls_profile_original_conn_kw)
            had_profile, original_profile = (
                pool._tls_profile_original_profile_name
            )
            if had_profile:
                pool.tls_profile_name = original_profile
            elif hasattr(pool, "tls_profile_name"):
                delattr(pool, "tls_profile_name")
            for name in (
                "_tls_profile_adapter",
                "_tls_profile_original_conn_kw",
                "_tls_profile_original_profile_name",
            ):
                delattr(pool, name)
        for name, original in manager._tls_profile_original_factories.items():
            setattr(manager, name, original)
        for name in (
            "_tls_profile_mode",
            "_tls_profile_pools",
            "_tls_profile_original_factories",
            "_tls_profile_adapter",
        ):
            delattr(manager, name)
        return

    manager._new_pool = manager._tls_profile_original_new_pool
    manager.pool_classes_by_scheme = manager._tls_profile_original_pool_classes
    manager.connection_pool_kw.clear()
    manager.connection_pool_kw.update(
        manager._tls_profile_original_pool_kwargs
    )
    for name in (
        "_tls_profile_mode",
        "_tls_profile_adapter",
        "_tls_profile_original_new_pool",
        "_tls_profile_original_pool_classes",
        "_tls_profile_original_pool_kwargs",
    ):
        delattr(manager, name)


def _snapshot(adapter: Any) -> dict[str, Any]:
    return {k: adapter.__dict__[k] for k in _MANAGED if k in adapter.__dict__}


def _restore_attributes(adapter: Any, attributes: dict[str, Any]) -> None:
    for name in _MANAGED:
        if name not in attributes:
            adapter.__dict__.pop(name, None)
    adapter.__dict__.update(attributes)


def _restore_adapter(adapter: Any) -> None:
    original = getattr(adapter, "_tls_profile_original", None)
    if original is None:
        return
    try:
        try:
            adapter.poolmanager.clear()
        finally:
            _clear_proxy_managers(adapter)
    finally:
        # Keep application-specific pool classes, key functions and SSL state.
        # Calling a subclass constructor here can lose settings or fail.
        _restore_attributes(adapter, original["attributes"])


def _install_profile_on_proxy_manager(manager: Any, adapter: Any) -> None:
    from .transport.connectionpool import H2_AVAILABLE, HTTPSProxyConnectionPool
    from .transport.poolmanager import (
        _ssl_context_from_pool_kwargs,
        socks_proxy_pool_classes,
    )

    if getattr(manager, "_tls_profile_adapter", None) is adapter:
        return
    required = ("_new_pool", "connection_pool_kw", "pool_classes_by_scheme")
    if any(not hasattr(manager, name) for name in required):
        factory_names = tuple(
            name
            for name in ("connection_from_url", "connection_from_host")
            if callable(getattr(manager, name, None))
        )
        if not factory_names:
            raise TypeError(
                "custom proxy_manager_for() must return a manager with "
                "connection_from_url() or connection_from_host()"
            )
        manager._tls_profile_adapter = adapter
        manager._tls_profile_mode = "public-pool-factory"
        manager._tls_profile_pools = []
        manager._tls_profile_original_factories = {
            name: getattr(manager, name)
            for name in factory_names
        }

        def profile_pool(pool: Any, expected_scheme: str | None) -> Any:
            if (getattr(pool, "scheme", None) or expected_scheme) != "https":
                return pool
            if getattr(pool, "_tls_profile_adapter", None) is adapter:
                return pool
            if not isinstance(
                getattr(pool, "conn_kw", None),
                MutableMapping,
            ):
                raise TypeError(
                    "custom proxy manager HTTPS pools must expose a "
                    "mutable urllib3-style conn_kw mapping"
                )
            if not hasattr(pool, "ConnectionCls"):
                raise TypeError(
                    "custom proxy manager HTTPS pools must expose "
                    "ConnectionCls"
                )
            original_conn_kw = dict(pool.conn_kw)
            original_profile = getattr(pool, "tls_profile_name", None)
            had_profile = hasattr(pool, "tls_profile_name")
            context = dict(pool.conn_kw)
            context.update(
                getattr(adapter, "_tls_profile_pool_kwargs", {})
            )
            context["tls_profile_name"] = adapter.tls_profile_name
            ssl_context = _ssl_context_from_pool_kwargs(
                profile=adapter.tls_profile_name,
                config=adapter._tls_profile_config,
                allow_h2=False,
                legacy_server_connect=adapter.legacy_server_connect,
                allow_unsafe_legacy_renegotiation=(
                    adapter.allow_unsafe_legacy_renegotiation
                ),
                context=context,
            )
            if ssl_context is context.get("ssl_context"):
                return pool
            # _profile_context already restricted the protocols for this
            # HTTP/1.1 transport. In particular it preserves an empty ALPN.
            pool.conn_kw.update(
                getattr(adapter, "_tls_profile_pool_kwargs", {})
            )
            pool.conn_kw["ssl_context"] = ssl_context
            pool.tls_profile_name = adapter.tls_profile_name
            pool._tls_profile_adapter = adapter
            pool._tls_profile_original_conn_kw = original_conn_kw
            pool._tls_profile_original_profile_name = (
                had_profile,
                original_profile,
            )
            manager._tls_profile_pools.append(pool)
            return pool

        for name, original in manager._tls_profile_original_factories.items():
            def make_profiled_factory(
                factory_name: str,
                factory: Any,
            ) -> Any:
                def profiled_factory(
                    proxy_manager: Any,
                    *args: Any,
                    **kwargs: Any,
                ) -> Any:
                    pool = factory(*args, **kwargs)
                    if factory_name == "connection_from_url":
                        from urllib.parse import urlsplit

                        url = args[0] if args else kwargs.get("url", "")
                        expected_scheme = urlsplit(url).scheme
                    else:
                        expected_scheme = kwargs.get("scheme")
                        if expected_scheme is None and len(args) > 2:
                            expected_scheme = args[2]
                    return profile_pool(pool, expected_scheme)

                return profiled_factory

            setattr(
                manager,
                name,
                MethodType(make_profiled_factory(name, original), manager),
            )
        return

    manager._tls_profile_mode = "new-pool-hook"

    original_new_pool = manager._new_pool
    original_pool_classes = manager.pool_classes_by_scheme
    original_pool_kwargs = dict(manager.connection_pool_kw)
    pool_classes = dict(original_pool_classes)
    if "_socks_options" in manager.connection_pool_kw:
        pool_classes["https"] = socks_proxy_pool_classes()["https"]
    else:
        pool_classes["https"] = HTTPSProxyConnectionPool
    manager.pool_classes_by_scheme = pool_classes
    for key, value in getattr(adapter, "_tls_profile_pool_kwargs", {}).items():
        manager.connection_pool_kw.setdefault(key, value)
    manager._tls_profile_adapter = adapter
    manager._tls_profile_original_new_pool = original_new_pool
    manager._tls_profile_original_pool_classes = original_pool_classes
    manager._tls_profile_original_pool_kwargs = original_pool_kwargs

    def profiled_new_pool(
        proxy_manager: Any,
        scheme: str,
        host: str,
        port: int | None,
        request_context: dict[str, Any] | None = None,
    ) -> Any:
        context = dict(request_context or proxy_manager.connection_pool_kw)
        if scheme == "https":
            profile = adapter.tls_profile_name
            context["tls_profile_name"] = profile
            use_h2 = H2_AVAILABLE
            ssl_context = _ssl_context_from_pool_kwargs(
                profile=profile,
                config=adapter._tls_profile_config,
                allow_h2=use_h2,
                legacy_server_connect=adapter.legacy_server_connect,
                allow_unsafe_legacy_renegotiation=(
                    adapter.allow_unsafe_legacy_renegotiation
                ),
                context=context,
            )
            context["ssl_context"] = ssl_context
        return original_new_pool(
            scheme,
            host,
            port,
            request_context=context,
        )

    manager._new_pool = MethodType(profiled_new_pool, manager)


def _profile_proxy_manager_for(
    adapter: Any,
    proxy: str,
    **proxy_kwargs: Any,
) -> Any:
    original = adapter._tls_profile_original["proxy_manager_for"]
    manager = original(proxy, **proxy_kwargs)
    from .transport.poolmanager import _bind_legacy_pool_keys
    if hasattr(manager, "key_fn_by_scheme"):
        _bind_legacy_pool_keys(manager)
    _install_profile_on_proxy_manager(manager, adapter)
    return manager


def _upgrade_adapter(
    adapter: Any,
    profile: str,
    *,
    config: _TLSConfig | None = None,
    legacy_server_connect: bool,
    allow_unsafe_legacy_renegotiation: bool,
) -> None:
    from .transport.poolmanager import _application_context

    if isinstance(adapter, Adapter):
        return
    with _LOCK:
        original = getattr(adapter, "_tls_profile_original", None)
        if original is not None and (
            adapter.tls_profile_name == profile
            and adapter._tls_profile_config == config
            and adapter.legacy_server_connect == legacy_server_connect
            and adapter.allow_unsafe_legacy_renegotiation == allow_unsafe_legacy_renegotiation
        ):
            return
        previous = _snapshot(adapter)
        old = adapter.poolmanager
        if original is None:
            options = getattr(old, "connection_pool_kw", {})
            # A caller-owned SSLContext may contain private keys, callbacks and
            # trust settings which cannot be copied into the private SSL module.
            if _application_context(options) is not None:
                return
            original = {
                "attributes": previous,
                "proxy_manager_for": adapter.proxy_manager_for,
                "pool_kwargs": {k: v for k, v in options.items() if k not in {"maxsize", "block"}},
            }

        try:
            adapter._tls_profile_original = original
            adapter.tls_profile_name = profile
            adapter._tls_profile_config = config
            adapter.legacy_server_connect = legacy_server_connect
            adapter.allow_unsafe_legacy_renegotiation = allow_unsafe_legacy_renegotiation
            adapter._tls_profile_pool_kwargs = dict(original["pool_kwargs"])
            adapter.init_poolmanager = MethodType(Adapter.init_poolmanager, adapter)
            adapter.proxy_manager_for = MethodType(_profile_proxy_manager_for, adapter)
            adapter.init_poolmanager(
                adapter._pool_connections, adapter._pool_maxsize,
                block=adapter._pool_block, **adapter._tls_profile_pool_kwargs,
            )
            old.clear()
            _clear_proxy_managers(adapter)
            _UPGRADED_ADAPTERS[id(adapter)] = adapter
        except BaseException:
            _restore_attributes(adapter, previous)
            raise


def _make_send(original_send: Any) -> Any:
    # A third-party wrapper may retain this function after uninstall. Capture
    # its own predecessor, never a mutable global pointing back to that wrapper.
    def send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        global _IN_FLIGHT_SENDS
        depth = getattr(_LOCAL, "depth", 0)
        with _LOCK:
            while _DISABLING and not depth and send is _PATCHED_SEND:
                if getattr(_LOCAL, "restoring", False):
                    raise RuntimeError("cannot send while restoring a requests adapter")
                _IN_FLIGHT_DONE.wait()
            active = send is _PATCHED_SEND and _ACTIVE_PROFILE is not None
            if active:
                _IN_FLIGHT_SENDS += 1
                _LOCAL.depth = depth + 1
        if not active:
            return original_send(self, request, *args, **kwargs)
        try:
            if not request.url.lower().startswith("https://") or isinstance(self, Adapter):
                return original_send(self, request, *args, **kwargs)
            with _LOCK:
                _upgrade_adapter(
                    self, _ACTIVE_PROFILE,
                    config=_ACTIVE_CONFIG,
                    legacy_server_connect=_ACTIVE_LEGACY_SERVER_CONNECT,
                    allow_unsafe_legacy_renegotiation=_ACTIVE_UNSAFE_LEGACY_RENEGOTIATION,
                )
                retry = getattr(self, "tls_error_retry", _ACTIVE_TLS_ERROR_RETRY)
            if not hasattr(self, "_tls_profile_original"):
                return original_send(self, request, *args, **kwargs)
            from .adapter import _legacy_tls_request_context, _requests_body_errors
            from .transport.connectionpool import _tls_retry_context
            with (
                _tls_retry_context(retry),
                _requests_body_errors(request),
                _legacy_tls_request_context(self, request, *args, **kwargs),
            ):
                return original_send(self, request, *args, **kwargs)
        finally:
            with _IN_FLIGHT_DONE:
                _LOCAL.depth = depth
                _IN_FLIGHT_SENDS -= 1
                if _IN_FLIGHT_SENDS == 0:
                    _IN_FLIGHT_DONE.notify_all()

    send.__wrapped__ = original_send
    return send


def enable(
    profile: str | Mapping[str, object],
    *,
    tls_error_retry: bool = False,
    legacy_server_connect: bool = False,
    allow_unsafe_legacy_renegotiation: bool = False,
) -> str:
    """Patch Requests and return the selected profile name.

    A non-empty mapping without "base" uses TLS_DEFAULTS.json and may
    include a "name" (default "custom"). Supply "base" instead to inherit a
    built-in profile. Ordered IANA lists set cipher_suites, supported_groups,
    key_share_groups, signature_algorithms and extension_order. Optional TLS
    extension controls and http2 settings use the same format as TLS_TEMPLATES.json.
    "random" selects once per call, skipping the previous JA4 baseline.
    Finish all requests and close streamed responses before selecting again.
    """
    global _PATCHED_SEND, _ACTIVE_PROFILE, _ACTIVE_CONFIG, _LAST_ENABLED_PROFILE
    global _ACTIVE_LEGACY_SERVER_CONNECT, _ACTIVE_UNSAFE_LEGACY_RENEGOTIATION
    global _DISABLING, _ACTIVE_TLS_ERROR_RETRY
    check_runtime()
    _validate_transport_options(tls_error_retry, legacy_server_connect, allow_unsafe_legacy_renegotiation)
    config = _parse_config(profile) if isinstance(profile, Mapping) else None
    random_mode = isinstance(profile, str) and profile.strip().lower() == "random"
    if config is not None:
        # Validate the native policy before replacing a working patch.
        from ._native_bridge import _validate_template
        _validate_template(config)
        profile = config.name
    elif not random_mode:
        profile = validate_profile(profile)
    with _LOCK:
        if _DISABLING:
            raise RuntimeError(
                "cannot enable requests TLS patch while disable() is "
                "waiting for in-flight HTTPS requests"
            )
        if random_mode:
            if _IN_FLIGHT_SENDS:
                raise RuntimeError("cannot switch profiles during an active request")
            profile = _random_profile(_LAST_ENABLED_PROFILE)
        elif _ACTIVE_PROFILE is not None and _ACTIVE_PROFILE != profile:
            raise RuntimeError(
                "requests transport is already patched for "
                f"{_ACTIVE_PROFILE!r}; cannot switch to {profile!r}"
            )
        import requests.adapters

        adapter_type = requests.adapters.HTTPAdapter
        if _PATCHED_SEND is None:
            _PATCHED_SEND = _make_send(adapter_type.send)
            adapter_type.send = _PATCHED_SEND
        elif _IN_FLIGHT_SENDS and (
            config != _ACTIVE_CONFIG
            or legacy_server_connect != _ACTIVE_LEGACY_SERVER_CONNECT
            or allow_unsafe_legacy_renegotiation != _ACTIVE_UNSAFE_LEGACY_RENEGOTIATION
        ):
            raise RuntimeError("cannot replace TLS pools during an active request")
        _ACTIVE_PROFILE = profile
        _ACTIVE_CONFIG = config
        _LAST_ENABLED_PROFILE = config.base if config is not None else profile
        _ACTIVE_TLS_ERROR_RETRY = tls_error_retry
        _ACTIVE_LEGACY_SERVER_CONNECT = legacy_server_connect
        _ACTIVE_UNSAFE_LEGACY_RENEGOTIATION = (
            allow_unsafe_legacy_renegotiation
        )
        return profile


def disable() -> None:
    """Remove the global requests adapter patch.

    Wait for all requests sends to finish before restoring upgraded adapters.
    """
    global _PATCHED_SEND, _ACTIVE_PROFILE, _ACTIVE_CONFIG
    global _ACTIVE_LEGACY_SERVER_CONNECT, _ACTIVE_UNSAFE_LEGACY_RENEGOTIATION
    global _DISABLING, _ACTIVE_TLS_ERROR_RETRY
    with _LOCK:
        if _PATCHED_SEND is None:
            return
        import requests.adapters

        if getattr(_LOCAL, "depth", 0) or getattr(_LOCAL, "restoring", False):
            raise RuntimeError("disable() cannot wait for its own requests operation")
        if _DISABLING:
            while _DISABLING:
                _IN_FLIGHT_DONE.wait()
            return
        _DISABLING = True
        error = None
        try:
            while _IN_FLIGHT_SENDS:
                _IN_FLIGHT_DONE.wait()
            _LOCAL.restoring = True
            try:
                for adapter in list(_UPGRADED_ADAPTERS.values()):
                    try:
                        _restore_adapter(adapter)
                    except Exception as exc:
                        if error is None:
                            error = exc
            finally:
                _UPGRADED_ADAPTERS.clear()
                if requests.adapters.HTTPAdapter.send is _PATCHED_SEND:
                    requests.adapters.HTTPAdapter.send = _PATCHED_SEND.__wrapped__
                _PATCHED_SEND = None
                _ACTIVE_PROFILE = None
                _ACTIVE_CONFIG = None
                _ACTIVE_TLS_ERROR_RETRY = False
                _ACTIVE_LEGACY_SERVER_CONNECT = False
                _ACTIVE_UNSAFE_LEGACY_RENEGOTIATION = False
        finally:
            _LOCAL.restoring = False
            _DISABLING = False
            _IN_FLIGHT_DONE.notify_all()
        if error is not None:
            raise error


def _patch_snapshot() -> tuple[str | None, _TLSConfig | None]:
    """Read the profile and its immutable mapping from one activation."""
    with _LOCK:
        if _DISABLING:
            return None, None
        return _ACTIVE_PROFILE, _ACTIVE_CONFIG
