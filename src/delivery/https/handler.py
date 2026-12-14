from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.delivery.https.routes.cameras import create_camera_router
from src.delivery.https.routes.mediamtx_relay import create_mediamtx_router
from src.ports.list_relay_cameras import ListRelayCamerasPort
from src.ports.prepare_camera_relay import PrepareCameraRelayPort


def create_handler(
    camera_list_service: ListRelayCamerasPort,
    camera_relay_service: PrepareCameraRelayPort,
    *,
    relay_host: str,
    rtsp_port: str,
    preview_port: str,
    cam_key: str | None,
    admin_token: str,
    cors_origins: list[str],
) -> FastAPI:
    app = FastAPI(title="Camera Relay API")
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type"],
        )

    app.include_router(
        create_camera_router(
            camera_list_service, relay_host=relay_host, rtsp_port=rtsp_port, preview_port=preview_port
        )
    )
    app.include_router(
        create_mediamtx_router(
            camera_relay_service, relay_host=relay_host, cam_key=cam_key, admin_token=admin_token
        )
    )
    return app
