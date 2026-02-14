"""Authentication and API key management."""

import secrets
import hashlib
import json
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime

from textreader.utils.logging import get_logger


logger = get_logger(__name__)


class APIKey:
    """Represents an API key."""
    
    def __init__(self,
                 key_id: str,
                 key_hash: str,
                 name: str,
                 created_at: str,
                 last_used: Optional[str] = None,
                 revoked: bool = False):
        """Initialize API key.
        
        Args:
            key_id: Unique key identifier
            key_hash: Hashed API key
            name: Key name/description
            created_at: Creation timestamp
            last_used: Last used timestamp
            revoked: Whether key is revoked
        """
        self.key_id = key_id
        self.key_hash = key_hash
        self.name = name
        self.created_at = created_at
        self.last_used = last_used
        self.revoked = revoked
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'key_id': self.key_id,
            'key_hash': self.key_hash,
            'name': self.name,
            'created_at': self.created_at,
            'last_used': self.last_used,
            'revoked': self.revoked
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'APIKey':
        """Create from dictionary."""
        return cls(**data)


class APIKeyManager:
    """Manages API keys."""
    
    def __init__(self, storage_path: str):
        """Initialize API key manager.
        
        Args:
            storage_path: Path to API keys storage file
        """
        self.storage_path = Path(storage_path)
        self.keys: Dict[str, APIKey] = {}
        self._load()
        logger.info(f"APIKeyManager initialized with {len(self.keys)} key(s)")
    
    def _load(self):
        """Load keys from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    for key_data in data.get('keys', []):
                        key = APIKey.from_dict(key_data)
                        self.keys[key.key_id] = key
            except Exception as e:
                logger.error(f"Error loading API keys: {e}")
    
    def _save(self):
        """Save keys to storage."""
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                'keys': [key.to_dict() for key in self.keys.values()]
            }
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving API keys: {e}")
    
    @staticmethod
    def _hash_key(api_key: str) -> str:
        """Hash an API key.
        
        Args:
            api_key: Raw API key
            
        Returns:
            SHA256 hash
        """
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def create_key(self, name: str) -> tuple[str, APIKey]:
        """Create a new API key.
        
        Args:
            name: Key name/description
            
        Returns:
            Tuple of (raw_key, APIKey)
        """
        # Generate secure random key
        raw_key = f"tr_{secrets.token_urlsafe(32)}"
        key_hash = self._hash_key(raw_key)
        
        # Create key ID (first 8 chars of hash)
        key_id = key_hash[:8]
        
        api_key = APIKey(
            key_id=key_id,
            key_hash=key_hash,
            name=name,
            created_at=datetime.utcnow().isoformat(),
            revoked=False
        )
        
        self.keys[key_id] = api_key
        self._save()
        
        logger.info(f"Created API key: {key_id} ({name})")
        
        return raw_key, api_key
    
    def validate_key(self, api_key: str) -> Optional[APIKey]:
        """Validate an API key.
        
        Args:
            api_key: Raw API key to validate
            
        Returns:
            APIKey if valid, None otherwise
        """
        key_hash = self._hash_key(api_key)
        
        for key in self.keys.values():
            if key.key_hash == key_hash and not key.revoked:
                # Update last used
                key.last_used = datetime.utcnow().isoformat()
                self._save()
                return key
        
        return None
    
    def revoke_key(self, key_id: str) -> bool:
        """Revoke an API key.
        
        Args:
            key_id: Key ID to revoke
            
        Returns:
            True if revoked, False if not found
        """
        key = self.keys.get(key_id)
        if key:
            key.revoked = True
            self._save()
            logger.info(f"Revoked API key: {key_id}")
            return True
        return False
    
    def list_keys(self) -> List[APIKey]:
        """List all API keys.
        
        Returns:
            List of API keys
        """
        return list(self.keys.values())
    
    def get_key(self, key_id: str) -> Optional[APIKey]:
        """Get an API key by ID.
        
        Args:
            key_id: Key ID
            
        Returns:
            APIKey if found, None otherwise
        """
        return self.keys.get(key_id)
