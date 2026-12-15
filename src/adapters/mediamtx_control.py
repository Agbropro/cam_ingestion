import base64
import json
from dataclasses import dataclass, field
from http.client import HTTPException
from time import monotonic, sleep
from urllib.request import ProxyHandler, Request, build_opener


@dataclass(frozen=True)
class MediaMTXControlSettings:
    """Settings for authenticating and polling the MediaMTX Control API."""

    base_url: str
    username: str
    password: str = field(repr=False)
    apply_timeout: float = 5
    request_timeout: float = 1
    poll_interval: float = 0.25


def wait_for_live_config(control: MediaMTXControlSettings, expected: dict) -> None:
    # Build the Basic Auth credentials and set the polling deadline.
    credentials = base64.b64encode(f"{control.username}:{control.password}".encode()).decode()
    deadline = monotonic() + control.apply_timeout
    # Connect directly to the Control API, bypassing system proxies.
    opener = build_opener(ProxyHandler({}))

    def get(path: str) -> dict:
        # Make an authenticated request and parse the JSON response.
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("MediaMTX confirmation deadline exceeded")
        request = Request(
            f"{control.base_url}{path}",
            headers={"Authorization": f"Basic {credentials}"},
        )
        with opener.open(request, timeout=min(control.request_timeout, remaining)) as response:
            return json.load(response)

    paths = expected["paths"]
    while monotonic() < deadline:
        try:
            # Request enough entries to check every expected camera in one page.
            listing = get(f"/v3/config/paths/list?itemsPerPage={len(paths) + 1}")
            loaded = {item["name"]: item for item in listing["items"] or []}
            # Check the camera IDs and their settings, including the source URLs.
            if listing["itemCount"] == len(paths) and loaded.keys() == paths.keys() and all(
                all(loaded[name].get(key) == value for key, value in settings.items())
                for name, settings in paths.items()
            ):
                # Check the global settings. Paths were checked above, and auth is skipped.
                settings = get("/v3/config/global/get")
                if all(
                    settings.get(key) == value
                    for key, value in expected.items()
                    if key not in {"paths", "authInternalUsers"}
                ):
                    return
        except (OSError, HTTPException, KeyError, TypeError, ValueError):
            # The API may be unavailable during reload. Retry after a short pause.
            pass
        sleep(min(control.poll_interval, max(0, deadline - monotonic())))
    # The file was saved, but MediaMTX did not confirm it in time.
    raise TimeoutError("MediaMTX has not confirmed the new config")
