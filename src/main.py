import os
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv import load_dotenv

from src.adapters.mediamtx_config import MediaMTXConfigWriter
from src.adapters.yaml_inventory import YamlCameraInventory
from src.ports.prepare_camera_relay import PrepareCameraRelayPort
from src.services.list_relay_cameras import ListRelayCamerasService
from src.services.prepare_camera_relay import PrepareCameraRelayService


if TYPE_CHECKING:
    from fastapi import FastAPI


def _configure_environment() -> Path:
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env", override=False, interpolate=False)
    return project_root


def _camera_key() -> str | None:
    return os.environ.get("RELAY_CAMERA", "").strip() or None


def create_api() -> "FastAPI":
    from src.delivery.https.handler import create_handler

    project_root = _configure_environment()
    inventory = YamlCameraInventory(project_root / "config/cameras.yaml")
    cam_key = _camera_key()
    camera_list_service = ListRelayCamerasService(inventory=inventory, cam_key=cam_key)
    camera_relay_service: PrepareCameraRelayPort = PrepareCameraRelayService(
        inventory=inventory,
        relay_config=MediaMTXConfigWriter(
            project_root / "data/mediamtx/mediamtx.yml",
            control_port=int(os.getenv("MEDIAMTX_CONTROL_PORT") or "9997"),
            control_password=os.getenv("MEDIAMTX_CONTROL_PASSWORD", ""),
        ),
    )
    return create_handler(
        camera_list_service,
        camera_relay_service,
        relay_host=os.getenv("RELAY_HOST") or "127.0.0.1",
        rtsp_port=os.getenv("RELAY_RTSP_PORT") or "8554",
        preview_port=os.getenv("RELAY_WEBRTC_HTTP_PORT") or "8889",
        cam_key=cam_key,
        admin_token=os.getenv("MEDIAMTX_ADMIN_TOKEN", ""),
        cors_origins=[
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "").split(",")
            if origin.strip()
        ],
    )


def serve_api() -> None:
    import uvicorn

    try:
        port = int(os.getenv("UVICORN_PORT", "8000"))
        workers = int(os.getenv("UVICORN_WORKERS", "1"))
    except ValueError:
        raise SystemExit("UVICORN_PORT and UVICORN_WORKERS must be integers") from None
    if not 0 <= port <= 65535 or workers < 1:
        raise SystemExit("Set UVICORN_PORT to 0–65535 and UVICORN_WORKERS to at least 1")

    uvicorn.run(
        os.getenv("UVICORN_APP") or "src.main:create_api",
        factory=True,
        host=os.getenv("UVICORN_HOST") or "127.0.0.1",
        port=port,
        workers=workers,
    )


def main() -> None:
    _configure_environment()
    serve_api()


if __name__ == "__main__":
    main()
