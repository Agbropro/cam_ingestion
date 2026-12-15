# Camera viewer frontend handoff

The independent frontend uses this backend for CCTV viewing and admin camera controls. Future inventory features are tracked in [BE_FUTURE.md](BE_FUTURE.md).

## Use the existing backend

- Set a configurable API base URL. The current LAN setup uses `http://192.168.98.6:2500`. Swagger is at `/docs`.
- `GET /cameras` (or `GET /cameras?mode=list`) returns `{ "cameras": [ ... ] }`. It lists enabled cameras selected by `RELAY_CAMERA`.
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

Use the URL returned by the backend as-is. The viewer needs no admin credentials. Keep deployment credentials out of the frontend build.

If the player is served through an HTTPS proxy, set `RELAY_WEBRTC_BASE_URL` on the backend so `stream_url` includes the public scheme, host, and any path prefix. The frontend still uses the returned `stream_url` directly.

## Admin camera controls

1. Prompt for the admin credential. Send `POST /auth/admin/session` with `Authorization: Bearer <admin credential>` and no body. The response is `{ "access_token": "...", "token_type": "bearer", "expires_in": 900 }`, with the actual lifetime set by the backend. Keep the returned token in memory and prompt for sign-in after `401`.
2. Send the session token as `Authorization: Bearer <access_token>` on admin requests. `GET /cameras?mode=admin` returns `{ "cameras": [...] }` with `id`, `cam_key`, `name`, and `enabled` for each camera, including disabled entries.
3. `PATCH /cameras/{camera_id}` accepts `{ "enabled": false }` or `{ "enabled": true }` and returns the updated entry. Show **Saved** at this point.
4. `POST /mediamtx/config/apply` uses the same session token. Show **Applied** after `applied: true`. A `503` can mean the config was saved but MediaMTX did not confirm it. Let the admin retry Apply.

Sign-out in the frontend discards the session token. This version does not revoke issued tokens before they expire. Use HTTPS for admin traffic outside local development.

