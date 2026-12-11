from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.delivery.https.models import ErrorResponse, GenerateMediaMTXConfigResponse
from src.ports.prepare_camera_relay import PrepareCameraRelayPort


def create_mediamtx_router(
    relay: PrepareCameraRelayPort, *, relay_host: str, alias: str | None, admin_token: str
) -> APIRouter:
    router = APIRouter(prefix="/mediamtx", tags=["MediaMTX"])
    bearer = HTTPBearer(auto_error=False)

    @router.post(
        "/config/generate",
        response_model=GenerateMediaMTXConfigResponse,
        responses={401: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    )
    def generate_config(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> GenerateMediaMTXConfigResponse:
        if not admin_token:
            raise HTTPException(503, "Config generation is not configured")
        if credentials is None or not compare_digest(
            credentials.credentials.encode(), admin_token.encode()
        ):
            raise HTTPException(401, "Invalid admin token", headers={"WWW-Authenticate": "Bearer"})

        try:
            cameras = relay.execute(relay_host, alias=alias)
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            raise HTTPException(503, "Could not generate config. Check the camera inventory and credentials.") from None

        return GenerateMediaMTXConfigResponse(
            camera_count=len(cameras),
            camera_ids=[camera.id for camera in cameras],
            restart_required=True,
        )

    return router
