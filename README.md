# OAuth2 MCP Demo

A demonstration of OAuth2 authentication for MCP (Model Context Protocol) services using FastAPI and FastMCP.

## Features

- **ChatGPT Integration Ready**: Full compliance with [OpenAI Apps SDK authentication requirements](https://developers.openai.com/apps-sdk/build/auth/#custom-auth-with-oauth-21)
- **MCP-Compliant OAuth2 Implementation**: Full compliance with [MCP Authorization specification](https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization)
- **FastAPI + FastMCP Integration**: MCP protocol mounted on FastAPI, serving on the same port
- **Protected MCP Tools**: Math calculation tools (add, subtract, multiply, divide, power) requiring OAuth authentication
- **OAuth 2.0 Standards Compliance**: 
  - Protected Resource Metadata (RFC9728)
  - Authorization Server Metadata (RFC8414)
  - OpenID Connect Discovery (OpenID Connect)
  - Resource Indicators (RFC 8707)
  - PKCE (Proof Key for Code Exchange) support
- **Multiple OAuth Flows**: Authorization Code flow and Password flow
- **JWT Token Support**: Secure JWT-based access tokens with FastMCP integration
- **In-Memory Storage**: Simple demonstration using in-memory storage for clients, codes, and tokens

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   FastAPI Server                    │
│                    (Port 8000)                      │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌──────────────────┐      ┌──────────────────┐   │
│  │  OAuth Endpoints │      │   MCP Endpoint   │   │
│  │                  │      │                  │   │
│  │  /oauth/register │      │  /mcp (SSE)      │   │
│  │  /oauth/authorize│      │                  │   │
│  │  /oauth/token    │      │  Math Tools:     │   │
│  │                  │      │  - add           │   │
│  └──────────────────┘      │  - subtract      │   │
│                            │  - multiply      │   │
│                            │  - divide        │   │
│                            │  - power         │   │
│                            └──────────────────┘   │
└─────────────────────────────────────────────────────┘
```

## Setup

### Prerequisites

- Python 3.10 or higher
- `uv` package manager ([Install uv](https://github.com/astral-sh/uv))

### Installation

1. Create a virtual environment using uv:

```bash
uv venv
```

2. Activate the virtual environment:

```bash
# On macOS/Linux
source .venv/bin/activate

# On Windows
.venv\Scripts\activate
```

3. Install dependencies:

```bash
uv pip install -e .
```

## Running the Server

Start the server:

```bash
python main.py
```

The server will run on `http://localhost:8000`

- API Documentation: `http://localhost:8000/docs`
- Root endpoint: `http://localhost:8000/`

## ChatGPT Integration

This implementation is fully compatible with ChatGPT's OAuth 2.1 requirements as specified in the [OpenAI Apps SDK documentation](https://developers.openai.com/apps-sdk/build/auth/#custom-auth-with-oauth-21).

### Required Endpoints for ChatGPT
- ✅ `/.well-known/oauth-protected-resource` - Resource metadata discovery
- ✅ `/.well-known/openid-configuration` - OpenID Connect discovery
- ✅ `/.well-known/jwks.json` - JSON Web Key Set for token verification
- ✅ `/oauth/register` - Dynamic client registration
- ✅ `/oauth/authorize` - Authorization endpoint with PKCE support
- ✅ `/oauth/token` - Token exchange endpoint
- ✅ `/oauth/userinfo` - User information endpoint

### FastMCP Integration
The implementation uses FastMCP's built-in authentication system:
- **TokenVerifier**: Custom token verification for ChatGPT
- **AuthSettings**: Proper issuer and resource server configuration
- **Automatic Authentication**: FastMCP handles token validation automatically

## MCP Compliance Features

This implementation follows the [MCP Authorization specification](https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization) and includes:

### Well-Known Endpoints
- **Protected Resource Metadata**: `/.well-known/oauth-protected-resource` (RFC9728)
- **Authorization Server Metadata**: `/.well-known/oauth-authorization-server` (RFC8414)

### Security Features
- **PKCE Support**: Proof Key for Code Exchange for enhanced security
- **Resource Indicators**: RFC 8707 compliance for token audience binding
- **JWT Tokens**: Secure, stateless access tokens
- **Proper WWW-Authenticate Headers**: MCP-compliant error responses

### OAuth Flows Supported
1. **Authorization Code Flow** (with PKCE support)
2. **Password Flow** (simplified for demo purposes)

## OAuth2 Flow

### Step 1: Register a Client

Register your application to get OAuth credentials:

```bash
curl -X POST http://localhost:8000/oauth/register \
  -H "Content-Type: application/json" \
  -d '{"redirect_uri": "http://localhost:3000/callback"}'
```

Response:
```json
{
  "client_id": "client_xxxxx",
  "client_secret": "secret_xxxxx",
  "redirect_uri": "http://localhost:3000/callback"
}
```

**Save these credentials!** You'll need them for the next steps.

### Step 2: Get Authorization Code

Direct the user to the authorization endpoint (in a real app, this would be a browser redirect):

```
http://localhost:8000/oauth/authorize?client_id=YOUR_CLIENT_ID&redirect_uri=http://localhost:3000/callback&response_type=code
```

This will redirect to your `redirect_uri` with a code:
```
http://localhost:3000/callback?code=AUTHORIZATION_CODE
```

### Step 3: Exchange Code for Access Token

Exchange the authorization code for an access token:

```bash
curl -X POST http://localhost:8000/oauth/token \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "authorization_code",
    "code": "AUTHORIZATION_CODE",
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "redirect_uri": "http://localhost:3000/callback"
  }'
```

Response:
```json
{
  "access_token": "token_xxxxx",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "mcp:read mcp:write"
}
```

### Step 4: Use MCP Tools

Now you can use the access token to call MCP tools. The MCP protocol uses Server-Sent Events (SSE).

Example using the MCP client or by including the Authorization header in your MCP requests:

```
Authorization: Bearer YOUR_ACCESS_TOKEN
```

All math tools require authentication:
- `add(a, b)` - Add two numbers
- `subtract(a, b)` - Subtract b from a
- `multiply(a, b)` - Multiply two numbers
- `divide(a, b)` - Divide a by b
- `power(base, exponent)` - Raise base to the power of exponent

## Alternative: Password Flow (Simplified)

For testing purposes, you can also use the OAuth2 password flow:

```bash
curl -X POST http://localhost:8000/oauth/token-password \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=testuser&password=testpass"
```

This returns an access token directly without the authorization code flow.

## Security Notes

This is a **demonstration** and includes several simplifications:

- Uses in-memory storage (data is lost on restart)
- Simple hashing for client secrets (use proper hashing in production)
- No user authentication/consent screen (auto-approves)
- No refresh tokens
- No scope validation beyond basic checks

**Do not use this code in production without proper security enhancements!**

## Token Expiration

- Authorization codes expire after **10 minutes**
- Access tokens expire after **1 hour**

## Project Structure

```
oauth2-demo/
├── main.py           # FastAPI application with MCP mounted
├── oauth.py          # OAuth2 implementation
├── mcp_tools.py      # MCP tools with authentication
├── models.py         # Data models (Pydantic)
├── pyproject.toml    # Project configuration
└── README.md         # This file
```

## Testing with curl

### Complete Flow Example

```bash
# 1. Register client
RESPONSE=$(curl -s -X POST http://localhost:8000/oauth/register \
  -H "Content-Type: application/json" \
  -d '{"redirect_uri": "http://localhost:3000/callback"}')

CLIENT_ID=$(echo $RESPONSE | jq -r '.client_id')
CLIENT_SECRET=$(echo $RESPONSE | jq -r '.client_secret')

echo "Client ID: $CLIENT_ID"
echo "Client Secret: $CLIENT_SECRET"

# 2. Get authorization code (this will redirect, so we capture the Location header)
AUTH_URL="http://localhost:8000/oauth/authorize?client_id=$CLIENT_ID&redirect_uri=http://localhost:3000/callback&response_type=code"
echo "Visit this URL: $AUTH_URL"

# After visiting and getting the code from the redirect, use it:
# CODE="paste_code_here"

# 3. Exchange for token
# TOKEN_RESPONSE=$(curl -s -X POST http://localhost:8000/oauth/token \
#   -H "Content-Type: application/json" \
#   -d "{
#     \"grant_type\": \"authorization_code\",
#     \"code\": \"$CODE\",
#     \"client_id\": \"$CLIENT_ID\",
#     \"client_secret\": \"$CLIENT_SECRET\",
#     \"redirect_uri\": \"http://localhost:3000/callback\"
#   }")

# ACCESS_TOKEN=$(echo $TOKEN_RESPONSE | jq -r '.access_token')
# echo "Access Token: $ACCESS_TOKEN"

# 4. Use the token with MCP tools (via Authorization header)
```

## Troubleshooting

- **401 Unauthorized**: Check that your access token is valid and not expired
- **Invalid redirect_uri**: Make sure the redirect_uri matches exactly what you registered
- **Authorization code expired**: Codes expire after 10 minutes, get a new one
- **Token expired**: Access tokens expire after 1 hour, go through the flow again

## License

MIT

