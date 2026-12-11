from fastapi import FastAPI

from src.delivery.https.routes.cameras import create_camera_router
from src.delivery.https.routes.mediamtx_relay import create_mediamtx_router
from src.ports.list_relay_cameras import ListRelayCamerasPort
from src.ports.prepare_camera_relay import PrepareCameraRelayPort


def create_handler(
    directory: ListRelayCamerasPort,
    relay: PrepareCameraRelayPort,
    *,
    relay_host: str,
    rtsp_port: str,
    preview_port: str,
    camera_alias: str | None,
    admin_token: str,
) -> FastAPI:
    app = FastAPI(title="Camera Relay API")
    app.include_router(
        create_camera_router(
            directory, relay_host=relay_host, rtsp_port=rtsp_port, preview_port=preview_port
        )
    )
    app.include_router(
        create_mediamtx_router(
            relay, relay_host=relay_host, alias=camera_alias, admin_token=admin_token
        )
    )
    return app
