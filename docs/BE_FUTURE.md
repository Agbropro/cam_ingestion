# Backend roadmap for camera administration

The viewer can ship against the existing `GET /cameras` and `GET /cameras/{camera_id}`. This roadmap covers backend work for the admin frontend. Keep YAML as the source of truth for now and preserve the HTTP contract when moving to a database.

## Today

- `GET /cameras` lists enabled cameras selected by `RELAY_CAMERA`. It reads the inventory and reports no live stream status.
- `POST /mediamtx/config/apply` currently accepts `MEDIAMTX_ADMIN_TOKEN`. It writes `data/mediamtx/mediamtx.yml` and returns `applied: true` only after the MediaMTX Control API confirms the generated settings are loaded. If confirmation times out, the new file remains saved.
- Editing `config/cameras.yaml` changes what the viewer API lists. Apply is a separate operation that updates the running relay.

## Build next

| Order | Proposed change | What it enables |
|---|---|---|
| 1 | Add admin sign-in and sign-out, for example `POST /auth/admin/session` and `DELETE /auth/admin/session`. | The backend verifies the admin credential and issues a short-lived session. Configure its lifetime with a proposed `ADMIN_SESSION_TTL_SECONDS` setting in `.env`. |
| 2 | Add admin-only `GET /cameras?scope=inventory`. | List the full inventory, including disabled cameras, with `enabled`. Keep the default `/cameras` response for viewers. |
| 3 | Add admin-only `POST /cameras`, `PATCH /cameras/{camera_id}`, and `DELETE /cameras/{camera_id}`. | Create, edit, enable, disable, and retire cameras in YAML. Add assigns a unique `CAM-######` ID. Edits preserve the ID and use explicit values like `{ "enabled": false }`. |
| 4 | Accept the admin session on `POST /mediamtx/config/apply` and support an empty selection. | Let an admin apply saved changes, including disabling or deleting the last camera. The current generator rejects zero enabled cameras. |

Check authorization and expiry on every admin request. Session verification must work across Uvicorn workers. The inventory scope should map to a predefined backend operation, with credentials and storage access kept on the server. Return configuration fields the admin UI needs without exposing resolved camera URLs or passwords.

## Keep Save and Apply separate

**Save** persists the desired inventory. **Apply** reconciles the running MediaMTX service with it. If Apply fails after a save, keep the inventory change and let the admin retry. The frontend should report **Saved** or **Applied** based on the respective API response. A disabled camera disappearing from the viewer list does not prove its stream stopped.

Add an inventory write port alongside the existing read port. The YAML adapter should validate camera IDs and keys, serialize competing writes across workers, and replace the file atomically. Keep the selection and ID rules in the service layer so a future database adapter can use the same rules and API. See [MEDIAMTX.md](MEDIAMTX.md) for the relay configuration lifecycle.
