import os
import sys
from pathlib import Path
from shutil import which

from dotenv import load_dotenv

from src.adapters.ffmpeg_snapshot import FFmpegSnapshotCapture
from src.adapters.yaml_inventory import YamlCameraInventory
from src.services.capture_camera_snapshots import CaptureCameraSnapshotsService
from src.settings import env_base_url, env_port, env_seconds, url_host


def main() -> None:
    if which("ffmpeg") is None:
        raise SystemExit("Install FFmpeg before running snapshots")

    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env", override=False, interpolate=False)
    host = os.getenv("RELAY_BIND_IP") or "127.0.0.1"
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    directory = project_root / (os.getenv("SNAPSHOT_DIRECTORY") or "data/snapshot")
    inventory_path = project_root / (os.getenv("CAMERA_INVENTORY_PATH") or "config/cameras.yaml")
    try:
        port = env_port("RELAY_RTSP_PORT", 8554)
        relay_url = env_base_url(
            "SNAPSHOT_RTSP_BASE_URL", f"rtsp://{url_host(host)}:{port}", ("rtsp", "rtsps")
        )
        service = CaptureCameraSnapshotsService(
            inventory=YamlCameraInventory(inventory_path),
            capture=FFmpegSnapshotCapture(
                relay_url, directory, timeout=env_seconds("SNAPSHOT_TIMEOUT_SECONDS", 15)
            ),
        )
        results = service.execute()
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise SystemExit(str(error)) from None

    for camera_id, error in results.items():
        if error is not None:
            print(f"{camera_id}: {error}", file=sys.stderr)
    captured = sum(error is None for error in results.values())
    print(f"Saved {captured}/{len(results)} snapshots to {directory}")
    if captured != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
