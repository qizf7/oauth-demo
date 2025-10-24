"""MCP math tools with OAuth authentication."""
from typing import Annotated
from fastapi import Header, HTTPException, status, Depends
from mcp.server.fastmcp import FastMCP
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.provider import TokenVerifier, AccessToken

from oauth import validate_token, get_current_user, verify_token
from config import BASE_URL


class MyTokenVerifier(TokenVerifier):
    """
    Custom token verifier for ChatGPT integration.
    
    Implements the TokenVerifier interface as recommended by the OpenAI Apps SDK documentation.
    """
    
    async def verify_token(self, token: str) -> AccessToken | None:
        """
        Verify JWT token and return AccessToken if valid.
        
        This method is called by FastMCP for each authenticated request.
        """
        # Verify the JWT token
        payload = verify_token(token)
        if not payload:
            return None
        
        # Check if user has required permissions
        scopes = payload.get("scope", "").split()
        if "mcp:read" not in scopes and "mcp:write" not in scopes:
            return None
        
        # Return AccessToken with user information
        return AccessToken(
            token=token,
            client_id=payload.get("client_id", payload.get("sub", "unknown")),
            subject=payload.get("sub", "unknown"),
            scopes=scopes,
            claims=payload,
        )


# Initialize FastMCP with authentication settings
mcp = FastMCP(
    name="Math Calculator",
    stateless_http=True,
    token_verifier=MyTokenVerifier(),
    auth=AuthSettings(
        issuer_url=f"{BASE_URL}/oauth",
        resource_server_url=f"{BASE_URL}/mcp",
        required_scopes=["mcp:read", "mcp:write"],
    ),
)




@mcp.tool()
async def add(
    a: float,
    b: float,
) -> float:
    """
    Add two numbers.
    
    Args:
        a: First number
        b: Second number
    
    Returns:
        The sum of a and b
    """
    return a + b


@mcp.tool()
async def subtract(
    a: float,
    b: float,
) -> float:
    """
    Subtract b from a.
    
    Args:
        a: First number
        b: Second number
    
    Returns:
        The difference (a - b)
    """
    return a - b


@mcp.tool()
async def multiply(
    a: float,
    b: float,
) -> float:
    """
    Multiply two numbers.
    
    Args:
        a: First number
        b: Second number
    
    Returns:
        The product of a and b
    """
    return a * b


@mcp.tool()
async def divide(
    a: float,
    b: float,
) -> float:
    """
    Divide a by b.
    
    Args:
        a: Numerator
        b: Denominator
    
    Returns:
        The quotient (a / b)
    
    Raises:
        ValueError: If b is zero
    """
    if b == 0:
        raise ValueError("Cannot divide by zero")
    
    return a / b


@mcp.tool()
async def power(
    base: float,
    exponent: float,
) -> float:
    """
    Raise base to the power of exponent.
    
    Args:
        base: The base number
        exponent: The exponent
    
    Returns:
        base raised to the power of exponent
    """
    return base ** exponent

