from src.domain.models import Camera
from src.ports.load_camera_inventory import LoadCameraInventoryPort
from src.ports.manage_camera_inventory import ManageCameraInventoryPort
from src.ports.set_camera_enabled import SetCameraEnabledPort
from src.services.camera_selection import validate_camera_ids


class ManageCameraInventoryService(ManageCameraInventoryPort):
    """Provide administrative reads and changes to the camera inventory."""

    def __init__(self, inventory: LoadCameraInventoryPort, editor: SetCameraEnabledPort) -> None:
        self.inventory = inventory
        self.editor = editor

    def list_inventory(self) -> dict[str, Camera]:
        """Load and validate all cameras, including disabled ones."""
        sources = self.inventory.load()
        validate_camera_ids(sources)
        return {cam_key: source.camera for cam_key, source in sources.items()}

    def set_enabled(self, camera_id: str, enabled: bool) -> tuple[str, Camera] | None:
        """Persist the desired state without applying it to MediaMTX."""
        return self.editor.set_enabled(camera_id, enabled)
