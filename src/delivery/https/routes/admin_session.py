from secrets import compare_digest
from time import time
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.delivery.https.models import AdminSessionResponse, ErrorResponse


ISSUER = "cam-ingestion"
# HTTPBearer extracts the token from an Authorization: Bearer <token> header.
# With auto_error=False, missing or unusable headers give us None so we can decide when to reject the request.
bearer = HTTPBearer(auto_error=False)
# FastAPI injects HTTPAuthorizationCredentials with .scheme and .credentials (the token text).
# sign_in and require_session check whether that token is actually valid.
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


class AdminSessionAuth:
    """Exchange the admin credential for a signed, expiring browser session."""

    def __init__(self, admin_token: str, signing_key: str, ttl_seconds: int) -> None:
        self.admin_token = admin_token.encode()
        self.signing_key = signing_key.encode()
        self.ttl_seconds = ttl_seconds

    def _check_configured(self) -> None:
        """Require a separate signing key and admin credential before serving admin requests."""
        if (
            not self.admin_token
            or len(self.signing_key) < 32
            or compare_digest(self.admin_token, self.signing_key)
        ):
            raise HTTPException(503, "Admin sessions are not configured")

    def sign_in(self, credentials: BearerCredentials) -> AdminSessionResponse:
        """Validate the long-lived admin credential and return a short-lived bearer token."""
        self._check_configured()
        if credentials is None or not compare_digest(credentials.credentials.encode(), self.admin_token):
            raise HTTPException(401, "Invalid admin credential", headers={"WWW-Authenticate": "Bearer"})

        issued_at = int(time())
        token = jwt.encode(
            {"iss": ISSUER, "sub": "admin", "iat": issued_at, "exp": issued_at + self.ttl_seconds},
            self.signing_key,
            algorithm="HS256",
        )
        return AdminSessionResponse(access_token=token, expires_in=self.ttl_seconds)

    def require_session(self, credentials: BearerCredentials) -> None:
        """Verify the signature, identity, and expiration of an admin session."""
        self._check_configured()
        if credentials is not None:
            try:
                jwt.decode(
                    credentials.credentials,
                    self.signing_key,
                    algorithms=["HS256"],
                    issuer=ISSUER,
                    subject="admin",
                    options={"require": ["iss", "sub", "iat", "exp"]},
                )
                return
            except jwt.InvalidTokenError:
                pass
        raise HTTPException(401, "Invalid or expired admin session", headers={"WWW-Authenticate": "Bearer"})


def create_admin_session_router(auth: AdminSessionAuth) -> APIRouter:
    """Expose the admin sign-in endpoint."""
    router = APIRouter(prefix="/auth/admin", tags=["Admin session"])

    @router.post(
        "/session", response_model=AdminSessionResponse,
        responses={401: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    )
    def create_session(response: Response, credentials: BearerCredentials) -> AdminSessionResponse:
        """Return a session token and prevent caches from storing it."""
        response.headers["Cache-Control"] = "no-store"
        return auth.sign_in(credentials)

    return router
