import base64
import json
from http.client import HTTPException
from time import monotonic, sleep
from urllib.request import ProxyHandler, Request, build_opener


CONTROL_USER = "cam-ingestion"


def wait_for_live_config(port: int, password: str, expected: dict) -> None:
    # Build the Basic Auth credentials and set a five-second polling deadline.
    credentials = base64.b64encode(f"{CONTROL_USER}:{password}".encode()).decode()
    deadline = monotonic() + 5
    # Connect directly to the local Control API, bypassing system proxies.
    opener = build_opener(ProxyHandler({}))

    def get(path: str) -> dict:
        # Make an authenticated request and parse the JSON response.
        request = Request(
            f"http://127.0.0.1:{port}{path}",
            headers={"Authorization": f"Basic {credentials}"},
        )
        with opener.open(request, timeout=1) as response:
            return json.load(response)

    paths = expected["paths"]
    while monotonic() < deadline:
        try:
            # Request enough entries to check every expected camera in one page.
            listing = get(f"/v3/config/paths/list?itemsPerPage={len(paths) + 1}")
            loaded = {item["name"]: item for item in listing["items"]}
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
        sleep(0.25)
    # The file was saved, but MediaMTX did not confirm it in time.
    raise TimeoutError("MediaMTX has not confirmed the new config")
