from abc import ABC, abstractmethod
from collections.abc import Sequence

from src.domain.models import CameraSource


class WriteCameraRelayConfigPort(ABC):
    """Define how relay configuration is sent to a writer adapter."""

    @abstractmethod
    def write(
        self, sources: Sequence[CameraSource], host: str, *, on_demand: bool
    ) -> None:
        """Write the selected camera sources, advertised host, and on-demand setting."""
        raise NotImplementedError
