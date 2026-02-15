#!/usr/bin/env python3
"""Startup script for TextReader web application with authentication setup."""

import os
import sys
import hashlib
import json
from pathlib import Path


def setup_auth_from_env():
    """Configure authentication from environment variables."""
    auth_enabled = os.getenv('AUTH_ENABLED', '').lower() in ('true', '1', 'yes')
    auth_username = os.getenv('AUTH_USERNAME')
    auth_password = os.getenv('AUTH_PASSWORD')
    
    if not auth_enabled:
        print("Authentication not enabled via environment variables")
        return
    
    if not auth_username or not auth_password:
        print("WARNING: AUTH_ENABLED is set but AUTH_USERNAME or AUTH_PASSWORD is missing")
        return
    
    # Setup config directory
    config_dir = Path.home() / '.textreader'
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / 'config.json'
    
    # Load or create config
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {}
    
    # Ensure auth section exists
    if 'auth' not in config:
        config['auth'] = {}
    
    # Enable authentication
    config['auth']['enabled'] = True
    config['auth']['require_auth_for_api'] = True
    config['auth']['require_auth_for_web'] = False
    
    # Hash password
    password_hash = hashlib.sha256(auth_password.encode()).hexdigest()
    
    # Add user
    if 'allowed_users' not in config['auth']:
        config['auth']['allowed_users'] = {}
    
    config['auth']['allowed_users'][auth_username] = password_hash
    
    # Save config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"✓ Authentication configured for user: {auth_username}")
    print(f"  Config saved to: {config_path}")


def main():
    """Main startup function."""
    print("TextReader Web Application - Starting up...")
    
    # Setup authentication if configured
    setup_auth_from_env()
    
    # Get port from environment or default
    port = int(os.getenv('PORT', '8000'))
    host = os.getenv('HOST', '0.0.0.0')
    
    print(f"Starting server on {host}:{port}")
    
    # Import and run uvicorn
    import uvicorn
    uvicorn.run(
        "textreader.web.app:app",
        host=host,
        port=port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
