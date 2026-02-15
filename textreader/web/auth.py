"""Authentication middleware and utilities for TextReader web application."""

import hashlib
import secrets
from typing import Optional
from fastapi import Request, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, HTTPBasic, HTTPBasicCredentials

from textreader.config.manager import Config
from textreader.core.jobs.auth import APIKeyManager
from textreader.utils.logging import get_logger


logger = get_logger(__name__)
security_bearer = HTTPBearer(auto_error=False)
security_basic = HTTPBasic(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a password using SHA256.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password
    """
    return hashlib.sha256(password.encode()).hexdigest()


class AuthManager:
    """Manages authentication for the web application."""
    
    def __init__(self, config: Config, api_key_manager: APIKeyManager):
        """Initialize auth manager.
        
        Args:
            config: Application config
            api_key_manager: API key manager instance
        """
        self.config = config
        self.api_key_manager = api_key_manager
        self.enabled = config.get('auth.enabled', False)
        self.require_auth_for_api = config.get('auth.require_auth_for_api', True)
        self.require_auth_for_web = config.get('auth.require_auth_for_web', False)
        self.allowed_users = config.get('auth.allowed_users', {})
        
        logger.info(f"AuthManager initialized - enabled={self.enabled}, "
                   f"api_auth={self.require_auth_for_api}, "
                   f"web_auth={self.require_auth_for_web}")
    
    def is_auth_required(self, path: str) -> bool:
        """Check if authentication is required for a path.
        
        Args:
            path: Request path
            
        Returns:
            True if auth required
        """
        if not self.enabled:
            return False
        
        # Public endpoints (no auth required)
        public_endpoints = ['/health', '/api/health', '/docs', '/redoc', '/openapi.json']
        if path in public_endpoints:
            return False
        
        # API endpoints
        if path.startswith('/api/'):
            return self.require_auth_for_api
        
        # Web endpoints
        if path.startswith('/static/'):
            return False
        
        return self.require_auth_for_web
    
    def validate_credentials(self, username: str, password: str) -> bool:
        """Validate username/password credentials.
        
        Args:
            username: Username
            password: Plain text password
            
        Returns:
            True if valid
        """
        if not self.allowed_users:
            logger.warning("No users configured but auth is enabled")
            return False
        
        stored_hash = self.allowed_users.get(username)
        if not stored_hash:
            return False
        
        password_hash = hash_password(password)
        return password_hash == stored_hash
    
    def validate_api_key(self, api_key: str) -> bool:
        """Validate API key.
        
        Args:
            api_key: API key to validate
            
        Returns:
            True if valid
        """
        key = self.api_key_manager.validate_key(api_key)
        return key is not None
    
    async def get_current_user(
        self,
        request: Request,
        bearer: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
        basic: Optional[HTTPBasicCredentials] = Depends(security_basic)
    ) -> Optional[str]:
        """Get current authenticated user.
        
        Args:
            request: FastAPI request
            bearer: Bearer token credentials
            basic: Basic auth credentials
            
        Returns:
            Username if authenticated, None otherwise
            
        Raises:
            HTTPException: If auth required but not provided
        """
        path = request.url.path
        
        # Check if auth is required for this path
        if not self.is_auth_required(path):
            return None
        
        # Try Bearer token (API key)
        if bearer:
            if self.validate_api_key(bearer.credentials):
                return "api_key_user"
        
        # Try Basic auth (username/password)
        if basic:
            if self.validate_credentials(basic.username, basic.password):
                return basic.username
        
        # Auth required but not provided or invalid
        if self.enabled and self.is_auth_required(path):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
                headers={"WWW-Authenticate": "Bearer, Basic"},
            )
        
        return None


def create_auth_dependency(auth_manager: AuthManager):
    """Create FastAPI dependency for authentication.
    
    Args:
        auth_manager: AuthManager instance
        
    Returns:
        FastAPI dependency function
    """
    async def verify_auth(
        request: Request,
        bearer: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
        basic: Optional[HTTPBasicCredentials] = Depends(security_basic)
    ):
        """Verify authentication for request."""
        return await auth_manager.get_current_user(request, bearer, basic)
    
    return verify_auth
