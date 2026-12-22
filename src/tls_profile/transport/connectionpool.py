"""Connection pools that carry an explicit TLS profile identity."""

from __future__ import annotations

from typing import Any
from contextlib import contextmanager
from contextvars import ContextVar

from urllib3.connectionpool import HTTPConnectionPool as _HTTPConnectionPool
from urllib3.connectionpool import HTTPSConnectionPool as _HTTPSConnectionPool
from urllib3.exceptions import MaxRetryError, ProtocolError
from urllib3.exceptions import SSLError as _Urllib3SSLError

try:
    from .http2_connection import HTTP2Connection
    H2_AVAILABLE = True
except ImportError:
    HTTP2Connection = _HTTPSConnectionPool.ConnectionCls
    H2_AVAILABLE = False


class _ProfilePoolMixin:
    tls_profile_name: str

    def __init__(
        self,
        *args: Any,
        tls_profile_name: str,
        **kwargs: Any,
    ) -> None:
        if not tls_profile_name:
            raise ValueError("tls_profile_name is required")
        self.tls_profile_name = tls_profile_name
        super().__init__(*args, **kwargs)


class HTTPConnectionPool(_ProfilePoolMixin, _HTTPConnectionPool):
    pass


_TLS_ERROR_RETRY: ContextVar[bool] = ContextVar("tls_profile_error_retry", default=True)
_TLS_RETRY_STATE: ContextVar[set[int] | None] = ContextVar("tls_profile_retry_state", default=None)


@contextmanager
def _tls_retry_context(enabled: bool):
    token = _TLS_ERROR_RETRY.set(enabled)
    try:
        yield
    finally:
        _TLS_ERROR_RETRY.reset(token)


def _replay_position(body: Any, position: Any) -> int | None:
    # Never consume an iterator to find out whether it can be replayed.
    if not callable(getattr(body, "seek", None)):
        return None
    if position is None:
        try:
            position = body.tell()
        except (AttributeError, OSError, ValueError, TypeError):
            return None
    return position if isinstance(position, int) and position >= 0 else None


class _TLSRetryMixin:
    tls_profile_retry_count = 0

    def _is_retryable_h2_tls_error(self, exc: BaseException) -> bool:
        pending: list[BaseException] = [exc]
        visited: set[int] = set()
        while pending:
            current = pending.pop()
            if id(current) in visited:
                continue
            visited.add(id(current))
            if isinstance(current, (ConnectionResetError, BrokenPipeError)):
                return True
            text = str(current)
            if (
                "BAD_EXTENSION" in text
                or "UNEXPECTED_EOF_WHILE_READING" in text
                or "Connection reset by peer" in text
                or "RemoteDisconnected" in text
            ):
                return True
            if current.__cause__ is not None:
                pending.append(current.__cause__)
            if current.__context__ is not None:
                pending.append(current.__context__)
            reason = getattr(current, "reason", None)
            if isinstance(reason, BaseException):
                pending.append(reason)
            pending.extend(
                argument
                for argument in current.args
                if isinstance(argument, BaseException)
            )
        return False

    def urlopen(
        self,
        method: str,
        url: str,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        if not _TLS_ERROR_RETRY.get() or method.upper() not in {"GET", "HEAD", "OPTIONS", "TRACE"}:
            return super().urlopen(method, url, *args, **kwargs)
        body = args[0] if args else kwargs.get("body")
        position = None
        if body is not None and not isinstance(body, (str, bytes, bytearray, memoryview)):
            position = _replay_position(body, args[9] if len(args) > 9 else kwargs.get("body_pos"))
            if position is None:
                return super().urlopen(method, url, *args, **kwargs)
        state = _TLS_RETRY_STATE.get()
        token = None
        if state is None:
            state = set()
            token = _TLS_RETRY_STATE.set(state)
        try:
            try:
                return super().urlopen(method, url, *args, **kwargs)
            except (MaxRetryError, ProtocolError, _Urllib3SSLError) as exc:
                if (
                    id(self) in state
                    or not self._is_retryable_h2_tls_error(exc)
                ):
                    raise
                # urllib3 may re-enter self.urlopen() during its own retry loop.
                # Share the budget across those frames, including failed replays.
                state.add(id(self))
                if position is not None:
                    # urllib3 rewinds only when body_pos is passed in. This is
                    # also needed for the outermost Requests call (no body_pos).
                    from urllib3.util.request import rewind_body
                    rewind_body(body, position)
                self.tls_profile_retry_count += 1
                retry_args = list(args)
                retry_kwargs = dict(kwargs)
                if len(retry_args) >= 3:
                    retry_args[2] = False
                else:
                    retry_kwargs["retries"] = False
                return super().urlopen(method, url, *retry_args, **retry_kwargs)
        finally:
            if token is not None:
                _TLS_RETRY_STATE.reset(token)


class HTTPSConnectionPool(_TLSRetryMixin, _ProfilePoolMixin, _HTTPSConnectionPool):
    ConnectionCls = HTTP2Connection

    def __init__(
        self,
        *args: Any,
        tls_profile_name: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            *args,
            tls_profile_name=tls_profile_name,
            **kwargs,
        )
        if H2_AVAILABLE:
            self.conn_kw["tls_profile_name"] = tls_profile_name
        self.tls_profile_retry_count = 0



class HTTPSProxyConnectionPool(HTTPSConnectionPool):
    """Profile-aware HTTPS pool for HTTP CONNECT proxies."""
