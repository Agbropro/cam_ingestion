from src.domain.models import Camera
from src.ports.list_relay_cameras import ListRelayCamerasPort
from src.ports.load_camera_inventory import LoadCameraInventoryPort
from src.services.camera_selection import select_camera_sources


class ListRelayCamerasService(ListRelayCamerasPort):
    def __init__(self, inventory: LoadCameraInventoryPort, cam_key: str | None) -> None:
        self.inventory = inventory
        self.cam_key = cam_key

    def list_cameras(self) -> dict[str, Camera]:
        selected = select_camera_sources(self.inventory.load(), self.cam_key)
        return {cam_key: source.camera for cam_key, source in selected.items()}
