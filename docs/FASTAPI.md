# FastAPI and Uvicorn

Run commands from the repository root in your Python environment.

```bash
python3 -m pip install -r requirements.txt
python3 -m uvicorn src.main:create_api --factory --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI, `/redoc` for ReDoc, or
`/openapi.json` for the OpenAPI schema. The application routes are
`GET /cameras` and `GET /cameras/{camera_id}`.

| Term | Meaning |
|---|---|
| `python3 -m uvicorn` | Run the Uvicorn module with the current Python interpreter. Uvicorn serves HTTP and forwards requests to the app. |
| `src.main:create_api` | Python import target. `src.main` is the module and `create_api` is the callable inside it. |
| `--factory` | Call the zero-argument function to build the ASGI app. The function loads `.env`, wires the camera inventory service, and returns a FastAPI instance. |
| ASGI | The interface Uvicorn uses to call the Python web app. |
| Worker | A separate process serving the same app. Each worker loads its own application instance. |
| Reload | Restart the dev server’s app process when source files change. Use separately from workers. |

Set the launcher configuration in `.env`:

```dotenv
UVICORN_APP=src.main:create_api
UVICORN_HOST=127.0.0.1
UVICORN_PORT=8000
UVICORN_WORKERS=1
```

Then run `python3 -m src.main`. The launcher loads `.env` first and passes
these settings into Uvicorn with factory mode enabled. Use an import target
that returns an ASGI app. Startup always serves the API. To generate and
apply MediaMTX config, first exchange `ADMIN_TOKEN` for a session
with `POST /auth/admin/session`. Then send the returned `access_token`
as a bearer token to `POST /mediamtx/config/apply`. A successful response
includes `applied: true` and the loaded camera IDs. A `503` that says the
config was saved means the file is ready but the running relay could not
confirm it.
Set `CORS_ORIGINS` to the frontend's exact origins if it calls the API
from a different host or port. Direct
Uvicorn commands still work and do not
use the Python launcher's `.env` settings for Uvicorn itself. The API bind port
is separate from MediaMTX RTSP, WebRTC HTTP, and WebRTC UDP ports.

## Commands

```bash
# Development on a different local port
python3 -m uvicorn src.main:create_api --factory --reload --port 8001

# Two API worker processes, no reload
python3 -m uvicorn src.main:create_api --factory --workers 2 --port 8001

# Listen on the relay host's LAN interface
python3 -m uvicorn src.main:create_api --factory --host 192.168.98.6 --port 8001

# Inspect your installed version and supported flags
python3 -m uvicorn --version
python3 -m uvicorn --help
```

Use one worker unless you have measured a need for more. Additional API
workers do not create extra camera readers. `--reload` and `--workers`
are mutually exclusive.

## Configuration sources

- Uvicorn reads exported environment variables such as `UVICORN_HOST` and
  `UVICORN_PORT`. Explicit CLI options take precedence. It also accepts
  `WEB_CONCURRENCY` as the worker count default.
- The app factory reads the repository's `.env` for `RELAY_CAMERA`,
  `RELAY_HOST`, `RELAY_RTSP_PORT`, and `RELAY_WEBRTC_HTTP_PORT`.
  Exported values take precedence over the file.
- `--env-file PATH` loads application environment values. It does not
  configure Uvicorn's own `UVICORN_*` options for that invocation.
- `0.0.0.0` is a bind address for all IPv4 interfaces. Use the server's
  reachable IP or hostname when opening the API.

## Uvicorn CLI flags

This list covers `uvicorn --help` for **0.56.0**. Check your installed
version before using newer flags or optional protocol backends.

| Flag | Purpose |
|---|---|
| `APP` | Import target in `module:attribute` format. |
| `--factory` | Treat `APP` as a function that returns an ASGI app. |
| `--app-dir PATH` | Add a directory to the app import path. Defaults to the working directory. |
| `--env-file PATH` | Load an application environment file. |
| `--host HOST` | Listen on an address. Default `127.0.0.1`. |
| `--port PORT` | Listen on a TCP port. Default `8000`; `0` picks an available port. |
| `--uds PATH` | Listen on a Unix domain socket. |
| `--fd N` | Listen on an inherited socket file descriptor. |
| `--reload` | Enable automatic app restarts on source changes. |
| `--reload-dir PATH` | Directory to watch. Repeat for multiple directories. |
| `--reload-include GLOB`, `--reload-exclude GLOB` | Include or exclude watched paths. Require `watchfiles`. |
| `--reload-delay SECONDS` | Delay between reload checks. Default `0.25`. |
| `--workers N` | Worker processes. Defaults to `WEB_CONCURRENCY` or `1`. |
| `--loop BACKEND` | Event loop implementation. Options in this version include `auto`, `asyncio`, `uvloop`, and `zuvloop`. |
| `--http BACKEND` | HTTP protocol implementation. Options include `auto`, `h11`, `httptools`, and `zttp`. |
| `--http2` | Enable HTTP/2 with the `zttp` backend. |
| `--ws BACKEND` | Select the WebSocket implementation. Run `--help` for available backends. |
| `--ws-max-size BYTES`, `--ws-max-queue N` | Limit WebSocket message size and receive queue where supported by the backend. |
| `--ws-ping-interval SECONDS`, `--ws-ping-timeout SECONDS` | Control WebSocket keepalive timing where supported. |
| `--ws-per-message-deflate BOOLEAN` | Control WebSocket message compression where supported. |
| `--lifespan MODE` | Control startup and shutdown event handling with `auto`, `on`, or `off`. |
| `--interface MODE` | Choose `auto`, `asgi3`, `asgi2`, or `wsgi`. Leave at `auto` for this app. |
| `--h11-max-incomplete-event-size BYTES` | Limit the h11 buffer for incomplete HTTP events. |
| `--reset-contextvars` | Run each request in a fresh context and hide context set during lifespan. |
| `--log-config PATH` | Load logging configuration from INI, JSON, or YAML. |
| `--log-level LEVEL` | Set verbosity from `critical` to `trace`. Default `info`. |
| `--access-log`, `--no-access-log` | Enable or disable per-request access logs. |
| `--use-colors`, `--no-use-colors` | Enable or disable colored logs. |
| `--proxy-headers`, `--no-proxy-headers` | Enable or disable interpretation of forwarded scheme and client address. |
| `--forwarded-allow-ips LIST` | Restrict which proxies can supply forwarded headers. |
| `--root-path PATH` | Set the ASGI mount prefix when serving behind a proxy under a subpath. |
| `--server-header`, `--no-server-header` | Enable or disable the default HTTP Server header. |
| `--date-header`, `--no-date-header` | Enable or disable the default HTTP Date header. |
| `--header 'Name:Value'` | Add a default response header. Repeat for multiple headers. |
| `--limit-concurrency N` | Return HTTP 503 when the connection or task limit is reached. |
| `--backlog N` | Set the OS queue for pending connections. |
| `--limit-max-requests N` | Stop a process after it has served this many requests. |
| `--limit-max-requests-jitter N` | Stagger worker restarts by varying the request limit. |
| `--limit-connection-max-age SECONDS` | Limit the age of persistent HTTP connections. |
| `--timeout-keep-alive SECONDS` | Close an idle HTTP keepalive connection after this long. Default `5`. |
| `--timeout-graceful-shutdown SECONDS` | Limit the wait for active work during shutdown. |
| `--timeout-worker-healthcheck SECONDS` | Limit how long the supervisor waits for a worker health response. Default `5`. |
| `--ssl-keyfile PATH`, `--ssl-certfile PATH` | Load the TLS private key and certificate for HTTPS. |
| `--ssl-keyfile-password TEXT` | Unlock an encrypted TLS private key. |
| `--ssl-version N`, `--ssl-cert-reqs N` | Set the Python SSL protocol and client certificate policy. |
| `--ssl-ca-certs PATH`, `--ssl-ciphers TEXT` | Configure trusted CA certificates and cipher suites. |
| `--version`, `--help` | Show the version or the installed command reference. |

Search terms: **Uvicorn application factory**, **Uvicorn workers vs reload**,
**ASGI lifespan**, **Uvicorn reverse proxy root path**, and **FastAPI OpenAPI**.

References: [Uvicorn settings](https://uvicorn.dev/settings/) and
[FastAPI app deployment](https://fastapi.tiangolo.com/deployment/).
