from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from fcntl import LOCK_EX, flock
from os import fchmod
from pathlib import Path
from stat import S_IMODE
from tempfile import NamedTemporaryFile
from threading import Lock

from ruamel.yaml import YAML, YAMLError

from src.domain.models import Camera, CameraSource
from src.ports.load_camera_inventory import LoadCameraInventoryPort
from src.ports.set_camera_enabled import SetCameraEnabledPort
from src.services.camera_selection import validate_camera_ids


class YamlCameraInventory(LoadCameraInventoryPort, SetCameraEnabledPort):
    """Read and edit the camera inventory stored in YAML."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._cache_lock = Lock()
        self._cached_revision: tuple[int, int, int, int, int] | None = None
        self._cached_sources: dict[str, CameraSource] = {}

    def load(self) -> dict[str, CameraSource]:
        """Reuse parsed camera sources until the inventory file changes."""
        with self._cache_lock:
            revision = self._file_revision()
            # Cache hit: the file revision matches, so reuse the parsed cameras.
            if revision == self._cached_revision:
                return self._cached_sources.copy()

            # Cache miss: the file is new or changed, so read and parse the YAML.
            _, document = self._read()
            sources = self._sources(document)
            # Cache the result only if the file stayed unchanged during the read.
            if revision == self._file_revision():
                self._cached_revision = revision
                self._cached_sources = sources
            return sources.copy()

    def _file_revision(self) -> tuple[int, int, int, int, int]:
        """Identify both in-place edits and atomic file replacements."""
        info = self.path.stat()
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns

    @contextmanager
    def locked(self) -> Iterator[None]:
        """Serialize inventory edits and relay applies across workers."""
        with self.path.with_suffix(self.path.suffix + ".lock").open("a") as lock:
            flock(lock, LOCK_EX)
            yield

    def set_enabled(self, camera_id: str, enabled: bool) -> tuple[str, Camera] | None:
        """Save a camera's enabled flag while preserving the YAML comments."""
        with self.locked():
            parser, document = self._read()
            sources = self._sources(document)
            validate_camera_ids(sources)
            for cam_key, source in sources.items():
                if source.camera.id != camera_id:
                    continue
                if source.camera.is_enabled != enabled:
                    document["cameras"][cam_key]["enabled"] = enabled
                    self._write(parser, document)
                return cam_key, replace(source.camera, is_enabled=enabled)
        return None

    def _read(self) -> tuple[YAML, dict]:
        """Read a round-trip YAML document and hide parser source lines on error."""
        parser = YAML()
        parser.preserve_quotes = True
        # Keep camera URLs on one line when saving an enabled flag.
        parser.width = 4096
        try:
            return parser, parser.load(self.path.read_text(encoding="utf-8"))
        except YAMLError:
            # Parser errors can include the original source line.
            raise ValueError("Invalid camera inventory YAML") from None

    @staticmethod
    def _sources(document: dict) -> dict[str, CameraSource]:
        """Convert YAML entries to camera sources."""
        return {
            cam_key: CameraSource(
                camera=Camera(id=entry["id"], name=entry["name"], is_enabled=entry["enabled"]),
                url_template=entry["url"],
            )
            for cam_key, entry in document["cameras"].items()
        }

    def _write(self, parser: YAML, document: dict) -> None:
        """Replace the inventory atomically after the full YAML has been written."""
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as output:
            temporary = Path(output.name)
            try:
                parser.dump(document, output)
                fchmod(output.fileno(), S_IMODE(self.path.stat().st_mode))
                output.close()
                temporary.replace(self.path)
            finally:
                temporary.unlink(missing_ok=True)
