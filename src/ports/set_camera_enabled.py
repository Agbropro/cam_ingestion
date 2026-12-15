from abc import ABC, abstractmethod

from src.domain.models import Camera


class SetCameraEnabledPort(ABC):
    """Define how the app saves whether a camera is enabled."""

    @abstractmethod
    def set_enabled(self, camera_id: str, enabled: bool) -> tuple[str, Camera] | None:
        """Save the enabled flag and return the camera key and updated camera."""
        raise NotImplementedError
