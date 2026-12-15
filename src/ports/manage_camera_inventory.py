from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.domain.models import Camera


class ManageCameraInventoryPort(ABC):
    """Expose the camera inventory operations available to administrators."""

    @abstractmethod
    def list_inventory(self) -> Mapping[str, Camera]:
        """Return all cameras indexed by camera key, including disabled cameras."""
        raise NotImplementedError

    @abstractmethod
    def set_enabled(self, camera_id: str, enabled: bool) -> tuple[str, Camera] | None:
        """Set the requested flag or return None when the camera ID is unknown."""
        raise NotImplementedError
