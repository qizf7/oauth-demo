"""OAuth implementation using FastAPI security components."""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import APIRouter, HTTPException, Query, status, Depends
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt

from models import (
    OAuthClient,
    AuthorizationCode,
    AccessToken,
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    TokenRequest,
    TokenResponse,
)

# Configuration
SECRET_KEY = "your-secret-key-change-in-production"  # In production, use environment variable
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# In-memory storage
oauth_clients: Dict[str, OAuthClient] = {}
authorization_codes: Dict[str, AuthorizationCode] = {}
access_tokens: Dict[str, AccessToken] = {}

# OAuth2 scheme for token validation
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="oauth/token")

router = APIRouter(prefix="/oauth", tags=["oauth"])

# Well-known endpoints router (no prefix)
well_known_router = APIRouter(tags=["well-known"])


@well_known_router.get("/.well-known/oauth-protected-resource")
async def get_protected_resource_metadata():
    """
    OAuth 2.0 Protected Resource Metadata endpoint (RFC9728).
    
    This endpoint allows MCP clients to discover authorization servers
    and other metadata about the protected resource.
    """
    return {
        "resource": "http://localhost:8000/mcp",
        "authorization_servers": ["http://localhost:8000/oauth"],
        "scopes_supported": ["mcp:read", "mcp:write"]
    }


@well_known_router.get("/.well-known/oauth-authorization-server")
async def get_authorization_server_metadata():
    """
    OAuth 2.0 Authorization Server Metadata endpoint (RFC8414).
    
    This endpoint provides metadata about the authorization server
    including supported features and endpoints.
    """
    return {
        "issuer": "http://localhost:8000/oauth",
        "authorization_endpoint": "http://localhost:8000/oauth/authorize",
        "token_endpoint": "http://localhost:8000/oauth/token",
        "registration_endpoint": "http://localhost:8000/oauth/register",
        "scopes_supported": ["mcp:read", "mcp:write"],
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code"],
        "code_challenge_methods_supported": ["S256"]  # PKCE support
    }


@well_known_router.get("/.well-known/openid-configuration")
async def get_openid_configuration():
    """
    OpenID Connect Discovery endpoint.
    
    Required by ChatGPT for OAuth 2.1 integration. Must include:
    - authorization_endpoint
    - token_endpoint
    - jwks_uri
    - registration_endpoint
    """
    return {
        "issuer": "http://localhost:8000/oauth",
        "authorization_endpoint": "http://localhost:8000/oauth/authorize",
        "token_endpoint": "http://localhost:8000/oauth/token",
        "registration_endpoint": "http://localhost:8000/oauth/register",
        "jwks_uri": "http://localhost:8000/.well-known/jwks.json",
        "scopes_supported": ["mcp:read", "mcp:write"],
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code"],
        "code_challenge_methods_supported": ["S256"]
    }


@well_known_router.get("/.well-known/jwks.json")
async def get_jwks():
    """
    JSON Web Key Set (JWKS) endpoint.
    
    Required by ChatGPT for token verification. In production, this should
    contain the public keys for verifying JWT tokens.
    """
    # For demo purposes, we'll return a simple JWKS
    # In production, you should generate proper RSA keys
    return {
        "keys": [
            {
                "kty": "oct",
                "kid": "demo-key",
                "use": "sig",
                "alg": "HS256",
                "k": "your-secret-key-change-in-production"  # Base64 encoded
            }
        ]
    }


@router.get("/userinfo")
async def get_userinfo(token: str = Depends(oauth2_scheme)):
    """
    OpenID Connect UserInfo endpoint.
    
    Returns information about the authenticated user.
    """
    # Verify token and extract user info
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return {
        "sub": payload.get("sub", "unknown"),
        "client_id": payload.get("client_id"),
        "scope": payload.get("scope", "mcp:read mcp:write")
    }


def hash_secret(secret: str) -> str:
    """Simple hash function for demo purposes."""
    return hashlib.sha256(secret.encode()).hexdigest()


def generate_client_id() -> str:
    """Generate a unique client ID."""
    return f"client_{secrets.token_urlsafe(16)}"


def generate_client_secret() -> str:
    """Generate a secure client secret."""
    return secrets.token_urlsafe(32)


def generate_authorization_code() -> str:
    """Generate a secure authorization code."""
    return secrets.token_urlsafe(32)


def generate_code_challenge(code_verifier: str) -> str:
    """Generate PKCE code challenge from code verifier."""
    import base64
    import hashlib
    
    # Create SHA256 hash of the code verifier
    digest = hashlib.sha256(code_verifier.encode('utf-8')).digest()
    # Base64url encode the hash
    challenge = base64.urlsafe_b64encode(digest).decode('utf-8').rstrip('=')
    return challenge


def verify_code_challenge(code_verifier: str, code_challenge: str) -> bool:
    """Verify PKCE code challenge."""
    expected_challenge = generate_code_challenge(code_verifier)
    return expected_challenge == code_challenge


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    """Verify and decode a JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def generate_access_token() -> str:
    """Generate a secure access token (legacy method for backward compatibility)."""
    return secrets.token_urlsafe(32)


@router.post("/register", response_model=ClientRegistrationResponse)
async def register_client(request: ClientRegistrationRequest):
    """
    Register a new OAuth client.
    
    This endpoint allows applications to register and obtain client credentials for OAuth2 authentication.
    
    **Example Request:**
    ```json
    {
        "redirect_uri": "http://localhost:3000/callback"
    }
    ```
    
    **Example Response:**
    ```json
    {
        "client_id": "client_xxxxx",
        "client_secret": "secret_xxxxx",
        "redirect_uri": "http://localhost:3000/callback"
    }
    ```
    
    **Security Note:** Store the client_secret securely as it's only returned once.
    """
    client_id = generate_client_id()
    client_secret = generate_client_secret()
    
    client = OAuthClient(
        client_id=client_id,
        client_secret=hash_secret(client_secret),
        redirect_uri=request.redirect_uri,
        created_at=datetime.now(),
    )
    
    oauth_clients[client_id] = client
    
    return ClientRegistrationResponse(
        client_id=client_id,
        client_secret=client_secret,  # Return unhashed secret only once
        redirect_uri=request.redirect_uri,
    )


@router.get("/authorize")
async def authorize(
    client_id: str = Query(..., description="Client ID obtained from registration"),
    redirect_uri: str = Query(..., description="Redirect URI registered with the client"),
    response_type: str = Query(..., description="Must be 'code' for authorization code flow"),
    state: Optional[str] = Query(None, description="Optional state parameter for CSRF protection"),
    code_challenge: Optional[str] = Query(None, description="PKCE code challenge (S256)"),
    code_challenge_method: Optional[str] = Query(None, description="PKCE code challenge method (S256)"),
    resource: Optional[str] = Query(None, description="Resource parameter (RFC 8707) - must be https://localhost:8000/mcp"),
    scope: Optional[str] = Query("mcp:read mcp:write", description="Requested scopes"),
):
    """
    OAuth2 Authorization Endpoint.
    
    This endpoint initiates the OAuth2 authorization code flow. In a real application, 
    this would show a user consent screen. For this demo, we auto-approve and redirect 
    with an authorization code.
    
    **Parameters:**
    - `client_id`: The client identifier obtained from registration
    - `redirect_uri`: Must match the URI registered with the client
    - `response_type`: Must be "code" for authorization code flow
    - `state`: Optional parameter for CSRF protection
    - `code_challenge`: PKCE code challenge (recommended for security)
    - `code_challenge_method`: Must be "S256" for SHA256
    - `resource`: Resource identifier (RFC 8707) - must be "https://localhost:8000/mcp"
    - `scope`: Requested permissions (default: "mcp:read mcp:write")
    
    **Example URL:**
    ```
    https://localhost:8000/oauth/authorize?client_id=client_xxxxx&redirect_uri=http://localhost:3000/callback&response_type=code&state=random_state&code_challenge=challenge&code_challenge_method=S256&resource=https://localhost:8000/mcp
    ```
    
    **Response:** Redirects to the redirect_uri with authorization code:
    ```
    http://localhost:3000/callback?code=AUTHORIZATION_CODE&state=random_state
    """
    # Validate response_type
    if response_type != "code":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported response_type. Must be 'code'",
        )
    
    # Validate client
    client = oauth_clients.get(client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid client_id",
        )
    
    # Validate redirect_uri
    if client.redirect_uri != redirect_uri:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid redirect_uri",
        )
    
    # Validate PKCE parameters if provided
    if code_challenge and code_challenge_method != "S256":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported code challenge method. Only S256 is supported.",
        )
    
    # Validate resource parameter (RFC 8707)
    if resource and resource != "http://localhost:8000/mcp":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid resource parameter. Must be http://localhost:8000/mcp",
        )
    
    # Generate authorization code
    code = generate_authorization_code()
    auth_code = AuthorizationCode(
        code=code,
        client_id=client_id,
        redirect_uri=redirect_uri,
        expires_at=datetime.now() + timedelta(minutes=10),
    )
    authorization_codes[code] = auth_code
    
    # Store PKCE parameters if provided
    if code_challenge:
        auth_code.code_challenge = code_challenge
        auth_code.code_challenge_method = code_challenge_method or "S256"
    
    # Build redirect URL
    redirect_url = f"{redirect_uri}?code={code}"
    if state:
        redirect_url += f"&state={state}"
    
    return RedirectResponse(url=redirect_url)


@router.post("/token", response_model=TokenResponse)
async def token(request: TokenRequest):
    """
    OAuth token endpoint.
    
    Exchange an authorization code for an access token.
    """
    # Validate grant_type
    if request.grant_type != "authorization_code":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported grant_type. Must be 'authorization_code'",
        )
    
    # Validate client credentials
    client = oauth_clients.get(request.client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid client credentials",
        )
    
    if client.client_secret != hash_secret(request.client_secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid client credentials",
        )
    
    # Validate authorization code
    auth_code = authorization_codes.get(request.code)
    if not auth_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid authorization code",
        )
    
    # Check if code is expired
    if datetime.now() > auth_code.expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code expired",
        )
    
    # Check if code was already used
    if auth_code.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code already used",
        )
    
    # Validate code belongs to client
    if auth_code.client_id != request.client_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code does not belong to this client",
        )
    
    # Validate redirect_uri
    if auth_code.redirect_uri != request.redirect_uri:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid redirect_uri",
        )
    
    # Validate PKCE if the authorization request included PKCE
    if auth_code.code_challenge:
        if not request.code_verifier:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="code_verifier is required for PKCE",
            )
        
        if not verify_code_challenge(request.code_verifier, auth_code.code_challenge):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid code_verifier",
            )
    
    # Validate resource parameter (RFC 8707)
    if request.resource and request.resource != "http://localhost:8000/mcp":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid resource parameter. Must be http://localhost:8000/mcp",
        )
    
    # Mark code as used
    auth_code.used = True
    
    # Generate JWT access token
    token_data = {
        "client_id": request.client_id,
        "scope": "mcp:read mcp:write",
        "sub": request.client_id,  # Subject (client ID)
    }
    expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    token_value = create_access_token(data=token_data, expires_delta=expires_delta)
    
    # Also store in our legacy system for backward compatibility
    access_token = AccessToken(
        token=token_value,
        client_id=request.client_id,
        expires_at=datetime.now() + expires_delta,
    )
    access_tokens[token_value] = access_token
    
    return TokenResponse(
        access_token=token_value,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # Convert to seconds
        scope=access_token.scope,
    )


@router.post("/token-password", response_model=TokenResponse)
async def token_password_flow(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    OAuth2 password flow endpoint using FastAPI's OAuth2PasswordRequestForm.
    
    This is a simpler flow where the client provides username/password directly.
    For demo purposes, we'll accept any username/password combination.
    """
    # In a real application, you would validate the username/password against a database
    # For this demo, we'll accept any credentials
    if not form_data.username or not form_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create JWT token
    token_data = {
        "username": form_data.username,
        "scope": "mcp:read mcp:write",
        "sub": form_data.username,
    }
    expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data=token_data, expires_delta=expires_delta)
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        scope="mcp:read mcp:write",
    )


async def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Dependency to get the current user from the JWT token.
    
    This can be used to protect endpoints that require authentication.
    Implements MCP specification requirements for WWW-Authenticate headers.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={
            "WWW-Authenticate": 'Bearer realm="MCP Server", authorization_servers="http://localhost:8000/oauth", resource="http://localhost:8000/mcp"'
        },
    )
    
    # First try JWT validation
    payload = verify_token(token)
    if payload is None:
        raise credentials_exception
    
    # Extract user information from token
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception
    
    return {"username": username, "client_id": payload.get("client_id")}


def validate_token(token: str) -> Optional[AccessToken]:
    """
    Validate an access token (legacy method for backward compatibility).
    
    Returns the AccessToken if valid, None otherwise.
    """
    # First try JWT validation
    payload = verify_token(token)
    if payload:
        # Create a mock AccessToken for backward compatibility
        return AccessToken(
            token=token,
            client_id=payload.get("client_id", payload.get("sub", "unknown")),
            expires_at=datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        )
    
    # Fallback to legacy validation
    access_token = access_tokens.get(token)
    if not access_token:
        return None
    
    # Check if token is expired
    if datetime.now() > access_token.expires_at:
        return None
    
    return access_token
