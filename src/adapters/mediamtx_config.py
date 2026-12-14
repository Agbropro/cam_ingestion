import os
import re
from collections.abc import Sequence
from fcntl import LOCK_EX, flock
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

import yaml

from src.adapters.mediamtx_control import CONTROL_USER, wait_for_live_config
from src.domain.models import CameraSource
from src.ports.write_camera_relay_config import WriteCameraRelayConfigPort


class MediaMTXConfigWriter(WriteCameraRelayConfigPort):
    def __init__(
        self, path: Path, *, control_port: int, control_password: str
    ) -> None:
        self.path = path
        self.control_port = control_port
        self.control_password = control_password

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
            "authInternalUsers": [
                {
                    "user": "any",
                    "permissions": [{"action": "read", "path": camera_id} for camera_id in paths],
                },
            ],
            "paths": paths,
        }
        if not self.control_password:
            raise ValueError("Set MEDIAMTX_CONTROL_PASSWORD to enable live apply")

        config["api"] = True
        config["authInternalUsers"].append({
            "user": CONTROL_USER,
            "pass": self.control_password,
            "permissions": [{"action": "api"}],
        })
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.path.with_suffix(".lock").open("a") as lock:
            flock(lock, LOCK_EX)
            self._write_file(config)
            wait_for_live_config(self.control_port, self.control_password, config)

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
