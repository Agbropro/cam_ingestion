import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv import load_dotenv

from src.adapters.mediamtx_config import MediaMTXConfigWriter
from src.adapters.mediamtx_control import MediaMTXControlSettings
from src.adapters.yaml_inventory import YamlCameraInventory
from src.ports.prepare_camera_relay import PrepareCameraRelayPort
from src.services.list_relay_cameras import ListRelayCamerasService
from src.services.manage_camera_inventory import ManageCameraInventoryService
from src.services.prepare_camera_relay import PrepareCameraRelayService
from src.settings import env_base_url, env_optional_bool, env_port, env_seconds, url_host


if TYPE_CHECKING:
    from fastapi import FastAPI


def _configure_environment() -> Path:
    if runtime_root := os.getenv("CAM_INGESTION_ROOT"):
        project_root = Path(runtime_root).resolve()
    elif getattr(sys, "frozen", False):
        project_root = Path.cwd()
    else:
        project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env", override=False, interpolate=False)
    return project_root


def _camera_key() -> str | None:
    return os.environ.get("RELAY_CAMERA", "").strip() or None


def create_api() -> "FastAPI":
    from src.delivery.https.handler import create_handler
    from src.delivery.https.routes.admin_session import AdminSessionAuth

    project_root = _configure_environment()
    inventory_path = project_root / (os.getenv("CAMERA_INVENTORY_PATH") or "config/cameras.yaml")
    inventory = YamlCameraInventory(inventory_path)
    cam_key = _camera_key()
    relay_host = os.getenv("RELAY_HOST") or "127.0.0.1"
    rtsp_port = env_port("RELAY_RTSP_PORT", 8554)
    preview_port = env_port("RELAY_WEBRTC_HTTP_PORT", 8889)
    control_port = env_port("MEDIAMTX_CONTROL_PORT", 9997)
    control_user = os.getenv("MEDIAMTX_CONTROL_USER") or "cam-ingestion"
    if control_user == "any" or ":" in control_user:
        raise ValueError("Set MEDIAMTX_CONTROL_USER to a username other than 'any' without a colon")

    control = MediaMTXControlSettings(
        base_url=env_base_url(
            "MEDIAMTX_CONTROL_BASE_URL", f"http://127.0.0.1:{control_port}", ("http", "https")
        ),
        username=control_user,
        password=os.getenv("MEDIAMTX_CONTROL_PASSWORD", ""),
        apply_timeout=env_seconds("MEDIAMTX_APPLY_TIMEOUT_SECONDS", 5),
        request_timeout=env_seconds("MEDIAMTX_CONTROL_REQUEST_TIMEOUT_SECONDS", 1),
        poll_interval=env_seconds("MEDIAMTX_CONTROL_POLL_INTERVAL_SECONDS", 0.25),
    )
    config_dir = project_root / (os.getenv("MEDIAMTX_CONFIG_DIR") or "data/mediamtx")
    try:
        session_ttl = int(os.getenv("ADMIN_SESSION_TTL_SECONDS") or "900")
        if session_ttl <= 0:
            raise ValueError
    except ValueError:
        raise ValueError("Set ADMIN_SESSION_TTL_SECONDS to a positive integer") from None

    camera_list_service = ListRelayCamerasService(inventory=inventory, cam_key=cam_key)
    camera_relay_service: PrepareCameraRelayPort = PrepareCameraRelayService(
        inventory=inventory,
        relay_config=MediaMTXConfigWriter(config_dir / "mediamtx.yml", control=control),
        source_on_demand=env_optional_bool("RELAY_SOURCE_ON_DEMAND"),
        inventory_lock=inventory.locked,
    )
    return create_handler(
        camera_list_service,
        ManageCameraInventoryService(inventory=inventory, editor=inventory),
        camera_relay_service,
        relay_host=relay_host,
        rtsp_base_url=env_base_url(
            "RELAY_RTSP_BASE_URL", f"rtsp://{url_host(relay_host)}:{rtsp_port}", ("rtsp", "rtsps")
        ),
        stream_base_url=env_base_url(
            "RELAY_WEBRTC_BASE_URL",
            f"http://{url_host(relay_host)}:{preview_port}",
            ("http", "https"),
        ),
        cam_key=cam_key,
        admin_sessions=AdminSessionAuth(
            admin_token=os.getenv("ADMIN_TOKEN", ""),
            signing_key=os.getenv("ADMIN_SESSION_SECRET", ""),
            ttl_seconds=session_ttl,
        ),
        cors_origins=[
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "").split(",")
            if origin.strip()
        ],
    )


def serve_api() -> None:
    import uvicorn

    frozen = getattr(sys, "frozen", False)
    reload = env_optional_bool("UVICORN_RELOAD")
    try:
        port = int(os.getenv("UVICORN_PORT", "8000"))
        workers = int(os.getenv("UVICORN_WORKERS", "1"))
    except ValueError:
        raise SystemExit("UVICORN_PORT and UVICORN_WORKERS must be integers") from None
    if not 0 <= port <= 65535 or workers < 1:
        raise SystemExit("Set UVICORN_PORT to 0–65535 and UVICORN_WORKERS to at least 1")
    if reload is None:
        reload = not frozen and workers == 1
    if reload and (frozen or workers > 1):
        raise SystemExit("Set UVICORN_RELOAD=false for the binary or when using multiple workers")

    uvicorn.run(
        os.getenv("UVICORN_APP") or "src.main:create_api",
        factory=True,
        host=os.getenv("UVICORN_HOST") or "127.0.0.1",
        port=port,
        workers=workers,
        reload=reload,
    )


def main() -> None:
    _configure_environment()
    serve_api()


if __name__ == "__main__":
    main()
