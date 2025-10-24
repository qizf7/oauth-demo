"""Configuration management using environment variables."""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base URL configuration
BASE_URL: str = os.getenv("MCP_BASE_URL", "http://ec2-18-223-182-61.us-east-2.compute.amazonaws.com:8000")
