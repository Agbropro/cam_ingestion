from collections.abc import Mapping

from fastapi import APIRouter, HTTPException

from src.delivery.https.models import CameraListResponse, CameraResponse, ErrorResponse
from src.domain.models import Camera
from src.ports.list_relay_cameras import ListRelayCamerasPort


def create_camera_router(
    camera_list_service: ListRelayCamerasPort, *, rtsp_base_url: str, stream_base_url: str
) -> APIRouter:
    router = APIRouter(
        prefix="/cameras", tags=["Cameras"], responses={503: {"model": ErrorResponse}}
    )

    def list_selected() -> Mapping[str, Camera]:
        try:
            return camera_list_service.list_cameras()
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            raise HTTPException(503, "Camera inventory is unavailable") from None

    def response(cam_key: str, camera: Camera) -> CameraResponse:
        return CameraResponse(
            id=camera.id,
            cam_key=cam_key,
            name=camera.name,
            rtsp_url=f"{rtsp_base_url}/{camera.id}",
            stream_url=f"{stream_base_url}/{camera.id}/",
        )

    @router.get("", response_model=CameraListResponse)
    def list_cameras() -> CameraListResponse:
        #list cameras
        return CameraListResponse(
            cameras=[response(cam_key, camera) for cam_key, camera in list_selected().items()]
        )

    @router.get("/{camera_id}", response_model=CameraResponse, responses={404: {"model": ErrorResponse}})
    def get_camera(camera_id: str) -> CameraResponse:
        # get one camera data based on its id
        for cam_key, camera in list_selected().items():
            if camera.id == camera_id:
                return response(cam_key, camera)
        raise HTTPException(404, "Camera not found")

    return router
