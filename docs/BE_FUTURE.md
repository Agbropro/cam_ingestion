# Backend roadmap for camera administration

Keep YAML as the source of truth for now. Preserve the HTTP contract when moving to a database.

## Today

- `GET /cameras` lists enabled cameras selected by `RELAY_CAMERA`. It reads the inventory and reports no live stream status.
- `POST /auth/admin/session` exchanges `ADMIN_TOKEN` for a signed bearer token with a configurable expiration. The token works across Uvicorn workers using the same signing secret.
- `GET /cameras?mode=admin` uses the session to list all cameras, including disabled entries. `PATCH /cameras/{camera_id}` uses the same session to save an explicit `{ "enabled": false }` or `{ "enabled": true }` in YAML.
- `POST /mediamtx/config/apply` uses the session token, writes `data/mediamtx/mediamtx.yml`, and returns `applied: true` after MediaMTX confirms the settings it loaded. An empty selection is valid. If confirmation times out, the generated file remains saved.

## Build next

| Order | Proposed change | What it enables |
|---|---|---|
| 1 | Add admin-only camera creation and deletion. | `POST /cameras` assigns a unique `CAM-######` ID. `DELETE /cameras/{camera_id}` removes a retired camera. |
| 2 | Extend PATCH when the frontend needs editable names or source settings. | Let admins change metadata while preserving each camera ID. Never return resolved camera credentials. |
| 3 | Add server-side session revocation if required. | End sessions immediately at sign-out. Currently the frontend discards its token, and the server enforces its expiration. |

Check authorization and expiry on every admin request. Session verification must work across Uvicorn workers. Admin mode should map to a predefined backend operation, with credentials and storage access kept on the server. Return configuration fields the admin UI needs without exposing resolved camera URLs or passwords.

## Keep Save and Apply separate

**Save** persists the desired inventory. **Apply** reconciles the running MediaMTX service with it. If Apply fails after a save, keep the inventory change and let the admin retry. The frontend should report **Saved** or **Applied** based on the respective API response. A disabled camera disappearing from the viewer list does not prove its stream stopped.

Extend the inventory ports rather than writing YAML from the routes. The YAML adapter serializes changes across workers and replaces the file atomically. A future database adapter can implement the same application operations. See [MEDIAMTX.md](MEDIAMTX.md) for the relay configuration lifecycle.
