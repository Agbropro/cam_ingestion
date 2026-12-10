from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.domain.models import Camera


class ListRelayCamerasPort(ABC):
    @abstractmethod
    def execute(self) -> Mapping[str, Camera]:
        raise NotImplementedError
