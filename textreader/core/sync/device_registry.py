"""Device registry for tracking known sync devices."""

import json
import uuid
from pathlib import Path
from typing import List, Optional, Dict
from datetime import datetime


class Device:
    """Represents a known sync device."""
    
    def __init__(self, id: str, name: str, url: str, 
                 last_sync: Optional[str] = None, 
                 last_seen: Optional[str] = None):
        self.id = id
        self.name = name
        self.url = url
        self.last_sync = last_sync
        self.last_seen = last_seen or datetime.utcnow().isoformat()
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'last_sync': self.last_sync,
            'last_seen': self.last_seen
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Device':
        return cls(**data)


class DeviceRegistry:
    """Manages known devices for syncing."""
    
    def __init__(self, registry_path: str):
        self.registry_path = Path(registry_path)
        self.device_id = None
        self.device_name = None
        self.devices: List[Device] = []
        self._load()
    
    def _load(self):
        """Load registry from disk or create new one."""
        if self.registry_path.exists():
            try:
                with open(self.registry_path, 'r') as f:
                    data = json.load(f)
                    self.device_id = data.get('device_id')
                    self.device_name = data.get('device_name', 'Unknown Device')
                    self.devices = [Device.from_dict(d) for d in data.get('devices', [])]
            except Exception as e:
                print(f"Error loading device registry: {e}")
                self._initialize_new()
        else:
            self._initialize_new()
    
    def _initialize_new(self):
        """Initialize a new device registry."""
        self.device_id = str(uuid.uuid4())
        self.device_name = "My Device"
        self.devices = []
        self._save()
    
    def _save(self):
        """Save registry to disk."""
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            'device_id': self.device_id,
            'device_name': self.device_name,
            'devices': [d.to_dict() for d in self.devices]
        }
        with open(self.registry_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def get_device_id(self) -> str:
        """Get this device's unique ID."""
        return self.device_id
    
    def get_device_name(self) -> str:
        """Get this device's name."""
        return self.device_name
    
    def set_device_name(self, name: str):
        """Set this device's name."""
        self.device_name = name
        self._save()
    
    def add_device(self, name: str, url: str) -> Device:
        """Add a new device to the registry."""
        device = Device(
            id=str(uuid.uuid4()),
            name=name,
            url=url
        )
        self.devices.append(device)
        self._save()
        return device
    
    def remove_device(self, device_id: str) -> bool:
        """Remove a device from the registry."""
        initial_count = len(self.devices)
        self.devices = [d for d in self.devices if d.id != device_id]
        if len(self.devices) < initial_count:
            self._save()
            return True
        return False
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Get a device by ID."""
        for device in self.devices:
            if device.id == device_id:
                return device
        return None
    
    def get_all_devices(self) -> List[Device]:
        """Get all registered devices."""
        return self.devices.copy()
    
    def update_last_sync(self, device_id: str, timestamp: Optional[str] = None):
        """Update the last sync time for a device."""
        device = self.get_device(device_id)
        if device:
            device.last_sync = timestamp or datetime.utcnow().isoformat()
            device.last_seen = timestamp or datetime.utcnow().isoformat()
            self._save()
    
    def update_last_seen(self, device_id: str):
        """Update the last seen time for a device."""
        device = self.get_device(device_id)
        if device:
            device.last_seen = datetime.utcnow().isoformat()
            self._save()
