from abc import ABC, abstractmethod


class CaptureCameraSnapshotPort(ABC):
    @abstractmethod
    def capture(self, camera_id: str) -> None:
        raise NotImplementedError
