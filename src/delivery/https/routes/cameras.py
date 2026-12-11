from collections.abc import Mapping

from fastapi import APIRouter, HTTPException

from src.delivery.https.models import CameraListResponse, CameraResponse, ErrorResponse
from src.domain.models import Camera
from src.ports.list_relay_cameras import ListRelayCamerasPort


def create_camera_router(
    directory: ListRelayCamerasPort, *, relay_host: str, rtsp_port: str, preview_port: str
) -> APIRouter:
    router = APIRouter(
        prefix="/cameras", tags=["Cameras"], responses={503: {"model": ErrorResponse}}
    )
    if ":" in relay_host and not relay_host.startswith("["):
        relay_host = f"[{relay_host}]"

    def list_selected() -> Mapping[str, Camera]:
        try:
            return directory.execute()
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            raise HTTPException(503, "Camera inventory is unavailable") from None

    def response(alias: str, camera: Camera) -> CameraResponse:
        return CameraResponse(
            id=camera.id,
            alias=alias,
            name=camera.name,
            rtsp_url=f"rtsp://{relay_host}:{rtsp_port}/{camera.id}",
            preview_url=f"http://{relay_host}:{preview_port}/{camera.id}/",
        )

    @router.get("", response_model=CameraListResponse)
    def list_cameras() -> CameraListResponse:
        return CameraListResponse(
            cameras=[response(alias, camera) for alias, camera in list_selected().items()]
        )

    @router.get("/{camera_id}", response_model=CameraResponse, responses={404: {"model": ErrorResponse}})
    def get_camera(camera_id: str) -> CameraResponse:
        for alias, camera in list_selected().items():
            if camera.id == camera_id:
                return response(alias, camera)
        raise HTTPException(404, "Camera not found")

    return router
