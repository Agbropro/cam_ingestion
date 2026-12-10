import os
import re
from collections.abc import Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote

import yaml

from src.domain.models import CameraSource
from src.ports.write_camera_relay_config import WriteCameraRelayConfigPort


class MediaMTXConfigWriter(WriteCameraRelayConfigPort):
    def __init__(self, path: Path) -> None:
        self.path = path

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
