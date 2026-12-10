from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.domain.models import CameraSource


class LoadCameraInventoryPort(ABC):
    @abstractmethod
    def load(self) -> Mapping[str, CameraSource]:
        raise NotImplementedError
