import os
import sys
from pathlib import Path
from shutil import which

from dotenv import load_dotenv

from src.adapters.ffmpeg_snapshot import FFmpegSnapshotCapture
from src.adapters.yaml_inventory import YamlCameraInventory
from src.services.capture_camera_snapshots import CaptureCameraSnapshotsService


def main() -> None:
    if which("ffmpeg") is None:
        raise SystemExit("Install FFmpeg before running snapshots")

    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env", override=False, interpolate=False)
    host = os.getenv("RELAY_BIND_IP") or "127.0.0.1"
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    port = os.getenv("RELAY_RTSP_PORT") or "8554"
    directory = project_root / "data/snapshot"

    service = CaptureCameraSnapshotsService(
        inventory=YamlCameraInventory(project_root / "config/cameras.yaml"),
        capture=FFmpegSnapshotCapture(f"rtsp://{host}:{port}", directory),
    )
    try:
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
