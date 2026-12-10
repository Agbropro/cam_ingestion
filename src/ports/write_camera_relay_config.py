from abc import ABC, abstractmethod
from collections.abc import Sequence

from src.domain.models import CameraSource


class WriteCameraRelayConfigPort(ABC):
    @abstractmethod
    def write(
        self, sources: Sequence[CameraSource], host: str, *, on_demand: bool
    ) -> None:
        raise NotImplementedError
