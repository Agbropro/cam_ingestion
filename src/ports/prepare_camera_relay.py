from abc import ABC, abstractmethod

from src.domain.models import Camera


class PrepareCameraRelayPort(ABC):
    """Expose the use case that prepares camera relay configuration."""

    @abstractmethod
    def apply_config(self, host: str, *, cam_key: str | None = None) -> tuple[Camera, ...]:
        """Configure one selected camera or all enabled cameras and return them."""
        raise NotImplementedError
