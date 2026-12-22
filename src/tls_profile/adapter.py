"""Requests adapter backed by a profile-owned urllib3 pool manager."""

from __future__ import annotations

from typing import Any
from contextlib import contextmanager
from types import SimpleNamespace

from requests.adapters import DEFAULT_POOLBLOCK, DEFAULT_POOLSIZE, DEFAULT_RETRIES
from requests.adapters import HTTPAdapter
from requests.utils import get_auth_from_url

from ._compat import check_runtime
from ._templates import _validate_transport_options
from .profiles import validate_profile
from .transport import PoolManager, ProxyManager, socks_proxy_manager_class


@contextmanager
def _legacy_tls_request_context(adapter: Any, request: Any, stream: Any = False,
                                timeout: Any = None, verify: Any = True,
                                cert: Any = None, proxies: Any = None):
    # Requests before 2.32.2 do not put verify/cert into the pool key.
    if hasattr(HTTPAdapter, "get_connection_with_tls_context") or not request.url.lower().startswith("https://"):
        yield
        return
    from .transport.poolmanager import _LEGACY_TLS_SETTINGS
    trust = SimpleNamespace(ca_certs=None, ca_cert_dir=None, cert_file=None,
                            key_file=None, cert_reqs=None)
    HTTPAdapter.cert_verify(adapter, trust, request.url, verify, cert)
    token = _LEGACY_TLS_SETTINGS.set(vars(trust))
    try:
        yield
    finally:
        _LEGACY_TLS_SETTINGS.reset(token)


@contextmanager
def _requests_body_errors(request: Any):
    # A coalesced H2 HEADERS/DATA read can detect a short body before Requests
    # creates its Response. HTTPAdapter maps that ProtocolError to ConnectionError;
    # use the same public exception as a short body detected by iter_content().
    from requests.exceptions import ChunkedEncodingError, ConnectionError
    from urllib3.exceptions import IncompleteRead, MaxRetryError, ProtocolError

    try:
        yield
    except ConnectionError as exc:
        protocol = exc.args[0] if exc.args else None
        if isinstance(protocol, MaxRetryError):
            protocol = protocol.reason
        if isinstance(protocol, ProtocolError) and any(
            isinstance(part, IncompleteRead) for part in protocol.args
        ):
            raise ChunkedEncodingError(
                protocol, request=request, response=exc.response,
            ) from exc
        raise


class Adapter(HTTPAdapter):
    """A requests HTTPAdapter with an isolated TLS transport boundary."""

    def __init__(
        self,
        profile: str,
        *,
        pool_connections: int = DEFAULT_POOLSIZE,
        pool_maxsize: int = DEFAULT_POOLSIZE,
        max_retries: int = DEFAULT_RETRIES,
        pool_block: bool = DEFAULT_POOLBLOCK,
        tls_error_retry: bool = True,
        legacy_server_connect: bool = False,
        allow_unsafe_legacy_renegotiation: bool = False,
    ) -> None:
        check_runtime()
        _validate_transport_options(tls_error_retry, legacy_server_connect, allow_unsafe_legacy_renegotiation)
        self.tls_profile_name = validate_profile(profile)
        self.tls_error_retry = tls_error_retry
        self.legacy_server_connect = legacy_server_connect
        self.allow_unsafe_legacy_renegotiation = (
            allow_unsafe_legacy_renegotiation
        )
        super().__init__(
            pool_connections=pool_connections,
            pool_maxsize=pool_maxsize,
            max_retries=max_retries,
            pool_block=pool_block,
        )

    def send(self, request: Any, *args: Any, **kwargs: Any) -> Any:
        from .transport.connectionpool import _tls_retry_context
        with _tls_retry_context(self.tls_error_retry), _requests_body_errors(request), _legacy_tls_request_context(self, request, *args, **kwargs):
            return super().send(request, *args, **kwargs)

    def init_poolmanager(
        self,
        connections: int,
        maxsize: int,
        block: bool = DEFAULT_POOLBLOCK,
        **pool_kwargs: Any,
    ) -> None:
        self._pool_connections = connections
        self._pool_maxsize = maxsize
        self._pool_block = block
        configured_pool_kwargs = dict(
            getattr(self, "_tls_profile_pool_kwargs", {})
        )
        configured_pool_kwargs.update(pool_kwargs)
        self.poolmanager = PoolManager(
            profile=self.tls_profile_name,
            config=getattr(self, '_tls_profile_config', None),
            num_pools=connections,
            maxsize=maxsize,
            block=block,
            legacy_server_connect=self.legacy_server_connect,
            allow_unsafe_legacy_renegotiation=(
                self.allow_unsafe_legacy_renegotiation
            ),
            **configured_pool_kwargs,
        )

    def proxy_manager_for(self, proxy: str, **proxy_kwargs: Any) -> Any:
        cached = self.proxy_manager.get(proxy)
        if cached is not None:
            return cached

        if proxy.lower().startswith("socks"):
            username, password = get_auth_from_url(proxy)
            manager_type = socks_proxy_manager_class()
            manager = manager_type(
                proxy_url=proxy,
                profile=self.tls_profile_name,
                username=username,
                password=password,
                num_pools=self._pool_connections,
                maxsize=self._pool_maxsize,
                block=self._pool_block,
                legacy_server_connect=self.legacy_server_connect,
                allow_unsafe_legacy_renegotiation=(
                    self.allow_unsafe_legacy_renegotiation
                ),
                **getattr(self, "_tls_profile_pool_kwargs", {}),
                **proxy_kwargs,
            )
            self.proxy_manager[proxy] = manager
            return manager

        manager = ProxyManager(
            proxy_url=proxy,
            profile=self.tls_profile_name,
            proxy_headers=self.proxy_headers(proxy),
            num_pools=self._pool_connections,
            maxsize=self._pool_maxsize,
            block=self._pool_block,
            legacy_server_connect=self.legacy_server_connect,
            allow_unsafe_legacy_renegotiation=(
                self.allow_unsafe_legacy_renegotiation
            ),
            **getattr(self, "_tls_profile_pool_kwargs", {}),
            **proxy_kwargs,
        )
        self.proxy_manager[proxy] = manager
        return manager

    def __getstate__(self) -> dict[str, Any]:
        state = super().__getstate__()
        state["tls_profile_name"] = self.tls_profile_name
        state["tls_error_retry"] = self.tls_error_retry
        state["legacy_server_connect"] = self.legacy_server_connect
        state["allow_unsafe_legacy_renegotiation"] = (
            self.allow_unsafe_legacy_renegotiation
        )
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        state = state.copy()
        retry = state.pop("tls_error_retry", True)
        legacy = state.pop("legacy_server_connect", False)
        unsafe = state.pop("allow_unsafe_legacy_renegotiation", False)
        _validate_transport_options(retry, legacy, unsafe)
        self.tls_profile_name = validate_profile(state.pop("tls_profile_name"))
        self.tls_error_retry = retry
        self.legacy_server_connect = legacy
        self.allow_unsafe_legacy_renegotiation = unsafe
        super().__setstate__(state)
