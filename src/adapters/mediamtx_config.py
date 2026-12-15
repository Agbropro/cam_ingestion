import os
import re
from collections.abc import Sequence
from fcntl import LOCK_EX, flock
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic_ns, sleep
from urllib.parse import quote

import yaml

from src.adapters.mediamtx_control import MediaMTXControlSettings, wait_for_live_config
from src.domain.models import CameraSource
from src.ports.write_camera_relay_config import WriteCameraRelayConfigPort


# MediaMTX 1.21.3 ignores config file events for one second after a reload.
RELOAD_GAP_NS = 1_050_000_000


class MediaMTXConfigWriter(WriteCameraRelayConfigPort):
    def __init__(self, path: Path, *, control: MediaMTXControlSettings) -> None:
        self.path = path
        self.control = control

    def write(
        self, sources: Sequence[CameraSource], host: str, *, on_demand: bool
    ) -> None:
        paths = {
            source.camera.id: {
                "source": _resolve_source(source.url_template),
                "rtspTransport": "tcp",
                "sourceOnDemand": on_demand,
            }
            for source in sources
        }
        config = {
            "rtspTransports": ["tcp"],
            "rtmp": False,
            "hls": False,
            "srt": False,
            "webrtcIPsFromInterfaces": False,
            "webrtcAdditionalHosts": [host],
            "authInternalUsers": [],
            "paths": paths,
        }
        if not self.control.password:
            raise ValueError("Set MEDIAMTX_CONTROL_PASSWORD to enable live apply")

        config["api"] = True
        if paths:
            config["authInternalUsers"].append({
                "user": "any",
                "permissions": [{"action": "read", "path": camera_id} for camera_id in paths],
            })
        config["authInternalUsers"].append({
            "user": self.control.username,
            "pass": self.control.password,
            "permissions": [{"action": "api"}],
        })
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.path.with_suffix(".lock").open("a+") as lock:
            flock(lock, LOCK_EX)
            lock.seek(0)
            last_apply = lock.read().strip()
            if last_apply.isdecimal():
                elapsed = monotonic_ns() - int(last_apply)
                if 0 <= elapsed < RELOAD_GAP_NS:
                    sleep((RELOAD_GAP_NS - elapsed) / 1_000_000_000)
            self._write_file(config)
            try:
                wait_for_live_config(self.control, config)
            finally:
                # Share the last check time with other API workers using this file.
                lock.seek(0)
                lock.truncate()
                lock.write(str(monotonic_ns()))

    def _write_file(self, config: dict) -> None:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=self.path.parent, delete=False
        ) as output:
            temporary = Path(output.name)
            try:
                yaml.safe_dump(config, output, sort_keys=False)
                output.close()
                temporary.replace(self.path)
            finally:
                temporary.unlink(missing_ok=True)


def _resolve_source(template: str) -> str:
    def substitute(match: re.Match[str]) -> str:
        name = match.group(1)
        value = os.environ.get(name)
        if not value:
            raise ValueError(f"Set the {name} environment variable")
        return quote(value, safe="")

    return re.sub(r"\$\{([A-Z_][A-Z0-9_]*)\}", substitute, template)
