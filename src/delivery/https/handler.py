from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.delivery.https.routes.admin_session import AdminSessionAuth, create_admin_session_router
from src.delivery.https.routes.cameras import create_camera_router
from src.delivery.https.routes.mediamtx_relay import create_mediamtx_router
from src.ports.list_relay_cameras import ListRelayCamerasPort
from src.ports.manage_camera_inventory import ManageCameraInventoryPort
from src.ports.prepare_camera_relay import PrepareCameraRelayPort


def create_handler(
    camera_list_service: ListRelayCamerasPort,
    camera_admin_service: ManageCameraInventoryPort,
    camera_relay_service: PrepareCameraRelayPort,
    *,
    relay_host: str,
    rtsp_base_url: str,
    stream_base_url: str,
    cam_key: str | None,
    admin_sessions: AdminSessionAuth,
    cors_origins: list[str],
) -> FastAPI:
    
    app = FastAPI(title="Camera Relay API")
    
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_methods=["GET", "POST", "PATCH"],
            allow_headers=["Authorization", "Content-Type"],
        )

    #admin router
    app.include_router(create_admin_session_router(admin_sessions))
    
    #camera service router
    app.include_router(
        create_camera_router(
            camera_list_service, camera_admin_service, admin_sessions,
            rtsp_base_url=rtsp_base_url, stream_base_url=stream_base_url,
        )
    )
    
    #mediamtx service router
    app.include_router(
        create_mediamtx_router(
            camera_relay_service, relay_host=relay_host, cam_key=cam_key, admin_sessions=admin_sessions
        )
    )
    return app
