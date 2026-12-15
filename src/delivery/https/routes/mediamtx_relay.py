from fastapi import APIRouter, Depends, HTTPException

from src.delivery.https.models import ApplyMediaMTXConfigResponse, ErrorResponse
from src.delivery.https.routes.admin_session import AdminSessionAuth
from src.ports.prepare_camera_relay import PrepareCameraRelayPort


def create_mediamtx_router(
    camera_relay_service: PrepareCameraRelayPort,
    *,
    relay_host: str,
    cam_key: str | None,
    admin_sessions: AdminSessionAuth,
) -> APIRouter:
    router = APIRouter(prefix="/mediamtx", tags=["MediaMTX"])

    @router.post(
        "/config/apply",
        response_model=ApplyMediaMTXConfigResponse,
        dependencies=[Depends(admin_sessions.require_session)],
        responses={401: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    )
    def apply_config() -> ApplyMediaMTXConfigResponse:
        try:
            cameras = camera_relay_service.apply_config(relay_host, cam_key=cam_key)
        except TimeoutError:
            raise HTTPException(
                503,
                "Config saved. MediaMTX has not confirmed it. Check the relay and try again.",
            ) from None
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            raise HTTPException(
                503, "Could not apply config. Check the inventory and relay settings."
            ) from None

        return ApplyMediaMTXConfigResponse(
            applied=True,
            camera_count=len(cameras),
            camera_ids=[camera.id for camera in cameras],
        )

    return router
