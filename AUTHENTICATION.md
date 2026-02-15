# Authentication & Security Guide

## Overview

TextReader now includes built-in authentication to secure your Azure deployment and prevent unauthorized access. The system supports:

✅ **API Key Authentication** - For programmatic access  
✅ **Username/Password** - For web interface access  
✅ **Flexible Configuration** - Enable/disable per endpoint type  
✅ **Environment Variables** - Easy Azure/Docker setup  

## Quick Start - Azure Deployment

### Option 1: Environment Variables (Recommended)

Set in Azure Portal → Configuration → Application settings:

```bash
AUTH_ENABLED=true
AUTH_USERNAME=admin
AUTH_PASSWORD=your-secure-password-here
```

The app will automatically configure authentication on startup.

### Option 2: Azure CLI

```bash
az webapp config appsettings set \
  --name textreader-app \
  --resource-group textreader-rg \
  --settings \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD="YourSecurePassword123!"
```

### Option 3: Pre-configured Docker Image

Build with auth baked in:

```bash
docker build -t textreader \
  --build-arg AUTH_ENABLED=true \
  --build-arg AUTH_USERNAME=admin \
  --build-arg AUTH_PASSWORD="SecurePass123!" .
```

## Authentication Methods

### 1. API Keys (For API Access)

**Create an API key:**

```bash
# Via CLI
textreader apikey create "My App"

# Output:
API Key: tr_AbCdEf123...
Key ID: a1b2c3d4
Use this in Authorization header: Bearer tr_AbCdEf123...
```

**Use the API key:**

```bash
curl -H "Authorization: Bearer tr_AbCdEf123..." \
  https://yourapp.azurewebsites.net/api/library
```

**Manage API keys:**

```bash
textreader apikey list       # List all keys
textreader apikey revoke abc123  # Revoke a key
```

### 2. Username/Password (For Web & API)

**Add a user:**

```bash
textreader auth add-user alice SecurePassword123
```

**Use with cURL (Basic Auth):**

```bash
curl -u alice:SecurePassword123 \
  https://yourapp.azurewebsites.net/api/library
```

**Use with browser:**
- Browser will prompt for username/password
- Enter credentials when accessing the web interface

## Configuration

### Via CLI

```bash
# Enable authentication
textreader auth enable

# Add users
textreader auth add-user admin MySecurePass123
textreader auth add-user alice AlicePass456

# Check status
textreader auth status

# List users
textreader auth list-users

# Remove user
textreader auth remove-user alice

# Disable authentication
textreader auth disable
```

### Via Config File

Edit `~/.textreader/config.json`:

```json
{
  "auth": {
    "enabled": true,
    "require_auth_for_api": true,
    "require_auth_for_web": false,
    "allowed_users": {
      "admin": "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918"
    }
  }
}
```

**Note:** Passwords are stored as SHA256 hashes. Use the CLI to add users safely.

### Configuration Options

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `auth.enabled` | bool | false | Enable/disable authentication |
| `auth.require_auth_for_api` | bool | true | Require auth for API endpoints |
| `auth.require_auth_for_web` | bool | false | Require auth for web interface |
| `auth.allowed_users` | object | {} | Username → password hash mapping |

## Public Endpoints (No Auth Required)

These endpoints are always accessible:

- `/health` - Container health check
- `/api/health` - Application health check
- `/docs` - API documentation (OpenAPI/Swagger)
- `/redoc` - Alternative API documentation
- `/openapi.json` - OpenAPI specification

## Protected Endpoints

When authentication is enabled, these require credentials:

### API Endpoints (if `require_auth_for_api = true`)
- `POST /api/convert` - Convert text/URL to audio
- `POST /api/batch` - Batch conversion
- `GET /api/library` - List library items
- `POST /api/library/cleanup` - Cleanup library
- All other `/api/*` endpoints

### Web Endpoints (if `require_auth_for_web = true`)
- `/` - Main web interface
- `/static/*` files (except public assets)

## Docker & Docker Compose

### docker-compose.yml

```yaml
version: '3.8'

services:
  textreader:
    build: .
    ports:
      - "8000:8000"
    environment:
      - PORT=8000
      - AUTH_ENABLED=true
      - AUTH_USERNAME=admin
      - AUTH_PASSWORD=YourSecurePassword123
    volumes:
      - textreader-data:/data
```

### Run with Docker

```bash
docker run -p 8000:8000 \
  -e AUTH_ENABLED=true \
  -e AUTH_USERNAME=admin \
  -e AUTH_PASSWORD="SecurePass123" \
  -v textreader-data:/data \
  textreader
```

## Security Best Practices

### Password Requirements

- **Minimum length**: 12 characters
- **Complexity**: Mix of uppercase, lowercase, numbers, symbols
- **Unique**: Don't reuse passwords
- **Secret**: Never commit passwords to git

### Example Strong Passwords

```bash
# Good
textreader auth add-user admin "K9$mP2#nQ7@vL4"

# Bad
textreader auth add-user admin "password123"
```

### Environment Variable Security

**Azure Web App:**
- Use App Settings (encrypted at rest)
- Never use Connection Strings for passwords
- Enable Azure Key Vault for sensitive values (advanced)

**Docker:**
- Use Docker secrets for production
- Avoid hardcoding in docker-compose.yml
- Use `.env` file (add to `.gitignore`)

### API Key Security

- **Rotate regularly** - Create new keys, revoke old ones
- **One key per client** - Don't share keys
- **Revoke immediately** if compromised
- **Monitor usage** - Check last_used timestamps

## Examples

### Python Client with API Key

```python
import requests

API_KEY = "tr_AbCdEf123..."
BASE_URL = "https://yourapp.azurewebsites.net"

headers = {
    "Authorization": f"Bearer {API_KEY}"
}

# Convert URL to audio
response = requests.post(
    f"{BASE_URL}/api/convert",
    headers=headers,
    data={"url": "https://example.com/article"}
)

print(response.json())
```

### Python Client with Username/Password

```python
import requests

BASE_URL = "https://yourapp.azurewebsites.net"
AUTH = ("admin", "MySecurePassword123")

# List library
response = requests.get(
    f"{BASE_URL}/api/library",
    auth=AUTH
)

print(response.json())
```

### JavaScript/Browser

```javascript
// With API Key
fetch('https://yourapp.azurewebsites.net/api/library', {
  headers: {
    'Authorization': 'Bearer tr_AbCdEf123...'
  }
})
.then(r => r.json())
.then(data => console.log(data));

// With Basic Auth (browser will prompt)
fetch('https://yourapp.azurewebsites.net/api/library', {
  headers: {
    'Authorization': 'Basic ' + btoa('admin:password')
  }
})
.then(r => r.json())
.then(data => console.log(data));
```

## Troubleshooting

### "Authentication required" Error

**Problem**: Getting 401 Unauthorized

**Solutions**:
1. Check auth is enabled: `curl https://yourapp/api/auth/status`
2. Verify credentials: `textreader auth list-users`
3. Test locally first: `curl -u admin:password http://localhost:8000/api/auth/verify`

### Can't Access After Enabling Auth

**Problem**: Locked out, forgot password

**Solutions**:
1. SSH into container: `az webapp ssh --name textreader-app --resource-group textreader-rg`
2. Disable auth: `textreader auth disable`
3. Or add new user: `textreader auth add-user admin NewPassword123`

### Auth Not Working in Docker

**Problem**: Environment variables not picked up

**Solutions**:
1. Check logs: `docker logs textreader`
2. Verify env vars: `docker exec textreader env | grep AUTH`
3. Restart container: `docker restart textreader`

## Testing Authentication

### Check Auth Status

```bash
curl https://yourapp.azurewebsites.net/api/auth/status
```

**Response:**
```json
{
  "enabled": true,
  "require_api_auth": true,
  "require_web_auth": false,
  "users_configured": true,
  "api_keys_enabled": true
}
```

### Test Credentials

```bash
curl -u admin:password https://yourapp.azurewebsites.net/api/auth/verify
```

**Response if valid:**
```json
{
  "authenticated": true,
  "user": "admin"
}
```

### Test API Key

```bash
curl -H "Authorization: Bearer tr_AbCdEf123..." \
  https://yourapp.azurewebsites.net/api/auth/verify
```

## Disable Authentication

To disable (for development/testing):

```bash
# Via CLI
textreader auth disable

# Or in config
{
  "auth": {
    "enabled": false
  }
}

# Or remove environment variables
unset AUTH_ENABLED
```

## Migration from Unauthenticated

If you already deployed without auth:

1. **Enable auth in Azure:**
   ```bash
   az webapp config appsettings set --name textreader-app \
     --settings AUTH_ENABLED=true AUTH_USERNAME=admin AUTH_PASSWORD=SecurePass123
   ```

2. **Restart app:**
   ```bash
   az webapp restart --name textreader-app --resource-group textreader-rg
   ```

3. **Test authentication:**
   ```bash
   curl https://textreader-app.azurewebsites.net/api/auth/status
   ```

4. **Update clients** with credentials or API keys

## Advanced: Azure AD Integration (Future)

For enterprise deployments, Azure AD integration is planned:

- Single Sign-On (SSO)
- Multi-Factor Authentication (MFA)
- Role-Based Access Control (RBAC)
- Audit logging

Check documentation for updates.

---

**Security Note**: This authentication system is suitable for personal/small team deployments. For production enterprise use, consider Azure AD, OAuth, or similar enterprise authentication systems.
