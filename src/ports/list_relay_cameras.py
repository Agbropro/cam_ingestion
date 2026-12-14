from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.domain.models import Camera


class ListRelayCamerasPort(ABC):
    """Expose the use case that lists cameras selected for the relay."""

    @abstractmethod
    def list_cameras(self) -> Mapping[str, Camera]:
        """Return the selected cameras indexed by camera key."""
        raise NotImplementedError
