from abc import ABC, abstractmethod

from src.domain.models import Camera


class PrepareCameraRelayPort(ABC):
    @abstractmethod
    def execute(self, host: str, *, alias: str | None = None) -> tuple[Camera, ...]:
        raise NotImplementedError
