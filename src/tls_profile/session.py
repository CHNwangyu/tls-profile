"""Session entry point for scoped TLS profiles."""

from __future__ import annotations

from requests import Session as RequestsSession
from requests.adapters import DEFAULT_POOLBLOCK, DEFAULT_POOLSIZE, DEFAULT_RETRIES

from .adapter import Adapter
from .profiles import validate_profile


class Session(RequestsSession):
    """A standard requests session with only its HTTPS transport replaced."""

    __attrs__ = [*RequestsSession.__attrs__, "tls_profile_name"]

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
        self.tls_profile_name = validate_profile(profile)
        super().__init__()
        self.mount(
            "https://",
            Adapter(
                self.tls_profile_name,
                pool_connections=pool_connections,
                pool_maxsize=pool_maxsize,
                max_retries=max_retries,
                pool_block=pool_block,
                tls_error_retry=tls_error_retry,
                legacy_server_connect=legacy_server_connect,
                allow_unsafe_legacy_renegotiation=(
                    allow_unsafe_legacy_renegotiation
                ),
            ),
        )
