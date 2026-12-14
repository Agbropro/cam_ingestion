from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.delivery.https.models import ApplyMediaMTXConfigResponse, ErrorResponse
from src.ports.prepare_camera_relay import PrepareCameraRelayPort


def create_mediamtx_router(
    camera_relay_service: PrepareCameraRelayPort,
    *,
    relay_host: str,
    cam_key: str | None,
    admin_token: str,
) -> APIRouter:
    router = APIRouter(prefix="/mediamtx", tags=["MediaMTX"])
    bearer = HTTPBearer(auto_error=False)

    def require_admin(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> None:
        if not admin_token:
            raise HTTPException(503, "Set MEDIAMTX_ADMIN_TOKEN to enable config changes")
        if credentials is None or not compare_digest(
            credentials.credentials.encode(), admin_token.encode()
        ):
            raise HTTPException(401, "Invalid admin token", headers={"WWW-Authenticate": "Bearer"})

    @router.post(
        "/config/apply",
        response_model=ApplyMediaMTXConfigResponse,
        dependencies=[Depends(require_admin)],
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
