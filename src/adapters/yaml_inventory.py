from pathlib import Path

import yaml

from src.domain.models import Camera, CameraSource
from src.ports.load_camera_inventory import LoadCameraInventoryPort


class YamlCameraInventory(LoadCameraInventoryPort):
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> dict[str, CameraSource]:
        try:
            document = yaml.safe_load(self.path.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            # Parser errors can include the original source line.
            raise ValueError("Invalid camera inventory YAML") from None

        inventory = document["cameras"]
        return {
            cam_key: CameraSource(
                camera=Camera(id=entry["id"], name=entry["name"], is_enabled=entry["enabled"]),
                url_template=entry["url"],
            )
            for cam_key, entry in inventory.items()
        }
