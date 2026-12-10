from src.domain.models import Camera
from src.ports.list_relay_cameras import ListRelayCamerasPort
from src.ports.load_camera_inventory import LoadCameraInventoryPort
from src.services.camera_selection import select_camera_sources


class ListRelayCamerasService(ListRelayCamerasPort):
    def __init__(self, inventory: LoadCameraInventoryPort, alias: str | None) -> None:
        self.inventory = inventory
        self.alias = alias

    def execute(self) -> dict[str, Camera]:
        selected = select_camera_sources(self.inventory.load(), self.alias)
        return {alias: source.camera for alias, source in selected.items()}
