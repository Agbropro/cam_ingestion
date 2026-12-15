from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext

from src.domain.models import Camera
from src.ports.load_camera_inventory import LoadCameraInventoryPort
from src.ports.prepare_camera_relay import PrepareCameraRelayPort
from src.ports.write_camera_relay_config import WriteCameraRelayConfigPort
from src.services.camera_selection import select_camera_sources


class PrepareCameraRelayService(PrepareCameraRelayPort):
    def __init__(
        self,
        inventory: LoadCameraInventoryPort,
        relay_config: WriteCameraRelayConfigPort,
        *,
        source_on_demand: bool | None = None,
        inventory_lock: Callable[[], AbstractContextManager[None]] = nullcontext,
    ) -> None:
        self.inventory = inventory
        self.relay_config = relay_config
        self.source_on_demand = source_on_demand
        self.inventory_lock = inventory_lock

    def apply_config(self, host: str, *, cam_key: str | None = None) -> tuple[Camera, ...]:
        on_demand = self.source_on_demand if self.source_on_demand is not None else cam_key is None
        with self.inventory_lock():
            selected = tuple(select_camera_sources(self.inventory.load(), cam_key).values())
            self.relay_config.write(selected, host, on_demand=on_demand)
        return tuple(source.camera for source in selected)

