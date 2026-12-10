# MediaMTX camera relay

MediaMTX shares one upstream RTSP session per active camera path between
the WebRTC browser player and the RTSP inference app.

Run these commands from the repo root on a host that can reach the cameras.
Install the Python dependencies in your active environment, then create the
local credentials file if it does not already exist:

```sh
python3 -m pip install -r requirements.txt
test -e .env || install -m 600 .env.example .env
```

Fill in `CCTV_USER` and the passwords used by your selected cameras.
The full inventory uses both `CCTV_PASS_A` and `CCTV_PASS_B`.
Startup loads `.env` automatically. Values already exported in your shell
take precedence. Choose a mode in `.env`:

- Leave `RELAY_CAMERA` unset or blank to register every enabled camera.
  MediaMTX pulls each camera only when a reader requests its path.
- Set `RELAY_CAMERA=cam-papandayan` (or another enabled inventory alias)
  to register only that camera with a persistent pull. Papandayan needs
  only `CCTV_USER` and `CCTV_PASS_A`.

Then run:

```sh
python3 -m src.main
docker compose up -d --force-recreate
docker compose logs -f mediamtx
```

`src.main` writes all selected paths into one private `mediamtx.local.yml`.
Repeat the first two commands after changing the inventory or camera
selection. Stop the relay with `docker compose down`.

The default binding is local to the relay host. For a LAN test, export
`RELAY_BIND_IP` as the host's LAN interface IP and `RELAY_HOST` as that IP
or a hostname reachable by the readers, then regenerate and restart.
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

The camera alias selects an inventory entry. Its persisted `CAM-######`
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
python3 -m uvicorn src.main:create_api --factory
```

Open `http://127.0.0.1:8000/docs` for the response schemas and interactive API docs.

- `GET /cameras` lists the cameras selected by `RELAY_CAMERA`.
- `GET /cameras/{camera_id}` finds a selected camera by its stable ID or returns 404.

Responses include the ID, alias, name, and relay URLs. The URLs use
`RELAY_HOST`, `RELAY_RTSP_PORT`, and `RELAY_WEBRTC_HTTP_PORT`. The directory
reports configured cameras and does not verify that a stream is live.
