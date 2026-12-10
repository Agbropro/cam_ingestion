import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.ports.capture_camera_snapshot import CaptureCameraSnapshotPort


class FFmpegSnapshotCapture(CaptureCameraSnapshotPort):
    def __init__(self, relay_url: str, directory: Path, timeout: float = 15) -> None:
        self.relay_url = relay_url
        self.directory = directory
        self.timeout = timeout

    def capture(self, camera_id: str) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=self.directory, suffix=".jpg", delete=False) as output:
            temporary = Path(output.name)
        try:
            result = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                    "-rtsp_transport", "tcp", "-i", f"{self.relay_url}/{camera_id}",
                    "-map", "0:v:0", "-frames:v", "1", "-q:v", "2", str(temporary),
                ],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or "FFmpeg could not capture a frame")
            if temporary.stat().st_size == 0:
                raise RuntimeError("No video frame received")
            temporary.replace(self.directory / f"{camera_id}.jpg")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"No snapshot within {self.timeout:g} seconds") from None
        finally:
            temporary.unlink(missing_ok=True)
