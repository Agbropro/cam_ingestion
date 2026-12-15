from collections.abc import Mapping

from src.domain.models import CameraSource


def validate_camera_ids(sources: Mapping[str, CameraSource]) -> None:
    """Reject duplicate IDs before creating or editing camera paths."""
    seen_ids: set[str] = set()
    for source in sources.values():
        camera_id = source.camera.id
        if camera_id in seen_ids:
            raise ValueError(f"Duplicate Camera ID: {camera_id}")
        seen_ids.add(camera_id)


def select_camera_sources(
    sources: Mapping[str, CameraSource], cam_key: str | None
) -> dict[str, CameraSource]:
    validate_camera_ids(sources)

    if cam_key is None:
        return {key: source for key, source in sources.items() if source.camera.is_enabled}

    source = sources.get(cam_key)
    if source is None:
        raise ValueError(f"Camera key not found: {cam_key}")
    if not source.camera.is_enabled:
        return {}
    return {cam_key: source}
