# Azure Web App - Quick Deploy Reference

## 🚀 One-Command Deploy

```bash
# Set your variables
RESOURCE_GROUP="textreader-rg"
ACR_NAME="textreaderacr"
APP_NAME="textreader-app"
LOCATION="eastus"

# Create everything
az group create --name $RESOURCE_GROUP --location $LOCATION && \
az acr create --name $ACR_NAME --resource-group $RESOURCE_GROUP --sku Basic && \
az appservice plan create --name textreader-plan --resource-group $RESOURCE_GROUP --is-linux --sku B1 && \
az acr login --name $ACR_NAME && \
docker build -t textreader . && \
docker tag textreader $ACR_NAME.azurecr.io/textreader:latest && \
docker push $ACR_NAME.azurecr.io/textreader:latest && \
az webapp create --resource-group $RESOURCE_GROUP --plan textreader-plan \
  --name $APP_NAME --deployment-container-image-name $ACR_NAME.azurecr.io/textreader:latest
```

## 📝 Step-by-Step

### 1. Build Docker Image
```bash
docker build -t textreader .
```

### 2. Test Locally (Optional)
```bash
docker-compose up
# Visit http://localhost:8000
```

### 3. Push to Azure Container Registry
```bash
az acr login --name textreaderacr
docker tag textreader textreaderacr.azurecr.io/textreader:latest
docker push textreaderacr.azurecr.io/textreader:latest
```

### 4. Deploy to Azure Web App
```bash
az webapp create --resource-group textreader-rg \
  --plan textreader-plan --name textreader-app \
  --deployment-container-image-name textreaderacr.azurecr.io/textreader:latest
```

### 5. Enable Authentication (Recommended)

```bash
az webapp config appsettings set --name textreader-app \
  --resource-group textreader-rg \
  --settings \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD="YourSecurePassword123!"
```

### 6. Restart and Test

```bash
# Restart app
az webapp restart --name textreader-app --resource-group textreader-rg

# Test (will prompt for credentials)
curl -u admin:YourSecurePassword123! \
  https://textreader-app.azurewebsites.net/api/library
```

## 🔒 Authentication

**Enable via Azure Portal:**
1. Go to Configuration → Application settings
2. Add:
   - `AUTH_ENABLED` = `true`
   - `AUTH_USERNAME` = `admin`
   - `AUTH_PASSWORD` = `YourSecurePassword`

**Or via environment variables in code:**
See [AUTHENTICATION.md](AUTHENTICATION.md) for full guide.

**Access with credentials:**
```bash
# API Key (create first: textreader apikey create)
curl -H "Authorization: Bearer tr_YOUR_API_KEY" https://yourapp/api/library

# Username/Password
curl -u admin:password https://yourapp/api/library
```

```bash
az webapp config container set --name textreader-app \
  --resource-group textreader-rg \
  --docker-registry-server-url https://textreaderacr.azurecr.io \
  --docker-registry-server-user $(az acr credential show --name textreaderacr --query username -o tsv) \
  --docker-registry-server-password $(az acr credential show --name textreaderacr --query passwords[0].value -o tsv)
```

## 🔄 Update Deployment

```bash
# Rebuild and push
docker build -t textreader .
docker tag textreader textreaderacr.azurecr.io/textreader:latest
docker push textreaderacr.azurecr.io/textreader:latest

# Restart web app to pull new image
az webapp restart --name textreader-app --resource-group textreader-rg
```

## 📊 Monitoring

```bash
# View logs
az webapp log tail --name textreader-app --resource-group textreader-rg

# Get app URL
az webapp show --name textreader-app --resource-group textreader-rg --query defaultHostName -o tsv
```

## 💰 Pricing (Monthly)

- **B1 (Basic)**: $13 - Good for testing/light use
- **B2 (Basic)**: $26 - Better performance
- **S1 (Standard)**: $70 - Auto-scaling support
- **ACR (Basic)**: $5 - Container storage

## 🛠 Troubleshooting

```bash
# Check if container is running
az webapp show --name textreader-app --resource-group textreader-rg --query state

# View configuration
az webapp config show --name textreader-app --resource-group textreader-rg

# Restart app
az webapp restart --name textreader-app --resource-group textreader-rg
```

## ✅ Files Created

- ✅ `Dockerfile` - Container definition
- ✅ `.dockerignore` - Exclude unnecessary files
- ✅ `docker-compose.yml` - Local testing
- ✅ `DOCKER_DEPLOYMENT.md` - Full deployment guide
- ✅ `validate-docker.sh` - Configuration validator

## 🔗 URLs After Deployment

- App: `https://textreader-app.azurewebsites.net`
- Health: `https://textreader-app.azurewebsites.net/api/health`
- Docs: `https://textreader-app.azurewebsites.net/docs`

---

For detailed instructions, see **DOCKER_DEPLOYMENT.md**
