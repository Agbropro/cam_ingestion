from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.domain.models import CameraSource


class LoadCameraInventoryPort(ABC):
    """Define how the app reads the camera inventory from a storage adapter."""

    @abstractmethod
    def load(self) -> Mapping[str, CameraSource]:
        """Return the inventory's camera sources indexed by camera key."""
        raise NotImplementedError
