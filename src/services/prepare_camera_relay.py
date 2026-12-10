from src.domain.models import Camera
from src.ports.load_camera_inventory import LoadCameraInventoryPort
from src.ports.prepare_camera_relay import PrepareCameraRelayPort
from src.ports.write_camera_relay_config import WriteCameraRelayConfigPort


class PrepareCameraRelayService(PrepareCameraRelayPort):
    def __init__(
        self, inventory: LoadCameraInventoryPort, relay_config: WriteCameraRelayConfigPort
    ) -> None:
        self.inventory = inventory
        self.relay_config = relay_config

    def execute(self, host: str, *, alias: str | None = None) -> tuple[Camera, ...]:
        sources = self.inventory.load()
        seen_ids: set[str] = set()
        for source in sources.values():
            camera_id = source.camera.id
            if camera_id in seen_ids:
                raise ValueError(f"Duplicate camera ID: {camera_id}")
            seen_ids.add(camera_id)

        if alias is None:
            selected = tuple(source for source in sources.values() if source.camera.is_enabled)
            if not selected:
                raise ValueError("No enabled cameras in the inventory")
        else:
            source = sources.get(alias)
            if source is None:
                raise ValueError(f"Camera alias not found: {alias}")
            if not source.camera.is_enabled:
                raise ValueError(f"Camera is disabled: {alias}")
            selected = (source,)

        self.relay_config.write(selected, host, on_demand=alias is None)
        return tuple(source.camera for source in selected)
