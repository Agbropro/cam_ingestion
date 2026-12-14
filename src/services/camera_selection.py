from collections.abc import Mapping

from src.domain.models import CameraSource


def _check_seen_ids(sources: Mapping[str,CameraSource],seen_ids: set[str])->set[str]:
    # function to check seen ids 
    for source in sources.values():
        camera_id = source.camera.id
        if camera_id in seen_ids:
            raise ValueError(f"Duplicate Camera ID: {camera_id}")
        seen_ids.add(camera_id)
    return seen_ids
    
def select_camera_sources(
    sources: Mapping[str, CameraSource], cam_key: str | None
) -> dict[str, CameraSource]:
    seen_ids: set[str] = set()
    
    seen_ids = _check_seen_ids(sources,seen_ids)

    if cam_key is None:
        return {key: source for key, source in sources.items() if source.camera.is_enabled}

    source = sources.get(cam_key)
    if source is None:
        raise ValueError(f"Camera key not found: {cam_key}")
    if not source.camera.is_enabled:
        raise ValueError(f"Camera is disabled: {cam_key}")
    return {cam_key: source}
