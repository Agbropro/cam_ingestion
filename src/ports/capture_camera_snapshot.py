from abc import ABC, abstractmethod


class CaptureCameraSnapshotPort(ABC):
    """Define how the app requests a camera snapshot."""

    @abstractmethod
    def capture(self, camera_id: str) -> None:
        """Capture and save one frame for the given camera ID."""
        raise NotImplementedError
