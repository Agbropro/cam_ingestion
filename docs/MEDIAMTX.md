# How MediaMTX serves the cameras

**FastAPI writes the configuration. Docker starts the container. MediaMTX
connects to the cameras and sends video to readers.** Starting FastAPI
alone starts no camera streams.

```text
config/cameras.yaml + .env
            │
            ▼
FastAPI POST /mediamtx/config/generate
            │
            ▼
mediamtx.local.yml on the host
            │ Docker bind mount
            ▼
/mediamtx.yml inside the container
            │
            ▼
Hikvision camera ── upstream RTSP ──► MediaMTX
                                        ├── RTSP over TCP ──► inference and snapshots
                                        └── WebRTC ──► browser preview
```

## Where each setting lives

| File | What uses it | What it controls |
|---|---|---|
| [config/cameras.yaml](../config/cameras.yaml) | FastAPI's camera inventory and config generator | Camera alias, stable ID, display name, upstream RTSP URL template, and whether the camera is enabled. |
| `.env` | The Python app and Docker Compose each read it | Camera credentials, camera selection, advertised relay address, published ports, and API settings. See [.env.example](../.env.example). |
| `mediamtx.local.yml` | MediaMTX in the container reads it as `/mediamtx.yml` | The actual upstream URLs, stream paths, permissions, and MediaMTX settings. It contains usable credentials and is Git-ignored. |
| [compose.yaml](../compose.yaml) | Docker Compose | Which MediaMTX image runs, which ports Docker publishes, and how it attaches the generated file. |

The generator uses the alias (for example, `cam-papandayan`) to select a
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
| `image: bluenviron/mediamtx:1.21.3` | Uses the pinned official image. The container runs MediaMTX and reads `/mediamtx.yml`. There is no image build step in this repo. |
| `ports` | Publishes container listeners on the Docker host. Each entry follows `HOST_IP:HOST_PORT:CONTAINER_PORT/PROTOCOL`. Clients use the host side. |
| `environment.MTX_WEBRTCLOCALUDPADDRESS` | Overrides MediaMTX's UDP listener address. The same `RELAY_WEBRTC_UDP_PORT` is used inside and outside the container so the advertised media port matches Docker's mapping. |
| `volumes` | Mounts the host file `./mediamtx.local.yml` as the container file `/mediamtx.yml`. `read_only: true` prevents the container writing it. `create_host_path: false` means startup fails if the generated host file is missing. |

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

## Generate, validate, and apply a config

1. Start the API with `python3 -m src.main`. In its `/docs` page, click
   **Authorize**, enter `MEDIAMTX_ADMIN_TOKEN`, and call
   `POST /mediamtx/config/generate`. Check that the response lists the
   expected camera IDs. The API writes the file and returns
   `restart_required: true`.
2. From the repo root, optionally validate the Compose definition and
   the generated MediaMTX config, then apply it:

   ```sh
   docker compose config --quiet
   docker compose run --rm --no-deps mediamtx --validate-conf /mediamtx.yml
   docker compose up -d --force-recreate mediamtx
   ```

   The validation command creates a temporary container, checks the file,
   and removes the container. It does not publish the service ports or
   verify camera connectivity. The final command replaces the live
   container and briefly disconnects existing readers.
3. Check the running service and try a real video read:

   ```sh
   docker compose ps mediamtx
   docker compose logs --tail=50 mediamtx
   ffprobe -v error -rtsp_transport tcp -select_streams v:0 \
     -show_entries stream=codec_name,width,height,avg_frame_rate \
     rtsp://127.0.0.1:8554/CAM-822803
   ```

   Substitute your configured host and RTSP port in the probe. With
   on-demand mode, the probe itself opens a reader and triggers the pull.
   For the browser check, open `http://<relay-host>:<webrtc-http-port>/CAM-822803/`
   and confirm that the video plays. A running container or a loaded page
   alone does not prove the camera is streaming.

**Why recreate after generation?** The writer saves a temporary file and
atomically replaces `mediamtx.local.yml`. The existing container has a
file-level bind mount, which can still reference the old file. Recreation
mounts the new file and reapplies the current Compose port and environment
settings. It is the reliable apply step for this repo.

| What changed | What to run |
|---|---|
| Camera IDs, enabled cameras, or source URLs in `config/cameras.yaml` | Generate through the API, then recreate MediaMTX. |
| `CCTV_*`, `RELAY_CAMERA`, or `RELAY_HOST` | Restart FastAPI so it loads `.env`, generate, then recreate MediaMTX. |
| `RELAY_BIND_IP` or a published relay port | Recreate MediaMTX. Also restart FastAPI if the RTSP or browser HTTP port in the directory response changed. |
| MediaMTX image tag | Update the pin in `compose.yaml`, pull the image, and recreate the service. |
| `UVICORN_*` or `MEDIAMTX_ADMIN_TOKEN` | Restart FastAPI. See [FASTAPI.md](FASTAPI.md). |

## Docker commands for this service

Run these from the repo root. `mediamtx` scopes a command to the Compose
service where supported.

| Command | Effect |
|---|---|
| `docker compose up -d mediamtx` | Create and start the service in the background. Compose may reuse an existing container when the service definition is unchanged. |
| `docker compose up -d --force-recreate mediamtx` | Replace the container even when the service definition is unchanged. Use this to apply a newly generated file or changed settings. |
| `docker compose stop mediamtx` | Stop the process and disconnect readers. Keep the container. |
| `docker compose start mediamtx` | Start the existing stopped container with its existing Compose settings. |
| `docker compose restart mediamtx` | Stop and start the existing container. Use recreation to apply changed Compose settings or a replaced config file. |
| `docker compose down` | Stop and remove the Compose project's containers and managed network. The host config and inventory remain on disk. |
| `docker compose rm mediamtx` | Remove the stopped service container. Use `up` to create it again. |
| `docker compose pull mediamtx` | Download the image for the current pinned tag. It does not replace the running container or select a newer tag. |
| `docker compose run --rm --no-deps mediamtx --validate-conf /mediamtx.yml` | Run an isolated config validation as a temporary Compose container. |
| `docker compose config --quiet` | Check that Compose resolves the service definition. |
| `docker compose ps mediamtx` | Show the container status and published ports. |
| `docker compose port mediamtx 8554` | Show the address and port published for the container's RTSP listener. |
| `docker compose logs -f --tail=50 mediamtx` | Follow recent MediaMTX logs. Ctrl+C exits the log viewer. |

A bind error usually means the requested host IP and port are unavailable.
Adjust the matching `RELAY_*_PORT` and recreate. If RTSP returns a path
error, verify that the generated response lists that exact camera ID and
that you recreated MediaMTX afterward. `GET /cameras` shows what the API
selects from the inventory. It does not inspect what the container has
loaded or whether cameras are online.

[Docker Compose up](https://docs.docker.com/reference/cli/docker/compose/up/) ·
[Docker Compose commands](https://docs.docker.com/reference/cli/docker/compose/)
