from src.ports.capture_camera_snapshot import CaptureCameraSnapshotPort
from src.ports.load_camera_inventory import LoadCameraInventoryPort


class CaptureCameraSnapshotsService:
    def __init__(
        self, inventory: LoadCameraInventoryPort, capture: CaptureCameraSnapshotPort
    ) -> None:
        self.inventory = inventory
        self.capture = capture

    def execute(self) -> dict[str, str | None]:
        sources = self.inventory.load().values()
        ids = [source.camera.id for source in sources]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate camera IDs in the inventory")

        results: dict[str, str | None] = {}
        for source in sources:
            camera = source.camera
            if not camera.is_enabled:
                continue
            try:
                self.capture.capture(camera.id)
            except (OSError, RuntimeError) as error:
                results[camera.id] = str(error)
            else:
                results[camera.id] = None
        return results
