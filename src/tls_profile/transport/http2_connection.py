from __future__ import annotations

from collections import deque
from inspect import signature
import logging
import re
import select
import socket
import threading
import types
import typing

import h2.config
import h2.connection
import h2.events
import h2.settings

from urllib3._base_connection import _TYPE_BODY
from urllib3._collections import HTTPHeaderDict
from urllib3.connection import (
    HTTPSConnection,
    _get_default_user_agent,
)
from urllib3.exceptions import (
    BodyNotHttplibCompatible,
    ConnectionError,
    IncompleteRead,
    InvalidHeader,
    ProtocolError,
    ReadTimeoutError,
    ResponseNotChunked,
)
from urllib3.response import BaseHTTPResponse
from urllib3.util import SKIP_HEADER, SKIPPABLE_HEADERS

from .._templates import _named_config

# urllib3 added version_string and bounded decoding in separate 2.x releases.
# Inspect the installed API once; do not catch errors raised inside a decoder.
_H2_VERSION_KW = (
    {"version_string": "HTTP/2"}
    if "version_string" in signature(BaseHTTPResponse.__init__).parameters else {}
)
_BOUNDED_DECODE = "max_length" in signature(BaseHTTPResponse._decode).parameters

orig_HTTPSConnection = HTTPSConnection

T = typing.TypeVar("T")

log = logging.getLogger(__name__)

RE_IS_LEGAL_HEADER_NAME = re.compile(rb"^[!#$%&'*+\-.^_`|~0-9a-z]+$")
RE_IS_ILLEGAL_HEADER_VALUE = re.compile(rb"[\0\x00\x0a\x0d\r\n]|^[ \r\n\t]|[ \r\n\t]$")

# RFC 9113 §6.5.2 permits a lower local limit than advisory SETTINGS 6.
# Some historical offers use UINT32_MAX; never use it as an allocation budget.
_MAX_DECODED_HEADER_LIST = 256 * 1024


class _ProfileSettings(h2.settings.Settings):
    """Profile-aware settings that send only declared values.

    h2's public ``Settings(client=True, initial_values=...)`` initializes every
    default setting, which changes the emitted Akamai fingerprint. The old
    implementation only kept profile keys, but then reads for missing keys such
    as ENABLE_PUSH raised KeyError. This subclass keeps the old wire image and
    answers missing keys from h2's defaults.
    """

    def __init__(self, values: dict[int, int]) -> None:
        super().__init__(client=True)
        self._defaults = h2.settings.Settings(client=True)
        self._settings = {
            key: deque([value]) for key, value in values.items()
        }

    def __getitem__(self, key: h2.settings.SettingCodes | int) -> int:
        try:
            return self._settings[key][0]
        except KeyError:
            return self._defaults[key]


def _build_h2_settings(profile_settings: dict[int, int]) -> h2.settings.Settings:
    return _ProfileSettings(profile_settings)


def _apply_h2_header_order(
    headers: list[tuple[bytes, bytes]], profile: dict[str, typing.Any] | None
) -> list[tuple[bytes, bytes]]:
    if profile is None or not profile.get("firefox_headers"):
        return headers

    preferred = {
        b":method": 0,
        b":path": 1,
        b":authority": 2,
        b":scheme": 3,
        b"user-agent": 4,
        b"accept": 5,
        b"accept-language": 6,
        b"accept-encoding": 7,
        b"sec-gpc": 8,
        b"upgrade-insecure-requests": 9,
        b"sec-fetch-dest": 10,
        b"sec-fetch-mode": 11,
        b"sec-fetch-site": 12,
        b"sec-fetch-user": 13,
        b"priority": 14,
        b"te": 15,
    }
    # Pseudo headers are already in the selected order.
    return sorted(
        headers,
        key=lambda item: -1 if item[0].startswith(b":") else preferred.get(item[0], len(preferred)),
    )


def _split_graceful_goaway(
    data: bytes, stream_id: int | None,
) -> tuple[bytes, bool, bytes]:
    """Defer clean GOAWAY for accepted streams, retaining incomplete frames."""
    ordinary: list[bytes] = []
    deferred = False
    offset = 0
    while len(data) - offset >= 9:
        length = int.from_bytes(data[offset : offset + 3], "big")
        end = offset + 9 + length
        if end > len(data):
            break
        frame = data[offset:end]
        if (frame[3] == 0x7 and length >= 8
            and int.from_bytes(frame[5:9], "big") == 0
            and int.from_bytes(frame[13:17], "big") == 0
            and (int.from_bytes(frame[9:13], "big") & 0x7fffffff) >= (stream_id or 0)):
            deferred = True
        else:
            ordinary.append(frame)
        offset = end
    return b"".join(ordinary), deferred, data[offset:]


def _is_legal_header_name(name: bytes) -> bool:
    """
    "An implementation that validates fields according to the definitions in Sections
    5.1 and 5.5 of [HTTP] only needs an additional check that field names do not
    include uppercase characters." (https://httpwg.org/specs/rfc9113.html#n-field-validity)

    `http.client._is_legal_header_name` does not validate the field name according to the
    HTTP 1.1 spec, so we do that here, in addition to checking for uppercase characters.

    This does not allow for the `:` character in the header name, so should not
    be used to validate pseudo-headers.
    """
    return bool(RE_IS_LEGAL_HEADER_NAME.match(name))


def _is_illegal_header_value(value: bytes) -> bool:
    """
    "A field value MUST NOT contain the zero value (ASCII NUL, 0x00), line feed
    (ASCII LF, 0x0a), or carriage return (ASCII CR, 0x0d) at any position. A field
    value MUST NOT start or end with an ASCII whitespace character (ASCII SP or HTAB,
    0x20 or 0x09)." (https://httpwg.org/specs/rfc9113.html#n-field-validity)
    """
    return bool(RE_IS_ILLEGAL_HEADER_VALUE.search(value))


def _parse_content_length(headers: HTTPHeaderDict) -> int | None:
    values: list[int] = []
    for field_value in headers.getlist("content-length"):
        for raw_value in field_value.split(","):
            value = raw_value.strip(" \t")
            if not value or any(char < "0" or char > "9" for char in value):
                raise InvalidHeader("Invalid Content-Length header")
            try:
                values.append(int(value))
            except ValueError as exc:
                raise InvalidHeader("Invalid Content-Length header") from exc
    if not values:
        return None
    if any(value != values[0] for value in values[1:]):
        raise InvalidHeader("Conflicting Content-Length headers")
    return values[0]


class _LockedObject(typing.Generic[T]):
    """
    A wrapper class that hides a specific object behind a lock.
    The goal here is to provide a simple way to protect access to an object
    that cannot safely be simultaneously accessed from multiple threads. The
    intended use of this class is simple: take hold of it with a context
    manager, which returns the protected object.
    """

    __slots__ = (
        "lock",
        "_obj",
    )

    def __init__(self, obj: T):
        self.lock = threading.RLock()
        self._obj = obj

    def __enter__(self) -> T:
        self.lock.acquire()
        return self._obj

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        self.lock.release()


class HTTP2Connection(HTTPSConnection):
    def __init__(
        self,
        host: str,
        port: int | None = None,
        *,
        tls_profile_name: str | None = None,
        **kwargs: typing.Any,
    ) -> None:
        self.tls_profile_name = tls_profile_name or "python_stock"
        ctx = kwargs.get("ssl_context")
        # An explicit None is an HTTP/1.1-only context, not a missing policy.
        if hasattr(ctx, "tls_profile_http2"):
            settings = ctx.tls_profile_http2
        else:
            settings = _named_config(self.tls_profile_name).http2
        self._h2_profile = settings.as_transport() if settings else None
        self._http2_active = False
        self._connection_terminal = False
        self._pending_h2_events: list[object] = []
        self._h2_frame_buffer = b""
        self._h2_response_ended = False
        self._h2_conn = self._new_h2_conn()
        self._h2_stream: int | None = None
        self._headers: list[tuple[bytes, bytes]] = []
        self._decode_content = True
        self._preload_content = True
        self._enforce_content_length = True
        self._request_method = ""

        super().__init__(host, port, **kwargs)

    @property
    def is_connected(self) -> bool:
        if not self._http2_active:
            # With HTTP/1.1 a readable idle socket often means the peer closed
            # it. Let urllib3 discard it before the next request is sent.
            return super().is_connected
        # For HTTP/2, unread control frames (SETTINGS/PING/WINDOW_UPDATE) are
        # normal after a response, so we cannot use wait_for_read() like H1.
        # A connection that has received a server GOAWAY is terminal and must
        # not be reused.
        if self.sock is None:
            return False
        if self._connection_terminal:
            return False
        self._drain_pending_frames()
        if self._connection_terminal:
            return False
        try:
            with self._h2_conn as conn:
                if conn.state_machine.state == h2.connection.ConnectionState.CLOSED:
                    return False
                # A priority tree may leave only one usable request stream.
                # Never replay the request after consuming a stream ID.
                if conn.highest_outbound_stream_id >= conn.HIGHEST_ALLOWED_STREAM_ID:
                    return False
        except Exception:
            pass
        return True

    def _drain_pending_frames(self) -> None:
        """Non-blockingly consume frames that arrived after the last response.

        A server may send GOAWAY (or FIN) immediately after a response. Unless we
        read it here, the socket looks alive and the connection is wrongly
        returned to the pool, so the next request fails on a dead connection.
        """
        if self.sock is None or not self._http2_active:
            return
        old_timeout = None
        try:
            old_timeout = self.sock.gettimeout()
        except OSError:
            pass
        try:
            self.sock.settimeout(0)
            with self._h2_conn as conn:
                while True:
                    try:
                        readable, _, _ = select.select([self.sock], [], [], 0)
                        if not readable and not self.sock.pending():
                            break
                        received_data = self.sock.recv(65535)
                    except OSError:
                        break
                    if not received_data:
                        self._connection_terminal = True
                        break
                    self._receive_h2_data(conn, received_data)
                    if data_to_send := conn.data_to_send():
                        try:
                            self.sock.sendall(data_to_send)
                        except OSError:
                            break
                    if conn.state_machine.state == h2.connection.ConnectionState.CLOSED:
                        break
        finally:
            try:
                self.sock.settimeout(old_timeout if old_timeout is not None else self.timeout)
            except OSError:
                pass

    def _new_h2_conn(self) -> _LockedObject[h2.connection.H2Connection]:
        config = h2.config.H2Configuration(client_side=True)
        conn = h2.connection.H2Connection(config=config)
        if profile := self._h2_profile:
            if not profile.get("empty_settings"):
                conn.local_settings = _build_h2_settings(profile["settings"])
                conn.max_inbound_frame_size = conn.local_settings.max_frame_size
                limit = profile["settings"].get(h2.settings.SettingCodes.MAX_HEADER_LIST_SIZE)
                if limit is not None:
                    conn.decoder.max_header_list_size = min(limit, _MAX_DECODED_HEADER_LIST)
                conn.decoder.max_allowed_table_size = conn.local_settings[
                    h2.settings.SettingCodes.HEADER_TABLE_SIZE
                ]
        return _LockedObject(conn)

    def _receive_h2_data(
        self,
        connection: h2.connection.H2Connection,
        data: bytes,
    ) -> list[object]:
        ordinary, deferred, self._h2_frame_buffer = _split_graceful_goaway(
            self._h2_frame_buffer + data, self._h2_stream
        )
        self._connection_terminal = self._connection_terminal or deferred
        if not ordinary:
            return []
        try:
            events = connection.receive_data(ordinary)
            accepted = []
            for event in events:
                if isinstance(event, h2.events.PushedStreamReceived):
                    try:
                        connection.reset_stream(event.pushed_stream_id, error_code=7)
                    except h2.exceptions.StreamClosedError:
                        pass
                elif (getattr(event, "stream_id", self._h2_stream) == self._h2_stream
                      and isinstance(event, h2.events.StreamEnded)):
                    self._h2_response_ended = True
                    accepted.append(event)
                elif (isinstance(event, h2.events.StreamReset)
                      and event.stream_id == self._h2_stream
                      and event.error_code == 0 and self._h2_response_ended):
                    # RFC 9113 section 8.1: stop uploading after a full response.
                    continue
                elif getattr(event, "stream_id", self._h2_stream) not in (0, self._h2_stream):
                    if isinstance(event, h2.events.DataReceived):
                        connection.acknowledge_received_data(
                            event.flow_controlled_length, event.stream_id
                        )
                else:
                    accepted.append(event)
            return accepted
        except h2.exceptions.InvalidBodyLengthError as exc:
            self._connection_terminal = True
            if exc.actual_length < exc.expected_length:
                incomplete = IncompleteRead(exc.actual_length,
                                            exc.expected_length - exc.actual_length)
                raise ProtocolError("HTTP/2 response body incomplete", incomplete) from exc
            raise ProtocolError("Invalid HTTP/2 response body length", exc) from exc
        except h2.exceptions.ProtocolError as exc:
            self._connection_terminal = True
            raise ProtocolError("Invalid HTTP/2 response", exc) from exc

    def connect(self) -> None:
        super().connect()
        self._connection_terminal = False
        protocol = self.sock.selected_alpn_protocol()
        self._http2_active = protocol == "h2"
        if not self._http2_active:
            if getattr(self.ssl_context, "tls_profile_require_h2", False):
                self.close()
                raise ProtocolError(f"ALPN requires h2; server negotiated {protocol!r}")
            return
        with self._h2_conn as conn:
            conn.initiate_connection()
            profile = self._h2_profile
            if profile is not None and profile.get("empty_settings"):
                conn.data_to_send()
                self.sock.sendall(
                    b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"
                    b"\x00\x00\x00\x04\x00\x00\x00\x00\x00"
                )
            elif data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)
            if profile is not None:
                if profile["window_increment"]:
                    conn.increment_flow_control_window(profile["window_increment"])
                for stream, parent, weight in profile.get("priority_tree", ()):
                    conn.prioritize(stream, depends_on=parent, weight=weight)
                if data_to_send := conn.data_to_send():
                    self.sock.sendall(data_to_send)

    def putrequest(  # type: ignore[override]
        self,
        method: str,
        url: str,
        skip_host: bool = False,
        skip_accept_encoding: bool = False,
        **kwargs: typing.Any,
    ) -> None:
        if not self._http2_active:
            return super().putrequest(
                method,
                url,
                skip_host=skip_host,
                skip_accept_encoding=skip_accept_encoding,
                **kwargs,
            )

        authority_override = kwargs.pop("_tls_profile_authority", None)
        if kwargs:
            unexpected = next(iter(kwargs))
            raise TypeError(f"unexpected keyword argument: {unexpected!r}")

        self._h2_response_ended = False
        self._request_url = url or "/"
        self._request_method = method
        self._validate_path(url)  # type: ignore[attr-defined]

        authority_host = self._tunnel_host or self.host
        port = self._tunnel_port if self._tunnel_host else self.port
        port = port or 443
        if port == 443:
            authority = (
                f"[{authority_host}]"
                if ":" in authority_host
                else authority_host
            )
        elif ":" in authority_host:
            authority = f"[{authority_host}]:{port}"
        else:
            authority = f"{authority_host}:{port}"
        if authority_override is not None:
            authority = authority_override

        # HTTP/2 requires :authority even when urllib3's skip_host is set.
        pseudo_headers = {
            "s": (b":scheme", b"https"),
            "m": (b":method", method.encode()),
            "a": (b":authority", authority if isinstance(authority, bytes) else authority.encode("latin-1")),
            "p": (b":path", url.encode()),
        }
        header_order = "smap"
        if profile := self._h2_profile:
            header_order = profile["header_order"]
        self._headers.extend(pseudo_headers[name] for name in header_order)
        if not skip_accept_encoding and b"accept-encoding" not in dict(self._headers):
            self.putheader(b"accept-encoding", b"identity")

        with self._h2_conn as conn:
            self._h2_stream = conn.get_next_available_stream_id()
            # Skipped idle streams are closed implicitly (RFC 9113 §5.1.1).
            # h2 tracks the next available ID once the first HEADERS is sent.
            if profile and self._h2_stream == 1:
                self._h2_stream = profile["initial_stream_id"]

    def putheader(self, header: str | bytes, *values: str | bytes) -> None:  # type: ignore[override]
        if not self._http2_active:
            return super().putheader(header, *values)  # type: ignore[arg-type]

        header = header.encode() if isinstance(header, str) else header
        header = header.lower()  # A lot of upstream code uses capitalized headers.
        if any(
            isinstance(value, str) and value == SKIP_HEADER
            for value in values
        ):
            if header.decode("ascii", "ignore") not in SKIPPABLE_HEADERS:
                skippable = "', '".join(
                    name.title() for name in sorted(SKIPPABLE_HEADERS)
                )
                raise ValueError(
                    "urllib3.util.SKIP_HEADER only supports "
                    f"'{skippable}'"
                )
            return
        if header in (
            b"connection",
            b"host",
            b"keep-alive",
            b"proxy-connection",
            b"transfer-encoding",
            b"upgrade",
        ):
            return
        if not _is_legal_header_name(header):
            raise ValueError(f"Illegal header name {str(header)}")

        for value in values:
            value = value.encode("latin-1") if isinstance(value, str) else value
            if _is_illegal_header_value(value):
                raise ValueError(f"Illegal header value {str(value)}")
            self._headers.append((header, value))

    def endheaders(  # type: ignore[override]
        self, message_body: typing.Any = None, *, encode_chunked: bool = False
    ) -> None:
        if not self._http2_active:
            return super().endheaders(
                message_body, encode_chunked=encode_chunked
            )

        if self._h2_stream is None:
            raise ConnectionError("Must call `putrequest` first.")

        with self._h2_conn as conn:
            profile = self._h2_profile
            priority: dict[str, typing.Any] = {}
            if profile is not None and "priority_weight" in profile:
                priority = {
                    "priority_weight": profile["priority_weight"],
                    "priority_depends_on": profile.get("priority_depends_on", 0),
                    "priority_exclusive": profile.get("priority_exclusive", False),
                }
            conn.send_headers(
                stream_id=self._h2_stream,
                headers=_apply_h2_header_order(self._headers, profile),
                end_stream=(message_body is None),
                **priority,
            )
            if data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)
        self._headers = []  # Reset headers for the next request.

    def send(self, data: typing.Any) -> None:
        """Send data to the server.
        `data` can be: `str`, `bytes`, an iterable, or file-like objects
        that support a .read() method.
        """
        if not self._http2_active:
            return super().send(data)
        if self._h2_stream is None:
            raise ConnectionError("Must call `putrequest` first.")

        with self._h2_conn as conn:
            if data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)

            if hasattr(data, "read"):  # file-like objects
                while True:
                    chunk = data.read(self.blocksize)
                    if not chunk:
                        break
                    if isinstance(chunk, str):
                        chunk = chunk.encode()
                    if not self._send_h2_payload(
                        conn,
                        self._h2_stream,
                        chunk,
                    ):
                        conn.end_stream(self._h2_stream)
                        if data_to_send := conn.data_to_send():
                            self.sock.sendall(data_to_send)
                        return
                conn.end_stream(self._h2_stream)
                if data_to_send := conn.data_to_send():
                    self.sock.sendall(data_to_send)
                return

            if isinstance(data, str):  # str -> bytes
                data = data.encode()

            try:
                if isinstance(data, (bytes, bytearray, memoryview)):
                    completed = self._send_h2_payload(
                        conn,
                        self._h2_stream,
                        data,
                        end_stream=True,
                    )
                    if not completed:
                        conn.end_stream(self._h2_stream)
                        if data_to_send := conn.data_to_send():
                            self.sock.sendall(data_to_send)
                        return
                else:
                    for chunk in data:
                        if isinstance(chunk, str):
                            chunk = chunk.encode()
                        completed = self._send_h2_payload(
                            conn,
                            self._h2_stream,
                            chunk,
                        )
                        if not completed:
                            conn.end_stream(self._h2_stream)
                            if data_to_send := conn.data_to_send():
                                self.sock.sendall(data_to_send)
                            return
                    conn.end_stream(self._h2_stream)
                    if data_to_send := conn.data_to_send():
                        self.sock.sendall(data_to_send)
            except TypeError:
                raise TypeError(
                    "`data` should be str, bytes, iterable, or file. got %r"
                    % type(data)
                )

    def _send_h2_payload(
        self,
        conn: h2.connection.H2Connection,
        stream_id: int,
        payload: bytes | bytearray | memoryview,
        *,
        end_stream: bool = False,
    ) -> bool:
        if isinstance(payload, memoryview):
            payload = payload.cast("B") if payload.c_contiguous else payload.tobytes()
        offset = 0
        while offset < len(payload):
            window = conn.local_flow_control_window(stream_id)
            if window <= 0:
                if not self._wait_for_h2_window(conn, stream_id):
                    return False
                continue
            size = min(
                window,
                conn.max_outbound_frame_size,
                len(payload) - offset,
            )
            final_chunk = offset + size == len(payload)
            conn.send_data(
                stream_id,
                bytes(payload[offset : offset + size]),
                end_stream=end_stream and final_chunk,
            )
            offset += size
            if data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)

        if end_stream and not payload:
            conn.end_stream(stream_id)
            if data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)
        return True

    def _wait_for_h2_window(
        self,
        conn: h2.connection.H2Connection,
        stream_id: int,
    ) -> bool:
        timeout = self.timeout
        if timeout is None:
            timeout = socket.getdefaulttimeout()
        readable = self.sock.pending()
        if not readable:
            readable, _, _ = select.select([self.sock], [], [], timeout)
        if not readable:
            raise socket.timeout(
                "HTTP/2 request upload timed out waiting for flow-control "
                f"window after {timeout}s"
            )
        received_data = self.sock.recv(65535)
        if not received_data:
            raise ConnectionError(
                "HTTP/2 connection closed while waiting for flow-control "
                "window"
            )
        events = self._receive_h2_data(conn, received_data)
        self._pending_h2_events.extend(events)
        final_response_received = False
        for event in events:
            if isinstance(event, h2.events.StreamReset) and event.stream_id == stream_id:
                raise ConnectionError(
                    "HTTP/2 request stream reset while uploading: "
                    f"{event!r}"
                )
            if isinstance(event, h2.events.ConnectionTerminated):
                raise ConnectionError(
                    "HTTP/2 connection terminated while uploading"
                )
            if (
                isinstance(event, h2.events.ResponseReceived)
                and event.stream_id == stream_id
            ):
                status = next(
                    (
                        int(value.decode("ascii"))
                        for name, value in event.headers
                        if name == b":status"
                    ),
                    0,
                )
                final_response_received = status >= 200
        if data_to_send := conn.data_to_send():
            self.sock.sendall(data_to_send)
        return not final_response_received

    def set_tunnel(
        self,
        host: str,
        port: int | None = None,
        headers: typing.Mapping[str, str] | None = None,
        scheme: str = "http",
    ) -> None:
        super().set_tunnel(
            host,
            port=port,
            headers=headers,
            scheme=scheme,
        )

    def getresponse(  # type: ignore[override]
        self,
    ) -> HTTP2Response:
        if not self._http2_active:
            return super().getresponse()

        # The pooling layer sets self.timeout to the read timeout before
        # calling getresponse(); mirror the HTTP/1.1 path and apply it to the
        # socket so a stalled HTTP/2 stream cannot block forever.
        if self.sock is not None:
            self.sock.settimeout(self.timeout)

        if not self._preload_content:
            return self._get_streaming_response()

        status = None
        data = bytearray()
        with self._h2_conn as conn:
            end_stream = False
            iterations = 0
            while not end_stream:
                iterations += 1
                if iterations > 100000:
                    raise ConnectionError("HTTP/2 response never completed")

                # Enforce a hard read deadline independent of the socket timeout.
                # Some servers never end the stream, so recv() alone can stall.
                timeout = self.timeout
                if timeout is None:
                    timeout = socket.getdefaulttimeout()
                if (not self._pending_h2_events and not self.sock.pending()
                    and timeout is not None and timeout > 0):
                    readable, _, _ = select.select([self.sock], [], [], timeout)
                    if not readable:
                        raise socket.timeout(
                            "HTTP/2 read timed out after %ss" % timeout
                        )

                if self._pending_h2_events:
                    events = self._pending_h2_events
                    self._pending_h2_events = []
                else:
                    received_data = self.sock.recv(65535)
                    if not received_data:
                        raise ConnectionError(
                            "HTTP/2 connection closed unexpectedly"
                        )
                    events = self._receive_h2_data(conn, received_data)
                for event in events:
                    if isinstance(event, h2.events.ResponseReceived):
                        headers = HTTPHeaderDict()
                        for header, value in event.headers:
                            if header == b":status":
                                status = int(value.decode())
                            else:
                                headers.add(
                                    header.decode("ascii"), value.decode("latin-1")
                                )

                    elif isinstance(event, h2.events.DataReceived):
                        data += event.data
                        conn.acknowledge_received_data(
                            event.flow_controlled_length, event.stream_id
                        )

                    elif isinstance(event, h2.events.StreamEnded):
                        end_stream = True
                    elif isinstance(event, (h2.events.StreamReset, h2.events.ConnectionTerminated)):
                        self._connection_terminal = True
                        raise ProtocolError(f"HTTP/2 response interrupted: {event!r}")

                if data_to_send := conn.data_to_send():
                    self.sock.sendall(data_to_send)

        assert status is not None
        self._check_content_length(
            status,
            headers,
            len(data),
            self._request_method,
            self._enforce_content_length,
        )
        return HTTP2Response(
            status=status,
            headers=headers,
            request_url=self._request_url,
            data=bytes(data),
            decode_content=self._decode_content,
        )

    def _get_streaming_response(self) -> HTTP2Response:
        events = self._pending_h2_events
        self._pending_h2_events = []
        status: int | None = None
        headers = HTTPHeaderDict()
        response_events: list[object] = []
        while status is None:
            if not events:
                events = self._receive_h2_events()
            for index, event in enumerate(events):
                if isinstance(event, h2.events.ResponseReceived):
                    candidate = next(
                        (
                            int(value.decode("ascii"))
                            for name, value in event.headers
                            if name == b":status"
                        ),
                        0,
                    )
                    if candidate < 200:
                        continue
                    status = candidate
                    for name, value in event.headers:
                        if name != b":status":
                            headers.add(
                                name.decode("ascii"),
                                value.decode("latin-1"),
                            )
                    response_events.extend(events[index + 1 :])
                    break
                if isinstance(event, (h2.events.StreamReset, h2.events.ConnectionTerminated)):
                    self._connection_terminal = True
                    raise ProtocolError(f"HTTP/2 response interrupted: {event!r}")
                response_events.append(event)
            events = []

        return HTTP2Response(
            status=status,
            headers=headers,
            request_url=self._request_url,
            data=b"",
            decode_content=self._decode_content,
            body_reader=self,
            stream_id=self._h2_stream,
            initial_events=response_events,
            enforce_content_length=self._enforce_content_length,
            request_method=self._request_method,
        )

    @staticmethod
    def _check_content_length(
        status: int,
        headers: HTTPHeaderDict,
        actual_length: int,
        method: str,
        enforce: bool,
    ) -> None:
        if not enforce or method.upper() == "HEAD" or status in {204, 304}:
            return
        value = headers.get("content-length")
        if value is None:
            return
        expected_length = _parse_content_length(headers)
        assert expected_length is not None
        if actual_length != expected_length:
            incomplete = IncompleteRead(actual_length, expected_length - actual_length)
            raise ProtocolError("HTTP/2 response body incomplete", incomplete)

    def _receive_h2_events(self) -> list[object]:
        if self.sock is None:
            raise ConnectionError("HTTP/2 connection is closed")
        received_data = self.sock.recv(65535)
        if not received_data:
            self._connection_terminal = True
            raise ConnectionError("HTTP/2 connection closed unexpectedly")
        with self._h2_conn as conn:
            events = self._receive_h2_data(conn, received_data)
            if data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)
        return events

    def _ack_h2_data(self, stream_id: int, flow_controlled_length: int) -> None:
        if flow_controlled_length <= 0 or self.sock is None:
            return
        with self._h2_conn as conn:
            conn.acknowledge_received_data(flow_controlled_length, stream_id)
            if data_to_send := conn.data_to_send():
                self.sock.sendall(data_to_send)

    def request(  # type: ignore[override]
        self,
        method: str,
        url: str,
        body: _TYPE_BODY | None = None,
        headers: typing.Mapping[str, str] | None = None,
        *,
        preload_content: bool = True,
        decode_content: bool = True,
        enforce_content_length: bool = True,
        **kwargs: typing.Any,
    ) -> None:
        """Send an HTTP/2 request"""
        if self.sock is None:
            self.connect()
        if not self._http2_active:
            return super().request(
                method,
                url,
                body=body,
                headers=headers,
                chunked=kwargs.get("chunked", False),
                preload_content=preload_content,
                decode_content=decode_content,
                enforce_content_length=enforce_content_length,
            )

        if "chunked" in kwargs:
            # TODO this is often present from upstream.
            # raise NotImplementedError("`chunked` isn't supported with HTTP/2")
            pass

        if self.sock is not None:
            self.sock.settimeout(self.timeout)

        self._decode_content = decode_content
        self._preload_content = preload_content
        self._enforce_content_length = enforce_content_length

        headers = headers or {}
        authority_override = next(
            (
                value
                for name, value in headers.items()
                if name.lower() == "host" and value != SKIP_HEADER
            ),
            None,
        )
        skip_host = any(name.lower() == "host" for name in headers)
        skip_accept_encoding = any(
            name.lower() == "accept-encoding" for name in headers
        )
        self.putrequest(
            method,
            url,
            skip_host=skip_host,
            skip_accept_encoding=skip_accept_encoding,
            _tls_profile_authority=authority_override,
        )

        skip_user_agent = False
        for k, v in headers.items():
            if k.lower() == "user-agent" and v == SKIP_HEADER:
                skip_user_agent = True
            if k.lower() == "transfer-encoding" and v == "chunked":
                continue
            else:
                self.putheader(k, v)

        if (
            not skip_user_agent
            and b"user-agent" not in dict(self._headers)
        ):
            self.putheader(b"user-agent", _get_default_user_agent())

        if body is not None:
            self.endheaders(message_body=body)
            self.send(body)
        else:
            self.endheaders()

    def close(self) -> None:
        if not self._http2_active:
            return super().close()

        with self._h2_conn as conn:
            try:
                conn.close_connection()
                if data := conn.data_to_send():
                    self.sock.sendall(data)
            except Exception:
                pass

        # Reset all our HTTP/2 connection state.
        self._h2_conn = self._new_h2_conn()
        self._h2_frame_buffer = b""
        self._h2_response_ended = False
        self._h2_stream = None
        self._headers = []
        self._pending_h2_events = []

        super().close()


class _HTTP2OriginalResponse:
    """Minimal httplib-compatible header carrier used by requests cookies."""

    def __init__(self, headers: HTTPHeaderDict) -> None:
        self.msg = headers

    def close(self) -> None:
        pass

    def isclosed(self) -> bool:
        return True


class HTTP2Response(BaseHTTPResponse):
    def __init__(
        self,
        status: int,
        headers: HTTPHeaderDict,
        request_url: str,
        data: bytes,
        decode_content: bool = True,
        body_reader: HTTP2Connection | None = None,
        stream_id: int | None = None,
        initial_events: list[object] | None = None,
        enforce_content_length: bool = True,
        request_method: str = "GET",
    ) -> None:
        super().__init__(
            status=status,
            headers=headers,
            version=20,
            reason=None,
            decode_content=decode_content,
            request_url=request_url,
            **_H2_VERSION_KW,
        )
        self.version_string = "HTTP/2"
        self._connection = None
        self._pool = None
        self._raw_data = data
        self._data = data
        self._bytes_read = len(data) if body_reader is None else 0
        self._body: bytes | None = None
        self._uncached_read_occurred = False
        self._response_closed = False
        self._decode_content = decode_content
        self._data_mode: bool | None = None
        self._body_reader = body_reader
        self._stream_id = stream_id
        self._streaming = body_reader is not None
        self._enforce_content_length = enforce_content_length
        self._request_method = request_method
        self._body_events: deque[object] = deque(initial_events or [])
        self._body_chunks: deque[tuple[bytes, int]] = deque()
        self._body_offset = 0
        self._body_finished = not self._streaming
        self._decoder_finished = False
        self._decoded_pending = bytearray()
        if self._streaming:
            self._accept_body_events(list(self._body_events))
            self._body_events.clear()
        self.length_remaining = 0
        if self._streaming:
            self.length_remaining = _parse_content_length(headers)
        self._original_response = _HTTP2OriginalResponse(headers)

    @property
    def url(self) -> str | None:
        return self._request_url

    @url.setter
    def url(self, value: str | None) -> None:
        self._request_url = value

    @property
    def connection(self):
        return self._connection

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._bytes_read

    def fileno(self) -> int:
        if self._connection is None or self._connection.sock is None:
            raise OSError("HTTP/2 response has no open socket")
        return self._connection.sock.fileno()

    @property
    def closed(self) -> bool:
        return self._response_closed or not self._streaming

    @property
    def data(self) -> bytes:
        if self._body is not None:
            return self._body
        if self._streaming and self._body_reader is not None:
            return self.read(
                decode_content=self._decode_content,
                cache_content=True,
            )
        self._select_data_mode(self._decode_content)
        return self._data

    def read(
        self,
        amt: int | None = None,
        decode_content: bool | None = None,
        cache_content: bool = False,
    ) -> bytes:
        if self._response_closed or amt == 0:
            return b""
        if amt and amt < 0:
            amt = None
        cache_full_body = (
            cache_content
            and amt is None
            and not self._uncached_read_occurred
        )
        if not cache_full_body:
            self._uncached_read_occurred = True
        should_decode = (
            self._decode_content
            if decode_content is None
            else decode_content
        )
        if self._streaming:
            data = self._read_streaming(amt, should_decode)
            if cache_full_body:
                self._body = data
            return data
        self._select_data_mode(should_decode)
        if amt is None:
            data = self._data
            self._data = b""
            if cache_full_body:
                self._body = data
            self.release_conn()
            return data

        data = self._data[:amt]
        self._data = self._data[amt:]
        if not self._data:
            self.release_conn()
        return data

    def _accept_body_events(self, events: list[object]) -> None:
        assert self._body_reader is not None
        assert self._stream_id is not None
        for event in events:
            if (
                isinstance(event, h2.events.DataReceived)
                and event.stream_id == self._stream_id
            ):
                self._body_chunks.append(
                    (event.data, event.flow_controlled_length)
                )
            elif (
                isinstance(event, h2.events.StreamEnded)
                and event.stream_id == self._stream_id
            ):
                self._body_finished = True
            elif (
                isinstance(event, h2.events.StreamReset)
                and event.stream_id == self._stream_id
            ):
                raise ConnectionError(
                    f"HTTP/2 response stream reset: {event!r}"
                )
            elif isinstance(event, h2.events.ConnectionTerminated):
                self._body_reader._connection_terminal = True
                raise ProtocolError(f"HTTP/2 response interrupted: {event!r}")

    def _read_raw_stream(
        self,
        amount: int | None,
        *,
        read1: bool = False,
    ) -> bytes:
        try:
            return self._read_raw_stream_unchecked(amount, read1=read1)
        except ReadTimeoutError:
            self._abort_body_read()
            raise
        except (OSError, IncompleteRead, ProtocolError, h2.exceptions.ProtocolError) as exc:
            self._abort_body_read()
            raise ProtocolError("HTTP/2 response body interrupted", exc) from exc

    def _abort_body_read(self) -> None:
        assert self._body_reader is not None
        self._body_reader._connection_terminal = True
        self._body_finished = True
        self._response_closed = True
        self._body_chunks.clear()
        self._decoded_pending.clear()
        self.release_conn()

    def _read_raw_stream_unchecked(
        self,
        amount: int | None,
        *,
        read1: bool,
    ) -> bytes:
        assert self._body_reader is not None
        assert self._stream_id is not None
        output = bytearray()
        while amount is None or len(output) < amount:
            if self._body_chunks:
                payload, flow_length = self._body_chunks[0]
                available = len(payload) - self._body_offset
                take = available if amount is None else min(
                    available, amount - len(output)
                )
                if take:
                    output.extend(payload[self._body_offset : self._body_offset + take])
                    self._body_offset += take
                if self._body_offset == len(payload):
                    self._body_chunks.popleft()
                    self._body_offset = 0
                    self._body_reader._ack_h2_data(
                        self._stream_id,
                        flow_length,
                    )
                if amount is not None and (
                    len(output) >= amount
                    or (output and not self._body_chunks)
                ):
                    break
                continue
            if self._body_finished:
                break
            if read1 and output:
                break
            try:
                events = self._body_reader._receive_h2_events()
            except socket.timeout as exc:
                raise ReadTimeoutError(
                    self._pool,
                    self._request_url,
                    "HTTP/2 response read timed out",
                ) from exc
            self._accept_body_events(events)
        if self.length_remaining is not None:
            self.length_remaining -= len(output)
        self._bytes_read += len(output)
        if (
            self._body_finished
            and not self._body_chunks
            and self._enforce_content_length
            and self._request_method.upper() != "HEAD"
            and self.status not in {204, 304}
            and self.length_remaining not in (None, 0)
        ):
            initial_length = _parse_content_length(self.headers)
            assert initial_length is not None
            actual_length = initial_length - self.length_remaining
            raise IncompleteRead(actual_length, self.length_remaining)
        return bytes(output)

    def _decoder_has_tail(self) -> bool:
        return bool(getattr(self._decoder, "has_unconsumed_tail", False))

    def _read_streaming(
        self,
        amount: int | None,
        decode_content: bool,
        *,
        read1: bool = False,
    ) -> bytes:
        if self._data_mode is None:
            self._data_mode = decode_content
        elif self._data_mode != decode_content and self.headers.get("content-encoding"):
            raise ValueError(
                "decode_content cannot change after response reading starts"
            )
        if self._body_finished and not self._body_chunks:
            # Validate even an empty final body before the decoder's EOF shortcut.
            self._read_raw_stream(0)
        if not decode_content:
            data = self._read_raw_stream(amount, read1=read1)
            if self._body_finished and not self._body_chunks:
                self.release_conn()
                self._response_closed = True
            return data

        self._init_decoder()
        output = bytearray()
        while amount is None or len(output) < amount:
            remaining = -1 if amount is None else amount - len(output)
            # Older decoders return the entire decoded frame. Drain it before
            # fetching another frame, even after the peer has closed the stream.
            if self._decoded_pending:
                take = len(self._decoded_pending) if amount is None else remaining
                output.extend(self._decoded_pending[:take])
                del self._decoded_pending[:take]
                if amount is not None and not self._decoder_has_tail():
                    break
                continue
            if self._decoder_has_tail():
                raw = b""
            elif not self._body_finished or self._body_chunks:
                raw_amount = (
                    None
                    if amount is None and self._decoder is None
                    else remaining if self._decoder is None else 16384
                )
                raw = self._read_raw_stream(raw_amount, read1=read1)
                if not raw:
                    continue
            elif not self._decoder_finished:
                self._decoded_pending.extend(
                    self._decode(b"", True, flush_decoder=True)
                )
                self._decoder_finished = True
                continue
            else:
                break

            if _BOUNDED_DECODE:
                decoded = self._decode(raw, True, flush_decoder=False, max_length=remaining)
            else:
                decoded = self._decode(raw, True, flush_decoder=False)
            self._decoded_pending.extend(decoded)

        if self._body_finished and not self._body_chunks and not self._decoded_pending:
            self.release_conn()
            if self._decoder is None or (
                self._decoder_finished and not self._decoder_has_tail()
            ):
                self._response_closed = True
        return bytes(output)

    def read1(
        self,
        amt: int | None = None,
        decode_content: bool | None = None,
    ) -> bytes:
        if self._response_closed or amt == 0:
            return b""
        if amt and amt < 0:
            amt = None
        should_decode = (
            self._decode_content
            if decode_content is None
            else decode_content
        )
        if not self._streaming or self._body_reader is None:
            return self.read(amt, decode_content=should_decode)
        self._uncached_read_occurred = True
        return self._read_streaming(amt, should_decode, read1=True)

    def _select_data_mode(self, decode_content: bool) -> None:
        if self._data_mode is None:
            if decode_content:
                self._init_decoder()
                self._data = self._decode(
                    self._raw_data,
                    decode_content=True,
                    flush_decoder=True,
                )
            else:
                self._data = self._raw_data
            self._data_mode = decode_content
        elif self._data_mode != decode_content and self.headers.get("content-encoding"):
            raise ValueError(
                "decode_content cannot change after response reading starts"
            )

    def stream(
        self,
        amt: int = 2**16,
        decode_content: bool | None = None,
    ) -> typing.Iterator[bytes]:
        if amt == 0:
            return
        while self._data:
            yield self.read(amt, decode_content=decode_content)
        while self._streaming:
            chunk = self.read(amt, decode_content=decode_content)
            if not chunk:
                break
            yield chunk

    def get_redirect_location(self) -> str | None | typing.Literal[False]:
        if self.status in self.REDIRECT_STATUSES:
            return self.headers.get("location")
        return False

    def isclosed(self) -> bool:
        return self.closed

    def supports_chunked_reads(self) -> bool:
        return False

    def read_chunked(
        self,
        amt: int | None = None,
        decode_content: bool | None = None,
    ) -> typing.Iterator[bytes]:
        if not self.chunked:
            raise ResponseNotChunked(
                "Response is not chunked. "
                "Header 'transfer-encoding: chunked' is missing."
            )
        raise BodyNotHttplibCompatible(
            "HTTP/2 response bodies do not use HTTP/1.1 chunk framing."
        )
        yield b""

    def release_conn(self) -> None:
        if not self._pool or not self._connection:
            return
        if not self._connection.is_connected:
            # A dead HTTP/2 connection (server GOAWAY/FIN) must not be returned
            # to the pool; the next request would fail on it.
            self._connection.close()
            self._pool._put_conn(None)
            self._connection = None
            return
        self._pool._put_conn(self._connection)
        self._connection = None

    def drain_conn(self) -> None:
        if self._streaming and self._body_reader is not None:
            while self.read(65536, decode_content=False):
                pass
        self.release_conn()

    def shutdown(self) -> None:
        if self._response_closed:
            return
        if not self._streaming or self._body_reader is None:
            self._response_closed = True
            return

        reader = self._body_reader
        stream_id = self._stream_id
        if stream_id is not None and reader.sock is not None:
            try:
                with reader._h2_conn as conn:
                    if not self._body_finished:
                        pending_credit = sum(
                            flow_length
                            for _, flow_length in self._body_chunks
                        )
                        if pending_credit:
                            conn.acknowledge_received_data(
                                pending_credit,
                                stream_id,
                            )
                        conn.reset_stream(
                            stream_id,
                            error_code=h2.errors.ErrorCodes.CANCEL,
                        )
                    data = conn.data_to_send()
                if data:
                    reader.sock.sendall(data)
            except h2.exceptions.StreamClosedError:
                pass
            except OSError:
                reader._connection_terminal = True

        self._body_chunks.clear()
        self._body_offset = 0
        self._decoded_pending.clear()
        self._decoder_finished = True
        self._body_finished = True
        self._response_closed = True
        self.length_remaining = 0
        self.release_conn()

    def close(self) -> None:
        if self._streaming:
            self.shutdown()
            return
        self._response_closed = True
