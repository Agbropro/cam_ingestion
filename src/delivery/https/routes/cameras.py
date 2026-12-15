from collections.abc import Mapping
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException

from src.delivery.https.models import (
    CameraInventoryResponse, CameraListResponse, CameraResponse, ErrorResponse,
    InventoryCameraResponse, SetCameraEnabledRequest,
)
from src.delivery.https.routes.admin_session import AdminSessionAuth, BearerCredentials
from src.domain.models import Camera
from src.ports.list_relay_cameras import ListRelayCamerasPort
from src.ports.manage_camera_inventory import ManageCameraInventoryPort


def create_camera_router(
    camera_list_service: ListRelayCamerasPort,
    camera_admin_service: ManageCameraInventoryPort,
    admin_sessions: AdminSessionAuth,
    *,
    rtsp_base_url: str,
    stream_base_url: str,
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

    def inventory_response(cam_key: str, camera: Camera) -> InventoryCameraResponse:
        return InventoryCameraResponse(id=camera.id, cam_key=cam_key, name=camera.name, enabled=camera.is_enabled)

    @router.get(
        "",
        response_model=CameraListResponse | CameraInventoryResponse,
        responses={401: {"model": ErrorResponse}},
    )
    def list_cameras(
        credentials: BearerCredentials, mode: Literal["list", "admin"] = "list"
    ) -> CameraListResponse | CameraInventoryResponse:
        """Return selected cameras, or the full inventory for an authenticated admin."""
        if mode == "admin":
            admin_sessions.require_session(credentials)
            try:
                cameras = camera_admin_service.list_inventory()
            except (KeyError, TypeError, ValueError, OSError, AttributeError):
                raise HTTPException(503, "Camera inventory is unavailable") from None
            return CameraInventoryResponse(
                cameras=[inventory_response(cam_key, camera) for cam_key, camera in cameras.items()]
            )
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

    @router.patch(
        "/{camera_id}",
        response_model=InventoryCameraResponse,
        dependencies=[Depends(admin_sessions.require_session)],
        responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    )
    def set_camera_enabled(camera_id: str, change: SetCameraEnabledRequest) -> InventoryCameraResponse:
        """Save the desired enabled flag without applying the configuration."""
        try:
            result = camera_admin_service.set_enabled(camera_id, change.enabled)
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            raise HTTPException(503, "Could not update camera inventory") from None
        if result is None:
            raise HTTPException(404, "Camera not found")
        return inventory_response(*result)

    return router
