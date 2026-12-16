# Systemd services and the camera API schedule

Systemd runs programs in the background, tracks their state, and can restart them after a failure. A **unit** is a file that tells systemd what to manage. A `.service` unit runs a program. A `.timer` unit tells systemd when to activate another unit.

## System services and user services

| | System service | User service |
|---|---|---|
| Which manager runs it | The machine's system manager | The manager for one Linux account |
| Where custom units usually go | `/etc/systemd/system/` | `~/.config/systemd/user/` |
| How to manage it | `systemctl`, usually with `sudo` for changes | `systemctl --user` as the account owner |
| Who runs the program | Root by default. Use `User=` to choose a regular account. | The account that owns the user manager. |
| When enabled units can start | When the system reaches the target listed in `[Install]`, typically at boot. | When the user manager starts. With lingering enabled, it can start at boot and continue after logout. |

On `vision`, `~` is `/home/nicho` when you log in as `nicho`. The three installed user units are symlinks under `/home/nicho/.config/systemd/user/`. They point to local unit files in [deploy/systemd](../deploy/systemd/). Git ignores those local files and tracks the `.example` templates. After editing a local unit, run `systemctl --user daemon-reload` so the manager rereads it.

The account controls who owns the process. Web access depends on the address and port that FastAPI listens on. Our user service still serves the frontend at `http://192.168.98.6:2500` while the API is running. [systemd execution settings](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)

## `cam-ingestion.service` runs FastAPI

This is the long-running API process. It runs the executable you build with PyInstaller. See the [binary build guide](BINARY_SERVICE.md).

| Entry | Meaning in this project |
|---|---|
| `[Unit]` | Holds the unit's description and any rules about how it relates to other units. |
| `Description=Camera ingestion FastAPI service` | The readable name shown by `systemctl status`. |
| `[Service]` | Defines the program to launch and its runtime settings. |
| `WorkingDirectory=/mnt/secondary/cam_ingestion` | Sets the working directory before launching the binary, like changing to that directory in a terminal. |
| `Environment=CAM_INGESTION_ROOT=…` | Tells the binary where to find `.env`, the camera inventory, and relay configuration files. |
| `Environment=UVICORN_RELOAD=false` | Disables development auto-reload for the packaged service. |
| `Environment=VIRTUAL_ENV=…` | Sets the path to the LPR virtual environment. |
| `Environment=PATH=…` | Puts the LPR environment's `bin` directory first when the process looks up commands. The executable itself runs its bundled Python. |
| `ExecStart=/mnt/secondary/cam_ingestion/dist/cam-ingestion` | The executable systemd launches when the service starts. |
| `Restart=on-failure` | Restarts the API after a failure, such as an unexpected nonzero exit. An explicit `systemctl stop` keeps it stopped. |
| `RestartSec=3` | Waits three seconds between a failure and a restart attempt. |
| `UMask=0077` | Removes group and other-user permissions from the default mode of new files the process creates. It leaves existing file permissions as they are. |

The main unit has no `[Install]` section because the timer decides when it starts. You can still start or stop it manually. A manual start outside the schedule can keep it running until the next schedule check. [systemd service settings](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)

## How the timer starts and stops the API

```mermaid
flowchart LR
    Timer[cam-ingestion-hours.timer] -->|08:00, 17:00, or timer activation| Check[cam-ingestion-hours.service]
    Check --> Script[cam-ingestion-hours.sh checks local time]
    Script -->|08:00 through 16:59| Start[Start cam-ingestion.service]
    Script -->|Outside those hours| Stop[Stop cam-ingestion.service]
```

### `cam-ingestion-hours.service`

| Entry | Meaning |
|---|---|
| `[Unit]` and `Description=…` | Identify the unit that checks whether the API should be running. |
| `[Service]` | Holds the command and its execution settings. |
| `Type=oneshot` | Runs a short task and waits for it to finish. Seeing this helper as inactive after a successful run is normal. |
| `ExecStart=/bin/bash …/cam-ingestion-hours.sh` | Runs the script that reads the local hour and calls `systemctl --user start` or `stop`. |

The script clears `TZ` so `date` uses the device's timezone. The `10#` in `10#$hour` tells Bash to treat values such as `08` and `09` as decimal numbers.

### `cam-ingestion-hours.timer`

| Entry | Meaning |
|---|---|
| `[Unit]` and `Description=…` | Identify the daily schedule in `systemctl list-timers`. |
| `[Timer]` | Holds the times that trigger the helper service. |
| `OnCalendar=*-*-* 08:00:00` | Triggers every day at 08:00 in the device's local timezone. The asterisks mean every year, month, and day. |
| `OnCalendar=*-*-* 17:00:00` | Also triggers every day at 17:00. The helper decides to stop the API at that hour. |
| `OnActiveSec=1s` | Checks the time about a second after the timer is started. If `vision` boots at noon, the check starts the API without waiting until the next morning. |
| `AccuracySec=1s` | Gives systemd roughly a one-second scheduling window for the trigger. |
| `Unit=cam-ingestion-hours.service` | Chooses the helper service to run at each trigger. |
| `[Install]` and `WantedBy=timers.target` | Tell `systemctl enable` to register the timer with the user manager's normal timer startup. |

The enabled timer uses lingering for `nicho`, so the user manager can start at boot and keep running without an active SSH session. Starting or stopping the API through this timer does not change the MediaMTX container. [Timers](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html) · [Lingering](https://www.freedesktop.org/software/systemd/man/latest/loginctl.html)

## Install and manage the user service

These units are already linked on `vision`. In a fresh checkout, copy the examples from the repo root:

```bash
cp -n deploy/systemd/cam-ingestion.service.example deploy/systemd/cam-ingestion.service
cp -n deploy/systemd/cam-ingestion-hours.service.example deploy/systemd/cam-ingestion-hours.service
cp -n deploy/systemd/cam-ingestion-hours.timer.example deploy/systemd/cam-ingestion-hours.timer
```

Replace `/path/to/cam_ingestion` and `/path/to/venv` in the local units with absolute paths on your host. The timer and the helper script both use 08:00–17:00. To change the schedule, update the local timer and the hour check in `cam-ingestion-hours.sh` together. After building the binary, link and enable the units:

```bash
systemctl --user link "$PWD/deploy/systemd/cam-ingestion.service" \
  "$PWD/deploy/systemd/cam-ingestion-hours.service"
systemctl --user enable --now "$PWD/deploy/systemd/cam-ingestion-hours.timer"
loginctl enable-linger "$USER"
```

`link` makes the repo files visible to the manager. `enable` arranges for startup with that manager. `--now` also starts the timer immediately. `daemon-reload` rereads unit definitions after you edit them. Restart the timer after editing its schedule and restart the API after building a new executable or changing its startup settings.

| Command | What it does |
|---|---|
| `systemctl --user status cam-ingestion.service` | Shows whether the API is running and includes recent log lines. |
| `systemctl --user list-timers cam-ingestion-hours.timer` | Shows the previous and next schedule checks. |
| `systemctl --user cat cam-ingestion.service cam-ingestion-hours.timer` | Shows the active unit definitions and their paths. |
| `journalctl --user -u cam-ingestion.service -f` | Follows FastAPI logs. Press Ctrl+C to exit the log viewer. |
| `systemctl --user start cam-ingestion.service` | Starts the API immediately. |
| `systemctl --user stop cam-ingestion.service` | Stops the API immediately. The enabled timer can still start it at the next opening time. |
| `systemctl --user try-restart cam-ingestion.service` | Reloads a rebuilt binary if the API is already running. |
| `systemctl --user disable --now cam-ingestion-hours.timer` | Stops the timer and removes its startup link. Stop the API separately if it is running. |

## Create a system-wide service instead

For a simple system service that starts at boot, create `/etc/systemd/system/cam-ingestion.service` with `sudoedit`. Use a regular account and absolute paths:

```ini
[Unit]
Description=Camera ingestion FastAPI service

[Service]
User=nicho
WorkingDirectory=/mnt/secondary/cam_ingestion
Environment=CAM_INGESTION_ROOT=/mnt/secondary/cam_ingestion
Environment=UVICORN_RELOAD=false
Environment=VIRTUAL_ENV=/mnt/secondary/lpr-nba/.lpr-venv
Environment=PATH=/mnt/secondary/lpr-nba/.lpr-venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/mnt/secondary/cam_ingestion/dist/cam-ingestion
Restart=on-failure
RestartSec=3
UMask=0077

[Install]
WantedBy=multi-user.target
```

`User=nicho` makes the system manager run the API as your regular account. `WantedBy=multi-user.target` makes `enable` register it with regular system boot. Stop the user timer and API before starting a system service for this app so both instances do not try to bind the same port. This is a migration option. `vision` currently uses the user service.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now cam-ingestion.service
sudo systemctl status cam-ingestion.service
sudo journalctl -u cam-ingestion.service -f
```

For **the same daily schedule under the system manager**, omit `[Install]` from the main API service. Put the timer and its helper service under `/etc/systemd/system/` as well. Set the helper's `ExecStart` to a system-owned copy of the scheduling script and change its two calls to `systemctl start cam-ingestion.service` and `systemctl stop cam-ingestion.service`, so they address the system manager. The system helper can run as root to control system units, so keep the helper script in a directory that ordinary users cannot edit. The API process itself still runs as `nicho`. Run `sudo systemctl daemon-reload`, then `sudo systemctl enable --now cam-ingestion-hours.timer`. [Systemctl reference](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
