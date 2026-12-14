# Camera viewer frontend handoff

Build an independent frontend for viewing CCTV cameras. Start with a camera list and one live player. Admin controls are a later phase tracked in [BE_FUTURE.md](BE_FUTURE.md).

## Use the existing backend

- Set a configurable API base URL. The current LAN setup uses `http://192.168.98.6:2500`. Swagger is at `/docs`.
- `GET /cameras` returns `{ "cameras": [ ... ] }`. It lists enabled cameras selected by `RELAY_CAMERA`.
- `GET /cameras/{camera_id}` returns one camera by `id`, or `404` if it is outside that list.
- If the frontend calls FastAPI across origins, add the exact frontend origin to the backend’s `CORS_ORIGINS` and restart FastAPI. The example env allows `http://localhost:5173` and `http://127.0.0.1:5173`.

A camera response looks like this:

```json
{
  "id": "CAM-822803",
  "cam_key": "cam-papandayan",
  "name": "Ruang Papandayan",
  "rtsp_url": "rtsp://192.168.98.6:8565/CAM-822803",
  "stream_url": "http://192.168.98.6:8875/CAM-822803/"
}
```

## Build the viewer first

1. Fetch the list and display camera names. Use `id` as the stable key. Show loading, empty, and API error states.
2. When a user picks a camera, embed its `stream_url` in one iframe. Replace the iframe when the selection changes so the old viewer disconnects. `rtsp_url` is for RTSP clients such as inference.
3. Check the list and playback from the actual frontend origin. The browser must be able to reach both FastAPI and the MediaMTX WebRTC endpoint. A camera being listed tells you it is configured in the inventory. Verify playback separately.

Use the URL returned by the backend as-is. For this phase, the viewer needs no admin credentials. Keep `MEDIAMTX_ADMIN_TOKEN`, Control API credentials, and upstream camera credentials out of the frontend build. Admin login, inventory editing, and an Apply button belong to the later phase.

If the player is served through an HTTPS proxy, set `RELAY_WEBRTC_BASE_URL` on the backend so `stream_url` includes the public scheme, host, and any path prefix. The frontend still uses the returned `stream_url` directly.

