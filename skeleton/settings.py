"""
Application settings and configuration.
"""
from __future__ import annotations

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Application settings
APP_NAME = "FastAPI Skeleton"
APP_VERSION = "1.0.0"
APP_ENV: str = os.getenv("APP_ENV", "dev")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# Server settings
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# Billing
BILLING_MODE = os.getenv("BILLING_MODE", "stub")  # stub, stripe, etc.
currency: str = os.getenv("CURRENCY", "usd")

# Coq settings
coq_mode: str = os.getenv("COQ_MODE", "stub")  # "stub" | "http" later

# Database settings (for future use)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./skeleton.db")

# API settings
API_PREFIX = "/api"
API_VERSION = "v1"

# Plugin settings
PLUGIN_DIR = "plugins"
ENABLED_PLUGINS = ["contracts", "esg"]

# Security settings
SECRET_KEY = os.getenv("SECRET_KEY", "development-secret-key")
artifact_signing_key: str = os.getenv("ARTIFACT_SIGNING_KEY", "dev-signing-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")