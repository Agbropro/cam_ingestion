import os
from math import isfinite
from urllib.parse import urlsplit


def env_port(name: str, default: int) -> int:
    """Read a TCP or UDP port with a deployment default."""
    try:
        port = int(os.getenv(name) or default)
    except ValueError:
        raise ValueError(f"Set {name} to an integer from 1 to 65535") from None
    if not 1 <= port <= 65535:
        raise ValueError(f"Set {name} to an integer from 1 to 65535")
    return port


def env_seconds(name: str, default: float) -> float:
    """Read a finite, positive duration in seconds."""
    try:
        seconds = float(os.getenv(name) or default)
    except ValueError:
        raise ValueError(f"Set {name} to a positive number of seconds") from None
    if not isfinite(seconds) or seconds <= 0:
        raise ValueError(f"Set {name} to a positive number of seconds")
    return seconds


def env_optional_bool(name: str) -> bool | None:
    """Read an optional true or false setting."""
    value = os.getenv(name, "").strip().lower()
    if not value:
        return None
    if value in {"true", "false"}:
        return value == "true"
    raise ValueError(f"Set {name} to true or false, or leave it blank")


def url_host(host: str) -> str:
    """Wrap an IPv6 address in brackets when using it in a URL."""
    return f"[{host}]" if ":" in host and not host.startswith("[") else host


def env_base_url(name: str, default: str, schemes: tuple[str, ...]) -> str:
    """Read a client URL prefix without a trailing slash or embedded credentials."""
    value = (os.getenv(name) or default).rstrip("/")
    try:
        url = urlsplit(value)
        if (
            url.scheme in schemes
            and url.hostname
            and url.username is None
            and not url.query
            and not url.fragment
        ):
            _ = url.port
            return value
    except ValueError:
        pass
    raise ValueError(f"Set {name} to a valid URL using {', '.join(schemes)}")
