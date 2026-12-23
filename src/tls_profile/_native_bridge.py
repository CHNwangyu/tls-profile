"""Load the private CPython SSL bridge without touching the system ssl module."""

from __future__ import annotations

import importlib.util
import contextlib
import ctypes
from importlib.machinery import EXTENSION_SUFFIXES
import os
import platform
import ssl
import sys
import sysconfig
import types
import warnings
from pathlib import Path

from ._templates import _GREASE, _GROUP_NAMES, _TLS12_CIPHERS, _TLSConfig, _named_config


_PACKAGE_ROOT = Path(__file__).resolve().parent
_LOADED_MODULE: types.ModuleType | None = None
_DLL_DIRECTORY: object | None = None
_PROFILE_CONTROL: ctypes.CDLL | None = None
_SSL_EXCEPTION_NAMES = (
    "SSLError",
    "SSLCertVerificationError",
    "SSLEOFError",
    "SSLWantReadError",
    "SSLWantWriteError",
    "SSLSyscallError",
    "SSLZeroReturnError",
)


def _abi_tag() -> str:
    if sys.implementation.name != "cpython":
        raise RuntimeError("tls-profile requires regular CPython 3.10–3.15")
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise RuntimeError("Free-threaded CPython is not supported")
    if not (3, 10) <= sys.version_info[:2] <= (3, 15):
        raise RuntimeError("tls-profile requires regular CPython 3.10–3.15")
    tag = sys.implementation.cache_tag
    if tag is None or not tag.startswith("cpython-"):
        raise RuntimeError("CPython ABI tag is unavailable")
    return tag.replace("cpython-", "cp")


def _native_directory() -> Path:
    machine = platform.machine().lower()
    if sys.maxsize <= 2**32:
        raise RuntimeError("tls-profile requires a 64-bit Python interpreter")
    if os.name == "nt":
        if machine not in ("amd64", "x86_64"):
            raise RuntimeError(f"Unsupported Windows architecture: {machine}")
        native_platform = "windows"
    elif sys.platform.startswith("linux"):
        if machine in ("amd64", "x86_64"):
            native_platform = "linux"
        elif machine in ("aarch64", "arm64"):
            native_platform = "linux_aarch64"
        else:
            raise RuntimeError(f"Unsupported Linux architecture: {machine}")
    elif sys.platform == "darwin":
        if machine in ("amd64", "x86_64"):
            native_platform = "macos_x86_64"
        elif machine in ("aarch64", "arm64"):
            native_platform = "macos_arm64"
        else:
            raise RuntimeError(f"Unsupported macOS architecture: {machine}")
    else:
        raise RuntimeError(f"Unsupported platform: {sys.platform}")
    abi = _abi_tag()
    if abi == "cp315":
        # CPython verifies the exact internal ABI for its 3.15 _ssl module.
        abi += f"_{sys.version_info.micro}"
    return _PACKAGE_ROOT / "_native" / native_platform / abi


def _extension_path() -> Path:
    if os.name == "nt":
        return _native_directory() / "_tls_profile_ssl.pyd"
    suffix = next(
        item
        for item in EXTENSION_SUFFIXES
        if item.startswith(f".{sys.implementation.cache_tag}")
    )
    return _native_directory() / f"_tls_profile_ssl{suffix}"


def _native_library_directory() -> Path:
    return _native_directory().parent / "lib"


def load_private_ssl() -> types.ModuleType:
    global _LOADED_MODULE, _DLL_DIRECTORY
    if _LOADED_MODULE is not None:
        return _LOADED_MODULE

    directory = _native_directory()
    extension = _extension_path()
    if not extension.is_file():
        if sys.version_info[:2] == (3, 15):
            raise RuntimeError(
                f"No TLS bridge for CPython {platform.python_version()}; "
                "use a tls-profile release built for this patch version"
            )
        raise FileNotFoundError(f"Private TLS bridge is missing: {extension}")
    if os.name == "nt" and hasattr(os, "add_dll_directory"):
        _DLL_DIRECTORY = os.add_dll_directory(str(directory))
        os.add_dll_directory(str(_native_library_directory()))
    _load_profile_control()

    module_name = "tls_profile._tls_profile_ssl"
    spec = importlib.util.spec_from_file_location(module_name, extension)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load private TLS bridge: {extension}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    _LOADED_MODULE = module
    return module


def _load_profile_control() -> ctypes.CDLL:
    global _PROFILE_CONTROL
    if _PROFILE_CONTROL is not None:
        return _PROFILE_CONTROL

    directory = _native_library_directory()
    if os.name == "nt":
        library_name = "tls_profile_ssl.dll"
    elif sys.platform == "darwin":
        library_name = "libtls_profile_ssl.3.dylib"
    else:
        library_name = "libtls_profile_ssl.so.3"
    abi_library = _native_directory() / library_name
    library = abi_library if abi_library.is_file() else directory / library_name
    if not library.is_file():
        raise FileNotFoundError(f"Profile control DLL is missing: {library}")
    control = (
        ctypes.WinDLL(str(library))
        if os.name == "nt"
        else ctypes.CDLL(str(library))
    )
    control.tls_profile_set_thread_profile.argtypes = [ctypes.c_char_p]
    control.tls_profile_set_thread_profile.restype = None
    control.tls_profile_clear_thread_profile.argtypes = []
    control.tls_profile_clear_thread_profile.restype = None
    _PROFILE_CONTROL = control
    return control


def _template_setter():
    control = _load_profile_control()
    setter = getattr(control, "tls_profile_set_thread_template_v1", None)
    if setter is None:
        raise RuntimeError("custom ClientHello requires a native tls-profile runtime with template v1 support")
    ids = ctypes.POINTER(ctypes.c_uint16)
    setter.argtypes = [
        ctypes.c_char_p, ids, ctypes.c_size_t, ids, ctypes.c_size_t,
        ids, ctypes.c_size_t, ctypes.c_char_p, ids, ctypes.c_size_t,
        ctypes.c_int, ctypes.c_int,
    ]
    setter.restype = ctypes.c_int
    options = getattr(control, "tls_profile_set_thread_options_v2", None)
    if options is None:
        raise RuntimeError("TLS templates require a native tls-profile runtime with template v2 support")
    options.argtypes = [ids, ctypes.c_size_t] * 4
    options.restype = ctypes.c_int
    return setter, options


def _id_vector(items: tuple[int, ...]):
    return (ctypes.c_uint16 * len(items))(*items)


@contextlib.contextmanager
def _thread_profile(profile: str, config: _TLSConfig | None = None, *, allow_h2: bool = True):
    control = _load_profile_control()
    name = profile.encode("ascii")
    try:
        if config is not None:
            setter, options = _template_setter()
            groups = config.supported_groups
            # OpenSSL 3.5 uses '*' for the shares in the first ClientHello.
            group_list = ":".join(
                ("*" if i in config.key_share_groups else "") + _GROUP_NAMES[i]
                for i in groups if i in _GROUP_NAMES
            ).encode("ascii")
            if not setter(
                name,
                _id_vector(config.cipher_suites), len(config.cipher_suites),
                _id_vector(config.signature_algorithms), len(config.signature_algorithms),
                _id_vector(groups), len(groups), group_list,
                _id_vector(config.extension_order), len(config.extension_order),
                config.tls_min if config.tls_min == config.tls_max else 0,
                allow_h2 and "h2" in config.alpn,
            ):
                raise ValueError(f"native TLS runtime rejected template for {profile!r}")
            flags, padding, alps = config.options
            settings = (flags, padding, alps if allow_h2 else 0)
            if not options(
                _id_vector(settings), len(settings),
                _id_vector(config.point_formats), len(config.point_formats),
                _id_vector(config.grease_extensions), len(config.grease_extensions),
                _id_vector(config.native_extensions), len(config.native_extensions),
            ):
                raise ValueError(f"native TLS runtime rejected extension options for {profile!r}")
            share = next((g for g in config.key_share_groups if g in _GREASE), 0)
            lengths = (config.grease_lengths + (0, 0))[:2]
            features = (int(config.automatic_padding), config.grease_version, share,
                        *lengths, config.ech_size, int(config.permute_extensions))
            if any(features) or config.compression or config.post_handshake_auth:
                extended = getattr(control, "tls_profile_set_thread_options_v3", None)
                if extended is None:
                    raise RuntimeError("these TLS options require native template v3 support")
                extended.argtypes = [ctypes.POINTER(ctypes.c_uint16), ctypes.c_size_t] * 2
                extended.restype = ctypes.c_int
                if not extended(_id_vector(features), len(features),
                                _id_vector(config.compression), len(config.compression)):
                    raise ValueError(f"native TLS runtime rejected v3 options: "
                                     f"certificate_compression={list(config.compression)}")
        else:
            control.tls_profile_set_thread_profile(name)
        yield
    finally:
        control.tls_profile_clear_thread_profile()


class SSLContext(load_private_ssl()._SSLContext):
    """Minimal high-level context backed by the private CPython module."""

    sslsocket_class: type[ssl.SSLSocket] = ssl.SSLSocket
    sslobject_class: type[ssl.SSLObject] = ssl.SSLObject
    _windows_cert_stores = ("CA", "ROOT")

    @property
    def verify_mode(self) -> int:
        return load_private_ssl()._SSLContext.verify_mode.__get__(self)

    @verify_mode.setter
    def verify_mode(self, value: int) -> None:
        private_ssl = load_private_ssl()
        if value == private_ssl.CERT_NONE and self.check_hostname:
            self.check_hostname = False
        private_ssl._SSLContext.verify_mode.__set__(self, value)

    def __new__(cls, protocol: int | None = None) -> "SSLContext":
        private_ssl = load_private_ssl()
        if protocol is None:
            protocol = private_ssl.PROTOCOL_TLS
        return super().__new__(cls, protocol)

    @staticmethod
    def _encode_hostname(hostname: str | bytes | None) -> str | None:
        if hostname is None:
            return None
        if isinstance(hostname, str):
            return hostname.encode("idna").decode("ascii")
        return hostname.decode("ascii")

    def wrap_socket(
        self,
        sock: object,
        server_side: bool = False,
        do_handshake_on_connect: bool = True,
        suppress_ragged_eofs: bool = True,
        server_hostname: str | bytes | None = None,
        session: object = None,
    ) -> ssl.SSLSocket:
        try:
            with _thread_profile(self.tls_profile_engine):
                return self.sslsocket_class._create(
                    sock=sock,
                    server_side=server_side,
                    do_handshake_on_connect=do_handshake_on_connect,
                    suppress_ragged_eofs=suppress_ragged_eofs,
                    server_hostname=server_hostname,
                    context=self,
                    session=session,
                )
        except BaseException as exc:
            _raise_translated_ssl_error(exc)
            raise

    def wrap_bio(
        self,
        incoming: object,
        outgoing: object,
        server_side: bool = False,
        server_hostname: str | bytes | None = None,
        session: object = None,
    ) -> ssl.SSLObject:
        return self.sslobject_class._create(
            incoming,
            outgoing,
            server_side=server_side,
            server_hostname=self._encode_hostname(server_hostname),
            session=session,
            context=self,
        )

    def set_alpn_protocols(self, alpn_protocols: list[str] | tuple[str, ...]) -> None:
        protocols = bytearray()
        selected = getattr(self, "tls_profile_alpn", alpn_protocols)
        for protocol in selected:
            if not protocol:
                continue
            encoded = protocol.encode("ascii")
            if len(encoded) > 255:
                raise ssl.SSLError("ALPN protocols must be 1 to 255 characters")
            protocols.append(len(encoded))
            protocols.extend(encoded)
        self._set_alpn_protocols(protocols)

    def load_default_certs(self, purpose: ssl.Purpose = ssl.Purpose.SERVER_AUTH) -> None:
        if sys.platform == "win32":
            for storename in self._windows_cert_stores:
                try:
                    for cert, encoding, trust in ssl.enum_certificates(storename):
                        if encoding != "x509_asn":
                            continue
                        if trust is True or purpose.oid in trust:
                            try:
                                self.load_verify_locations(cadata=cert)
                            except Exception as exc:
                                warnings.warn(
                                    "Bad certificate in Windows certificate store: "
                                    f"{exc}"
                                )
                except PermissionError:
                    warnings.warn("Unable to enumerate Windows certificate store")
        self.set_default_verify_paths()


def _profile_context(profile: str, config: _TLSConfig | None, *, allow_h2: bool) -> SSLContext:
    """Create the same native policy for validation and for new pools."""
    from .profiles import available_profiles, validate_profile
    from .cipher_suites import cipher_string_for_profile

    private_ssl = load_private_ssl()
    standalone = config is not None and config.base is None
    if not standalone:
        profile = validate_profile(profile)
    template = config or _named_config(profile)
    if template.name != profile:
        raise ValueError("TLS template and profile must have the same name")
    if template.native_profile is None:
        # The v1 ABI needs a registered slot. This one has no fixed extension
        # order or opaque extensions, and permits supported_versions. All
        # vectors and flags are supplied explicitly, not read from the catalog.
        engine = "openssl_1_1_1"
    else:
        engine = available_profiles()[template.native_profile]
    # Existing native installations can still run named profiles. Explicit
    # mappings must never silently fall back to a different native table.
    if config is None and not hasattr(_load_profile_control(), "tls_profile_set_thread_options_v2"):
        native_config = None
    else:
        native_config = template
    with _thread_profile(engine, native_config, allow_h2=allow_h2):
        context = SSLContext(private_ssl.PROTOCOL_TLS_CLIENT)
    if template.post_handshake_auth:
        if not hasattr(context, "post_handshake_auth"):
            raise RuntimeError("native TLS runtime lacks post-handshake authentication")
        context.post_handshake_auth = True
    context.tls_profile_http2 = template.http2
    # Pre-1.3 cipher policy. A standalone TLS 1.3-only context has no
    # pre-1.3 selection; its TLS 1.3 suites are bound by the native setter.
    ciphers = ":".join(_TLS12_CIPHERS[c] for c in template.cipher_suites if c in _TLS12_CIPHERS)
    if ciphers:
        context.set_ciphers(ciphers)
    elif template.native_profile is not None:
        context.set_ciphers(cipher_string_for_profile(template.native_profile))
    if template.cipher_suites:
        enabled = {item["id"] & 0xffff for item in context.get_ciphers()}
        expected = {c for c in template.cipher_suites if c in _TLS12_CIPHERS or 4865 <= c <= 4867}
        if missing := expected - enabled:
            raise ValueError(f"cipher_suites unavailable in the native TLS runtime: {sorted(missing)}")
    context.tls_profile_name = profile
    context.tls_profile_engine = engine
    alpn = list(template.alpn)
    context.minimum_version = template.tls_min
    context.maximum_version = template.tls_max
    # A narrowed offer is a caller constraint. Preserve the historical
    # no-ALPN fallback of unmodified profiles (including node_h2).
    context.tls_profile_require_h2 = (
        template.alpn == ("h2",) and (standalone or template.alpn != _named_config(profile).alpn)
    )
    if not allow_h2:
        if config is not None and alpn == ["h2"]:
            raise ValueError("alpn requires h2 but this transport only supports HTTP/1.1")
        alpn = [protocol for protocol in alpn if protocol == "http/1.1"]
    context.tls_profile_alpn = alpn
    context.set_alpn_protocols(alpn)
    return context


def _validate_template(config: _TLSConfig) -> None:
    from .transport.poolmanager import H2_AVAILABLE

    private_ssl = load_private_ssl()
    try:
        _profile_context(config.name, config, allow_h2=H2_AVAILABLE)
    except (ssl.SSLError, private_ssl.SSLError) as exc:
        raise ValueError(f"native TLS policy rejected for {config.name!r}: {exc}") from exc


def create_default_context(
    *,
    profile: str,
    config: _TLSConfig | None = None,
    allow_h2: bool = True,
    cert_reqs: int | str | None = None,
    cert_file: str | os.PathLike[str] | None = None,
    key_file: str | os.PathLike[str] | None = None,
    legacy_server_connect: bool = False,
    allow_unsafe_legacy_renegotiation: bool = False,
    cafile: str | os.PathLike[str] | None = None,
    capath: str | os.PathLike[str] | None = None,
    cadata: str | bytes | None = None,
) -> SSLContext:
    private_ssl = load_private_ssl()
    context = _profile_context(profile, config, allow_h2=allow_h2)
    if isinstance(cert_reqs, str):
        cert_reqs = getattr(private_ssl, cert_reqs, private_ssl.CERT_REQUIRED)
    if cert_reqs is None:
        cert_reqs = private_ssl.CERT_REQUIRED
    if cert_reqs == private_ssl.CERT_NONE:
        context.check_hostname = False
        context.verify_mode = private_ssl.CERT_NONE
    else:
        context.verify_mode = cert_reqs
        context.check_hostname = True
    if legacy_server_connect:
        context.options |= getattr(
            private_ssl,
            "OP_LEGACY_SERVER_CONNECT",
            getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4),
        )
    if allow_unsafe_legacy_renegotiation:
        context.options |= 0x40000
    if cafile is not None or capath is not None or cadata is not None:
        context.load_verify_locations(
            cafile=cafile,
            capath=capath,
            cadata=cadata,
        )
    else:
        context.load_default_certs()
    if cert_file is not None:
        context.load_cert_chain(
            certfile=cert_file,
            keyfile=key_file,
        )
    return context


def _raise_translated_ssl_error(exc: BaseException) -> None:
    private_ssl = load_private_ssl()
    for name in _SSL_EXCEPTION_NAMES:
        private_type = getattr(private_ssl, name, None)
        if private_type is None or not isinstance(exc, private_type):
            continue
        standard_type = getattr(ssl, name, ssl.SSLError)
        translated = standard_type(*exc.args)
        for attribute in (
            "reason",
            "library",
            "verify_code",
            "verify_message",
        ):
            if hasattr(exc, attribute):
                setattr(translated, attribute, getattr(exc, attribute))
        raise translated from exc
