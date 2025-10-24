"""Data models for OAuth authentication."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class OAuthClient(BaseModel):
    """OAuth client representation."""
    client_id: str
    client_secret: str
    redirect_uri: str
    created_at: datetime


class AuthorizationCode(BaseModel):
    """Authorization code representation."""
    code: str
    client_id: str
    redirect_uri: str
    expires_at: datetime
    used: bool = False
    code_challenge: Optional[str] = None
    code_challenge_method: Optional[str] = None
    resource: Optional[str] = None
    scope: Optional[str] = None


class AccessToken(BaseModel):
    """Access token representation."""
    token: str
    client_id: str
    expires_at: datetime
    scope: str = "mcp:read mcp:write"


class ClientRegistrationRequest(BaseModel):
    """Request model for client registration."""
    redirect_uri: str


class ClientRegistrationResponse(BaseModel):
    """Response model for client registration."""
    client_id: str
    client_secret: str
    redirect_uri: str


class TokenRequest(BaseModel):
    """Request model for token exchange."""
    grant_type: str
    code: str
    client_id: str
    client_secret: str
    redirect_uri: str
    code_verifier: Optional[str] = None
    resource: Optional[str] = None


class TokenResponse(BaseModel):
    """Response model for token exchange."""
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    scope: str

