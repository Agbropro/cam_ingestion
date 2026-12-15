# How MediaMTX serves the cameras

**FastAPI writes the configuration. Docker starts the container. MediaMTX
connects to the cameras and sends video to readers.** Starting FastAPI
alone starts no camera streams.

```text
config/cameras.yaml + .env
            │
            ▼
FastAPI POST /mediamtx/config/apply
            │
            ▼
data/mediamtx/mediamtx.yml on the host
            │ Docker bind mount
            ▼
/etc/mediamtx/mediamtx.yml inside the container
            │
            ▼
Hikvision camera ── upstream RTSP ──► MediaMTX
                                        ├── RTSP over TCP ──► inference and snapshots
                                        └── WebRTC ──► browser preview
```

## Where each setting lives

| File | What uses it | What it controls |
|---|---|---|
| [config/cameras.yaml](../config/cameras.yaml) | FastAPI's camera inventory and config generator | Camera key, stable ID, display name, upstream RTSP URL template, and whether the camera is enabled. |
| `.env` | The Python app and Docker Compose each read it | Camera credentials, camera selection, advertised relay address, published ports, and API settings. See [.env.example](../.env.example). |
| `data/mediamtx/mediamtx.yml` | MediaMTX reads it as `/etc/mediamtx/mediamtx.yml` | The actual upstream URLs, stream paths, permissions, and MediaMTX settings. It contains usable credentials and is Git-ignored. |
| [compose.yaml](../compose.yaml) | Docker Compose | Which MediaMTX image runs, which ports Docker publishes, and how it attaches the generated file. |

The generator uses the camera key (for example, `cam-papandayan`) to select a
camera and its ID (`CAM-822803`) as the stream path. IDs come from the
inventory and stay the same when you regenerate. FastAPI substitutes the
camera credentials into each upstream URL and URL-encodes them. For example,
a literal `$` becomes `%24`. This is URL encoding, so the generated file
still needs to be kept private.

## What happens when a client opens a stream

- With `RELAY_CAMERA` blank, the generated file registers every enabled
  camera. MediaMTX opens a camera connection when the first reader requests
  its path and closes it after the last reader leaves and the idle timeout
  expires. If inference reads every camera continuously, each camera will
  have an active upstream connection.
- With `RELAY_CAMERA=cam-papandayan`, only Papandayan is registered and
  MediaMTX maintains its upstream connection even with no readers.
- Readers of the **same path** share that upstream connection. Each still
  receives its own copy from MediaMTX. The browser and inference app decode
  video on their own devices.
- The browser loads the player and negotiates WebRTC over HTTP, then receives
  its media over UDP in this setup. The inference app opens the RTSP URL and
  receives video over TCP.
- MediaMTX relays the camera's encoded video at the camera's frame rate.
  This project does not transcode it. If the page loads but reports an
  unsupported codec, check the camera profile. H.264 without B-frames
  is the more compatible option for WebRTC. An RTSP reader can still work
  with an H.265 feed that the browser rejects.

[MediaMTX architecture](https://mediamtx.org/docs/features/architecture) ·
[WebRTC codecs and connectivity](https://mediamtx.org/docs/features/webrtc-specific-features)

## What compose.yaml does

| Setting | Effect |
|---|---|
| `services.mediamtx` | Names the service for commands like `docker compose logs mediamtx`. |
| `image` | Uses `MEDIAMTX_IMAGE`, which defaults to the pinned `bluenviron/mediamtx:1.21.3`. The container runs MediaMTX and reads `/etc/mediamtx/mediamtx.yml`. |
| `ports` | Publishes container listeners on the Docker host. Each entry follows `HOST_IP:HOST_PORT:CONTAINER_PORT/PROTOCOL`. Clients use the host side. |
| `environment.MTX_WEBRTCLOCALUDPADDRESS` | Overrides MediaMTX's UDP listener address. The same `RELAY_WEBRTC_UDP_PORT` is used inside and outside the container so the advertised media port matches Docker's mapping. |
| `command` | Tells MediaMTX to read `/etc/mediamtx/mediamtx.yml`. |
| `volumes` | Mounts `MEDIAMTX_CONFIG_DIR` (`./data/mediamtx` by default) at `/etc/mediamtx`. The container can see when the API atomically replaces the config. The mount is read-only, and Compose requires the host directory to exist. |
| Control API port | Publishes container TCP port 9997 on the host's loopback only. FastAPI uses `MEDIAMTX_CONTROL_PORT` and `MEDIAMTX_CONTROL_PASSWORD` to confirm the loaded configuration. |

| Client port setting | Host default | Inside the container | Purpose |
|---|---:|---:|---|
| `RELAY_RTSP_PORT` | `8554/TCP` | `8554/TCP` | Inference, RTSP players, and snapshots. |
| `RELAY_WEBRTC_HTTP_PORT` | `8889/TCP` | `8889/TCP` | Browser player and WebRTC signaling. |
| `RELAY_WEBRTC_UDP_PORT` | `8189/UDP` | Same as the host setting | Browser WebRTC media. This port is absent from the browser URL. |

`RELAY_BIND_IP` tells Docker which **host interface** to publish on.
It defaults to loopback (`127.0.0.1`). `RELAY_HOST` tells the config
generator what **address to advertise** to WebRTC clients in
`webrtcAdditionalHosts`. FastAPI also uses it when it builds the player
and RTSP URLs. When a browser runs on another device, use the relay server's
reachable LAN address and ensure it can reach the configured TCP and UDP
ports. Stream reads are allowed without a login from clients that can reach
the published ports. The FastAPI admin token protects config generation.

[Docker bind mounts](https://docs.docker.com/engine/storage/bind-mounts/) ·
[MediaMTX 1.21.3 config reference](https://raw.githubusercontent.com/bluenviron/mediamtx/v1.21.3/mediamtx.yml)

## Apply a config

1. Start the API and exchange `ADMIN_TOKEN` for an admin session
   at `POST /auth/admin/session`. Call `POST /mediamtx/config/apply` with
   the session token. The API writes the
   live config atomically and checks the running relay through the local
   Control API.
2. On the first apply, or if the old container still uses a single-file
   mount of `mediamtx.local.yml` to `/mediamtx.yml`, the API can save the
   new file without confirming it. Validate and
   start the service with the new directory mount, then retry apply:

   ```sh
   docker compose config --quiet
   docker compose run --rm --no-deps mediamtx --validate-conf /etc/mediamtx/mediamtx.yml
   docker compose up -d --force-recreate mediamtx
   ```

   The validation container does not publish the service ports or check
   camera connectivity. Recreating the live service briefly disconnects
   readers.
3. For subsequent camera changes, call apply again. `applied: true` means
   MediaMTX loaded the expected configuration. Check actual video using
   the WebRTC player or an RTSP reader. On-demand cameras connect when
   a reader opens their path.

| What changed | What to run |
|---|---|
| Camera IDs, enabled cameras, or source URLs in `config/cameras.yaml` | Call the apply endpoint. |
| `CCTV_*`, `RELAY_CAMERA`, `RELAY_HOST`, or `MEDIAMTX_CONTROL_PASSWORD` | Restart FastAPI to reload `.env`, then call apply. |
| `RELAY_BIND_IP`, a published relay port, or the Control API port | Recreate MediaMTX. Restart FastAPI if it uses the changed port. |
| MediaMTX image tag | Set `MEDIAMTX_IMAGE`, pull the image, and recreate the service. Check Control API compatibility when changing versions. |
| `UVICORN_*`, `CORS_ORIGINS`, or `ADMIN_TOKEN` | Restart FastAPI. See [FASTAPI.md](FASTAPI.md). |
| `MEDIAMTX_CONFIG_DIR` | Restart FastAPI and apply to write the file in the new directory, then recreate MediaMTX to mount it. Apply can report that the new file was saved while the old container still runs. |

## Deployment overrides

Set these in `.env`. Environment variables exported before starting the application take precedence.

| Setting | Default and purpose |
|---|---|
| `CAMERA_INVENTORY_PATH` | `config/cameras.yaml`. Used by the API and snapshot tool. Relative paths start at the repository root. |
| `RELAY_WEBRTC_BASE_URL`, `RELAY_RTSP_BASE_URL` | Optional public URL prefixes for `stream_url` and `rtsp_url`. Leave blank to derive them from `RELAY_HOST` and the corresponding ports. These affect API responses. Docker bindings and the WebRTC advertised host are configured separately. |
| `RELAY_SOURCE_ON_DEMAND` | Blank uses on-demand for all cameras and a persistent pull for a single selected camera. Set `true` or `false` to override either mode. Restart FastAPI and apply the change. |
| `MEDIAMTX_CONTROL_BASE_URL`, `MEDIAMTX_CONTROL_USER` | Default to `http://127.0.0.1:<MEDIAMTX_CONTROL_PORT>` and `cam-ingestion`. The base URL controls what FastAPI connects to. Compose still publishes the management port on loopback. Changing the user requires restarting FastAPI and applying the config. |
| `MEDIAMTX_APPLY_TIMEOUT_SECONDS`, `MEDIAMTX_CONTROL_REQUEST_TIMEOUT_SECONDS`, `MEDIAMTX_CONTROL_POLL_INTERVAL_SECONDS` | `5`, `1`, and `0.25` seconds respectively. Control the confirmation window, individual HTTP requests, and the pause between checks. |
| `SNAPSHOT_DIRECTORY`, `SNAPSHOT_TIMEOUT_SECONDS`, `SNAPSHOT_RTSP_BASE_URL` | Default to `data/snapshot`, `15` seconds per camera, and the RTSP URL derived from the relay binding and port. A snapshot URL override affects only the snapshot tool. |

## Docker commands for this service

Run these from the repo root. `mediamtx` scopes a command to the Compose
service where supported.

| Command | Effect |
|---|---|
| `docker compose up -d mediamtx` | Create and start the service in the background. Compose may reuse an existing container when the service definition is unchanged. |
| `docker compose up -d --force-recreate mediamtx` | Replace the container even when the service definition is unchanged. Use this for first setup or changes to the image, published ports, or mounts. |
| `docker compose stop mediamtx` | Stop the process and disconnect readers. Keep the container. |
| `docker compose start mediamtx` | Start the existing stopped container with its existing Compose settings. |
| `docker compose restart mediamtx` | Stop and start the existing container. Use recreation to apply changed Compose settings. |
| `docker compose down` | Stop and remove the Compose project's containers and managed network. The host config and inventory remain on disk. |
| `docker compose rm mediamtx` | Remove the stopped service container. Use `up` to create it again. |
| `docker compose pull mediamtx` | Download the image for the current pinned tag. It does not replace the running container or select a newer tag. |
| `docker compose run --rm --no-deps mediamtx --validate-conf /etc/mediamtx/mediamtx.yml` | Run an isolated config validation as a temporary Compose container. |
| `docker compose config --quiet` | Check that Compose resolves the service definition. |
| `docker compose ps mediamtx` | Show the container status and published ports. |
| `docker compose port mediamtx 8554` | Show the address and port published for the container's RTSP listener. |
| `docker compose logs -f --tail=50 mediamtx` | Follow recent MediaMTX logs. Ctrl+C exits the log viewer. |

A bind error usually means the requested host IP and port are unavailable.
Adjust the matching `RELAY_*_PORT` and recreate. If RTSP returns a path
error, verify that the apply response lists that exact camera ID. `GET /cameras` shows what the API
selects from the inventory. It does not inspect what the container has
loaded or whether cameras are online.

[Docker Compose up](https://docs.docker.com/reference/cli/docker/compose/up/) ·
[Docker Compose commands](https://docs.docker.com/reference/cli/docker/compose/)
