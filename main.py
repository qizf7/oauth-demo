"""Main FastAPI application with MCP integration."""
import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi

from oauth import router as oauth_router, well_known_router
from mcp_tools import mcp

# Initialize FastAPI with enhanced OpenAPI documentation
app = FastAPI(
    title="OAuth2 MCP Demo API",
    description="""
    ## OAuth2 Authentication Demo for MCP Services
    
    This API demonstrates OAuth2 authentication for MCP (Model Context Protocol) services using FastAPI and FastMCP.
    
    ### Features
    - **MCP-Compliant OAuth2**: Full compliance with [MCP Authorization specification](https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization)
    - **Multiple OAuth Flows**: Authorization Code flow and Password flow
    - **JWT Token Support**: Secure, stateless access tokens
    - **PKCE Support**: Proof Key for Code Exchange for enhanced security
    - **Resource Indicators**: RFC 8707 compliance for token audience binding
    - **Protected MCP Tools**: Math calculation tools requiring OAuth authentication
    
    ### OAuth2 Flows
    
    #### Authorization Code Flow
    1. Register client: `POST /oauth/register`
    2. Get authorization code: `GET /oauth/authorize`
    3. Exchange code for token: `POST /oauth/token`
    4. Use token with MCP tools via Authorization header
    
    #### Password Flow (Simplified)
    1. Get token directly: `POST /oauth/token-password`
    2. Use token with MCP tools via Authorization header
    
    ### MCP Tools
    All math tools require OAuth authentication:
    - `add(a, b)` - Add two numbers
    - `subtract(a, b)` - Subtract b from a
    - `multiply(a, b)` - Multiply two numbers
    - `divide(a, b)` - Divide a by b
    - `power(base, exponent)` - Raise base to the power of exponent
    """,
    version="0.1.0",
    contact={
        "name": "OAuth2 MCP Demo",
        "url": "https://localhost:8000/docs",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
    servers=[
        {
            "url": "https://localhost:8000",
            "description": "Development server"
        },
        {
            "url": "http://localhost:8000", 
            "description": "Development server (HTTP)"
        }
    ]
)


# Include OAuth router and well-known endpoints
app.include_router(oauth_router)
app.include_router(well_known_router)


def custom_openapi():
    """Custom OpenAPI schema with OAuth2 security schemes."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # Add OAuth2 security schemes
    openapi_schema["components"]["securitySchemes"] = {
        "OAuth2PasswordBearer": {
            "type": "oauth2",
            "flows": {
                "password": {
                    "tokenUrl": "/oauth/token-password",
                    "scopes": {
                        "mcp:read": "Read access to MCP tools",
                        "mcp:write": "Write access to MCP tools"
                    }
                },
                "authorizationCode": {
                    "authorizationUrl": "/oauth/authorize",
                    "tokenUrl": "/oauth/token",
                    "scopes": {
                        "mcp:read": "Read access to MCP tools",
                        "mcp:write": "Write access to MCP tools"
                    }
                }
            }
        },
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }
    
    # Add security requirements to protected endpoints
    for path, path_item in openapi_schema["paths"].items():
        for method, operation in path_item.items():
            if method in ["get", "post", "put", "delete", "patch"]:
                # Add security to OAuth endpoints (except registration and well-known)
                if path.startswith("/oauth/") and not path.endswith("/register"):
                    operation["security"] = [{"OAuth2PasswordBearer": ["mcp:read", "mcp:write"]}]
                # Add security to MCP endpoints
                elif path.startswith("/mcp"):
                    operation["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


# Mount MCP on FastAPI
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "OAuth2 MCP Demo API",
        "endpoints": {
            "oauth_register": "/oauth/register",
            "oauth_authorize": "/oauth/authorize",
            "oauth_token": "/oauth/token",
            "oauth_token_password": "/oauth/token-password",
            "mcp": "/mcp (SSE endpoint for MCP protocol)",
            "docs": "/docs",
        },
        "flows": {
            "authorization_code": [
                "1. Register client: POST /oauth/register",
                "2. Get authorization code: GET /oauth/authorize",
                "3. Exchange code for token: POST /oauth/token",
                "4. Use token with MCP tools via Authorization header",
            ],
            "password": [
                "1. Get token directly: POST /oauth/token-password",
                "2. Use token with MCP tools via Authorization header",
            ]
        },
    }


# Mount the MCP server
mcp_app = mcp.sse_app()
app.mount("/mcp", mcp_app)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for better error messages."""
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)},
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )

