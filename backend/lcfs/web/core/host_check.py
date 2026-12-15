"""
Host header checks.

Every request must carry a well-formed Host header. When an allow-list of
host names is configured, the host must also be on it, except on the paths
the platform probes by pod address (the liveness probe calls /api/health with
the pod IP as its Host).
"""

import ipaddress
import re
from typing import Iterable, Optional

import structlog
from starlette._utils import get_route_path
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

logger = structlog.get_logger(__name__)

ANY_HOST = "*"

# One DNS label. Underscores are allowed because container and service names
# in local stacks use them.
_LABEL = r"[A-Za-z0-9_](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?"
_HOST_PATTERN = re.compile(
    r"(?P<name>\[[0-9A-Fa-f:.]+\]|" + _LABEL + r"(?:\." + _LABEL + r")*\.?)"
    r"(?::(?P<port>\d{1,5}))?"
)


def parse_host(value: Optional[str]) -> Optional[str]:
    """
    Return the lower-case host name of a Host header value, without its port.

    Returns None when the value is missing or is not a host name, an IPv4
    address or a bracketed IPv6 address, each with an optional port.
    """
    if not value:
        return None

    match = _HOST_PATTERN.fullmatch(value)
    if not match:
        return None

    port = match.group("port")
    if port is not None and not 0 < int(port) <= 65535:
        return None

    name = match.group("name")
    if name.startswith("["):
        try:
            ipaddress.IPv6Address(name[1:-1])
        except ValueError:
            return None
        return name.lower()

    return name.rstrip(".").lower()


def parse_allowed_hosts(value: str) -> tuple[str, ...]:
    """Split a comma-separated host list. An empty list allows any host."""
    hosts = tuple(host.strip().lower() for host in value.split(",") if host.strip())
    return hosts or (ANY_HOST,)


def host_is_allowed(host: str, allowed_hosts: Iterable[str]) -> bool:
    """Match a host against exact names, "*.suffix" wildcards or "*"."""
    for pattern in allowed_hosts:
        if pattern == ANY_HOST or host == pattern:
            return True
        if pattern.startswith("*.") and host.endswith(pattern[1:]):
            return True
    return False


class HostHeaderMiddleware:
    """Reject requests whose Host header is malformed or not allowed."""

    def __init__(
        self,
        app: ASGIApp,
        allowed_hosts: Iterable[str] = (ANY_HOST,),
        exempt_paths: Iterable[str] = (),
    ) -> None:
        self.app = app
        self.allowed_hosts = tuple(host.lower() for host in allowed_hosts) or (
            ANY_HOST,
        )
        self.allow_any_host = ANY_HOST in self.allowed_hosts
        self.exempt_paths = frozenset(path.rstrip("/") for path in exempt_paths)

    def _accepts(self, scope: Scope) -> bool:
        host = parse_host(Headers(scope=scope).get("host"))
        if host is None:
            return False
        if self.allow_any_host or host_is_allowed(host, self.allowed_hosts):
            return True
        return get_route_path(scope).rstrip("/") in self.exempt_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket") or self._accepts(scope):
            await self.app(scope, receive, send)
            return

        logger.warning(
            "Rejected request with an invalid or unexpected Host header",
            host=(Headers(scope=scope).get("host") or "")[:255],
            path=scope.get("path", "")[:255],
        )
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return

        response = JSONResponse(
            status_code=400, content={"status": 400, "detail": "Invalid host header"}
        )
        await response(scope, receive, send)
