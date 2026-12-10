from collections.abc import Mapping

from src.domain.models import CameraSource


def select_camera_sources(
    sources: Mapping[str, CameraSource], alias: str | None
) -> dict[str, CameraSource]:
    seen_ids: set[str] = set()
    for source in sources.values():
        camera_id = source.camera.id
        if camera_id in seen_ids:
            raise ValueError(f"Duplicate camera ID: {camera_id}")
        seen_ids.add(camera_id)

    if alias is None:
        return {key: source for key, source in sources.items() if source.camera.is_enabled}

    source = sources.get(alias)
    if source is None:
        raise ValueError(f"Camera alias not found: {alias}")
    if not source.camera.is_enabled:
        raise ValueError(f"Camera is disabled: {alias}")
    return {alias: source}
