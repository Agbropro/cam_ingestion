import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Camera:
    id: str
    name: str
    is_enabled: bool

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not re.fullmatch(r"CAM-[1-9][0-9]{5}", self.id):
            raise ValueError("Camera ID must be CAM- followed by a six-digit integer")


@dataclass(frozen=True)
class CameraSource:
    camera: Camera
    url_template: str = field(repr=False)
