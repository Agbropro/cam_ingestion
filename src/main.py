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


def _camera_alias() -> str | None:
    return os.environ.get("RELAY_CAMERA", "").strip() or None


def create_api() -> "FastAPI":
    from src.delivery.https.handler import create_handler

    project_root = _configure_environment()
    directory = ListRelayCamerasService(
        inventory=YamlCameraInventory(project_root / "config/cameras.yaml"),
        alias=_camera_alias(),
    )
    return create_handler(
        directory,
        relay_host=os.getenv("RELAY_HOST") or "127.0.0.1",
        rtsp_port=os.getenv("RELAY_RTSP_PORT") or "8554",
        preview_port=os.getenv("RELAY_WEBRTC_HTTP_PORT") or "8889",
    )


def main() -> None:
    project_root = _configure_environment()
    relay: PrepareCameraRelayPort = PrepareCameraRelayService(
        inventory=YamlCameraInventory(project_root / "config/cameras.yaml"),
        relay_config=MediaMTXConfigWriter(project_root / "mediamtx.local.yml"),
    )
    host = os.environ.get("RELAY_HOST", "127.0.0.1")
    try:
        relay.execute(host, alias=_camera_alias())
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
