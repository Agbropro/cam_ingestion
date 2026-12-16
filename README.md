# MediaMTX camera relay

MediaMTX shares one upstream RTSP session per active camera path between
the WebRTC browser player and the RTSP inference app.
See [How MediaMTX serves the cameras](docs/MEDIAMTX.md) for the config lifecycle and Docker commands.

Run these commands from the repo root on a host that can reach the cameras.
Install the Python dependencies in your active environment, then create the
local credentials file if it does not already exist:

```sh
python3 -m pip install -r requirements.txt
test -e .env || install -m 600 .env.example .env
```

Fill in `CCTV_USER` and the passwords used by your selected cameras.
The full inventory currently uses `CCTV_PASS_A`, `CCTV_PASS_B`, and `CCTV_PASS_C`.
Startup loads `.env` automatically. Values already exported in your shell
take precedence. Select cameras in `.env`:

- Leave `RELAY_CAMERA` unset or blank to register every enabled camera.
  MediaMTX pulls each camera only when a reader requests its path.
- Set `RELAY_CAMERA=cam-papandayan` (or another enabled inventory camera key)
  to register only that camera with a persistent pull. Papandayan needs
  only `CCTV_USER` and `CCTV_PASS_A`.

Set `ADMIN_TOKEN`, `MEDIAMTX_CONTROL_PASSWORD`, and a separate
`ADMIN_SESSION_SECRET` in `.env`. Start the API with `python3 -m src.main`.
In `/docs`, authorize with the admin credential, call `POST /auth/admin/session`,
then replace the authorization value with the returned `access_token`.
Call `POST /mediamtx/config/apply` to write the live config.
For the first start, or when migrating from the old single-file mount, the
API reports that it saved the config but cannot confirm it yet. Start the
container with the new Compose definition and retry the request:

```sh
docker compose up -d --force-recreate mediamtx
```

Later camera changes can be applied through the same endpoint while
MediaMTX is running. A successful response confirms the loaded config.
Restart the API first if you changed its `.env` settings. Stop the relay
with `docker compose down`.

The default binding is local to the relay host. For a LAN test, export
`RELAY_BIND_IP` as the host's LAN interface IP and `RELAY_HOST` as that IP
or a hostname reachable by the readers, then restart the API and apply the config.
The relay allows reads from clients that can reach its ports. Restrict TCP
8554 and 8889 and UDP 8189 to the intended readers with network controls
before enabling the LAN binding.

If a port is already in use, edit the corresponding value in `.env`.
`RELAY_RTSP_PORT` controls the RTSP URL port (default 8554),
`RELAY_WEBRTC_HTTP_PORT` controls the browser URL port (default 8889),
and `RELAY_WEBRTC_UDP_PORT` controls WebRTC media (default 8189).
For example, set `RELAY_WEBRTC_UDP_PORT=8190`, then run
`docker compose up -d --force-recreate`. Changing only the UDP port
does not change the browser URL. Use your configured ports for LAN
firewall rules and client URLs.

The camera key selects an inventory entry. Its persisted `CAM-######`
ID is the relay path. Assign new cameras an unused six-digit ID and keep
it stable. Startup rejects duplicate IDs across the entire inventory.

On the relay host, open `http://127.0.0.1:8889/CAM-822803/` for preview
and point inference at `rtsp://127.0.0.1:8554/CAM-822803` using TCP.
For LAN readers, replace `127.0.0.1` with `RELAY_HOST`. Verify the feed with:

```sh
ffprobe -v error -rtsp_transport tcp -select_streams v:0 \
  -show_entries stream=codec_name,width,height,r_frame_rate \
  rtsp://127.0.0.1:8554/CAM-822803
```

Check that preview plays while inference is active. Confirm one upstream
session with both readers connected, and check that both readers recover
after a brief camera or relay interruption.

## Camera snapshots

With FFmpeg installed and MediaMTX running in all-camera mode, run
`python3 -m src.tools.snapshot`. This reads enabled cameras through the relay
using `RELAY_BIND_IP` and `RELAY_RTSP_PORT` and writes a JPEG for each to
`data/snapshot/<camera-id>.jpg`. It continues after individual failures
and returns a nonzero exit status if any captures fail. A failed capture
leaves its previous JPEG in place.

## Camera directory API

Install the dependencies in `requirements.txt`, then run from the repository root:

```sh
python3 -m src.main
```

The API listens on `UVICORN_HOST:UVICORN_PORT`.
With the defaults, open `http://127.0.0.1:8000/docs` for the response schemas and interactive API docs.
See [FastAPI and Uvicorn](docs/FASTAPI.md) for workers, ports, and the CLI reference.
See [Binary and systemd service](docs/BINARY_SERVICE.md) for the packaged deployment.

- `GET /cameras` lists the cameras selected by `RELAY_CAMERA`.
- `GET /cameras/{camera_id}` finds a selected camera by its stable ID or returns 404.

Responses include the ID, cam_key, name, and relay URLs. The URLs use
`RELAY_HOST`, `RELAY_RTSP_PORT`, and `RELAY_WEBRTC_HTTP_PORT`. The directory
reports configured cameras and does not verify that a stream is live.

For a frontend hosted at a different origin, set `CORS_ORIGINS` to a
comma-separated list of exact origins, including each scheme and port.
Restart the API after editing it. The apply endpoint requires an admin
bearer token. Keep that token out of the frontend build.
