# Run the camera API as a Linux binary

See [Systemd services and the camera API schedule](SYSTEMD.md) for the difference between system and user services and a guide to every unit setting.

The binary serves the same FastAPI routes and reads the existing `.env` and camera inventory at startup. Keep the project directory in place so the service can read `config/cameras.yaml` and write the MediaMTX config. MediaMTX continues running in Docker.

## Build it yourself on vision

```bash
cd /mnt/secondary/cam_ingestion
source /mnt/secondary/lpr-nba/.lpr-venv/bin/activate
python -m pip install -r requirements-build.txt
BUILD_PYTHON="$VIRTUAL_ENV/bin/python" bash scripts/build-binary.sh
```

`source` activates the virtual environment in your current shell. `python -m pip` installs build and application dependencies into that environment. `BUILD_PYTHON` tells the build script exactly which Python interpreter to use. The script runs PyInstaller with these options:

| Option | Purpose |
|---|---|
| `deploy/binary_entry.py` | Entry script PyInstaller follows. It prepares worker process startup and calls `src.main.main()`. |
| `--onefile --name cam-ingestion` | Package the Python interpreter and dependencies into a single executable named `cam-ingestion`. |
| `--collect-submodules uvicorn` | Bundle Uvicorn modules it selects dynamically at runtime. |
| `--paths .` | Make the repository root available during import discovery. |
| `--specpath build --workpath build/pyinstaller --distpath dist` | Put the generated build recipe and intermediate files in `build/` and the executable in `dist/`. |
| `--noconfirm` | Allow the build to replace a previous build artifact. |

The executable is built for the OS and CPU architecture of the build machine. Your `.env`, camera inventory, and MediaMTX config stay in the project directory. Run the binary from the repository root or set `CAM_INGESTION_ROOT` to the directory with those files.

To try the binary without competing with the scheduled service, use another port:

```bash
UVICORN_HOST=127.0.0.1 UVICORN_PORT=2501 ./dist/cam-ingestion
```

Open `http://127.0.0.1:2501/docs` from `vision` or run `curl http://127.0.0.1:2501/cameras` in another terminal. Press Ctrl+C when finished.

## Daily schedule

The user timer starts the API at **08:00** and stops it at **17:00** using the device's local time. When the timer starts, it checks the time immediately so a boot during the day starts the API. The API is unavailable outside that window. The MediaMTX container runs separately.

On a fresh checkout, [copy and customize the example units](SYSTEMD.md#install-and-manage-the-user-service). Then install the local units from the repository root:

```bash
systemctl --user link "$PWD/deploy/systemd/cam-ingestion.service" "$PWD/deploy/systemd/cam-ingestion-hours.service"
systemctl --user enable --now "$PWD/deploy/systemd/cam-ingestion-hours.timer"
systemctl --user list-timers cam-ingestion-hours.timer
```

The service unit sets `VIRTUAL_ENV` and puts `/mnt/secondary/lpr-nba/.lpr-venv/bin` first on `PATH`, like activation in your terminal. The executable uses its bundled Python runtime. The unit uses `UVICORN_HOST` and `UVICORN_PORT` from `.env`. The frontend still uses `http://192.168.98.6:2500` while the API is running.

After you build a new binary or change `.env`, run the following during the scheduled hours to load the new version:

```bash
systemctl --user try-restart cam-ingestion.service
systemctl --user status cam-ingestion.service
journalctl --user -u cam-ingestion.service -f
```

`try-restart` restarts an active service. If the service is stopped, the schedule starts it at the next opening time. Use `loginctl show-user "$USER" -p Linger` to check whether the timer can run without an active login. Enable this with `loginctl enable-linger "$USER"` if your host policy allows it.
