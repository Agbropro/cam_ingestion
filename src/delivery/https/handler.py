from fastapi import FastAPI

from src.delivery.https.routes import create_camera_router
from src.ports.list_relay_cameras import ListRelayCamerasPort


def create_handler(
    directory: ListRelayCamerasPort, *, relay_host: str, rtsp_port: str, preview_port: str
) -> FastAPI:
    app = FastAPI(title="Camera Relay API")
    app.include_router(
        create_camera_router(
            directory, relay_host=relay_host, rtsp_port=rtsp_port, preview_port=preview_port
        )
    )
    return app
