import os
from pathlib import Path

from dotenv import load_dotenv

from src.adapters.mediamtx_config import MediaMTXConfigWriter
from src.adapters.yaml_inventory import YamlCameraInventory
from src.ports.prepare_camera_relay import PrepareCameraRelayPort
from src.services.prepare_camera_relay import PrepareCameraRelayService


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env", override=False, interpolate=False)
    relay: PrepareCameraRelayPort = PrepareCameraRelayService(
        inventory=YamlCameraInventory(project_root / "config/cameras.yaml"),
        relay_config=MediaMTXConfigWriter(project_root / "mediamtx.local.yml"),
    )
    host = os.environ.get("RELAY_HOST", "127.0.0.1")
    try:
        relay.execute(host, alias=os.environ.get("RELAY_CAMERA", "").strip() or None)
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
