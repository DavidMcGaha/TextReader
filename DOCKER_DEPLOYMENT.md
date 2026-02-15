# Docker Deployment Guide for Azure Web App Service

## Quick Start - Local Testing

```bash
# Build and run locally
docker-compose up --build

# Access the app
open http://localhost:8000
```

## Azure Web App Service Deployment

### Option 1: Azure Container Registry (Recommended)

1. **Create Azure Container Registry**
```bash
# Login to Azure
az login

# Create resource group (if needed)
az group create --name textreader-rg --location eastus

# Create container registry
az acr create --resource-group textreader-rg \
  --name textreaderacr --sku Basic

# Login to ACR
az acr login --name textreaderacr
```

2. **Build and Push Docker Image**
```bash
# Build the image
docker build -t textreader:latest .

# Tag for ACR
docker tag textreader:latest textreaderacr.azurecr.io/textreader:latest

# Push to ACR
docker push textreaderacr.azurecr.io/textreader:latest
```

3. **Create Web App**
```bash
# Create App Service Plan (Linux)
az appservice plan create --name textreader-plan \
  --resource-group textreader-rg \
  --is-linux --sku B1

# Create Web App from ACR
az webapp create --resource-group textreader-rg \
  --plan textreader-plan --name textreader-app \
  --deployment-container-image-name textreaderacr.azurecr.io/textreader:latest

# Enable ACR authentication
az webapp config container set --name textreader-app \
  --resource-group textreader-rg \
  --docker-registry-server-url https://textreaderacr.azurecr.io \
  --docker-registry-server-user $(az acr credential show --name textreaderacr --query username -o tsv) \
  --docker-registry-server-password $(az acr credential show --name textreaderacr --query passwords[0].value -o tsv)

# Configure persistent storage (optional)
az webapp config storage-account add --resource-group textreader-rg \
  --name textreader-app \
  --custom-id textreader-data \
  --storage-type AzureFiles \
  --share-name textreader-data \
  --account-name <your-storage-account> \
  --mount-path /data
```

4. **Configure Environment Variables**
```bash
az webapp config appsettings set --resource-group textreader-rg \
  --name textreader-app \
  --settings TEXTREADER_DATA_DIR=/data
```

### Option 2: Docker Hub

1. **Push to Docker Hub**
```bash
# Login to Docker Hub
docker login

# Tag image
docker tag textreader:latest yourusername/textreader:latest

# Push to Docker Hub
docker push yourusername/textreader:latest
```

2. **Create Web App from Docker Hub**
```bash
az webapp create --resource-group textreader-rg \
  --plan textreader-plan --name textreader-app \
  --deployment-container-image-name yourusername/textreader:latest
```

### Option 3: GitHub Actions CI/CD

Create `.github/workflows/azure-deploy.yml`:

```yaml
name: Deploy to Azure Web App

on:
  push:
    branches: [ main ]
  workflow_dispatch:

env:
  AZURE_WEBAPP_NAME: textreader-app
  ACR_NAME: textreaderacr

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Login to Azure
      uses: azure/login@v1
      with:
        creds: ${{ secrets.AZURE_CREDENTIALS }}
    
    - name: Login to ACR
      run: az acr login --name ${{ env.ACR_NAME }}
    
    - name: Build and push image
      run: |
        docker build -t ${{ env.ACR_NAME }}.azurecr.io/textreader:${{ github.sha }} .
        docker push ${{ env.ACR_NAME }}.azurecr.io/textreader:${{ github.sha }}
    
    - name: Deploy to Azure Web App
      uses: azure/webapps-deploy@v2
      with:
        app-name: ${{ env.AZURE_WEBAPP_NAME }}
        images: ${{ env.ACR_NAME }}.azurecr.io/textreader:${{ github.sha }}
```

## Configuration

### Environment Variables for Azure

Set these in Azure Portal or via CLI:

```bash
# Required
PORT=8000  # Azure sets this automatically

# Optional
TEXTREADER_DATA_DIR=/data
TTS_ENGINE=gtts
AUDIO_BITRATE=128k
```

### Storage Options

**Option A: Container Storage (Ephemeral)**
- No configuration needed
- Data lost on container restart
- Good for testing

**Option B: Azure Files (Persistent)**
- Requires Azure Storage Account
- Data persists across restarts
- Recommended for production

**Option C: Azure Blob Storage**
- For large audio library
- Requires custom integration

## Monitoring & Logging

```bash
# View logs
az webapp log tail --name textreader-app --resource-group textreader-rg

# Enable application logging
az webapp log config --name textreader-app \
  --resource-group textreader-rg \
  --application-logging filesystem \
  --level information
```

## Scaling

```bash
# Scale up (more resources)
az appservice plan update --name textreader-plan \
  --resource-group textreader-rg \
  --sku B2

# Scale out (more instances)
az appservice plan update --name textreader-plan \
  --resource-group textreader-rg \
  --number-of-workers 2
```

## Health Check

The Docker image includes a health check endpoint at `/health`. Configure in Azure:

```bash
az webapp config set --name textreader-app \
  --resource-group textreader-rg \
  --health-check-path /health
```

## Estimated Costs (Azure)

- **B1 Basic Plan**: ~$13/month (1 core, 1.75GB RAM)
- **B2 Basic Plan**: ~$26/month (2 cores, 3.5GB RAM)
- **S1 Standard Plan**: ~$70/month (1 core, 1.75GB RAM) + auto-scaling

Plus:
- Container Registry: ~$5/month (Basic tier)
- Storage (if used): ~$0.05/GB/month

## Troubleshooting

### Container won't start
```bash
# Check logs
az webapp log tail --name textreader-app --resource-group textreader-rg

# Check container settings
az webapp config show --name textreader-app --resource-group textreader-rg
```

### Port issues
- Azure automatically sets PORT environment variable
- Ensure your app reads from $PORT (handled in Dockerfile)

### Out of memory
- Scale to B2 or higher plan
- Check audio file sizes and cleanup old files

## Local Development

```bash
# Run with docker-compose
docker-compose up --build

# Run with docker directly
docker build -t textreader .
docker run -p 8000:8000 -v textreader-data:/data textreader

# Shell into container
docker exec -it textreader bash
```

## Security Considerations

1. **CORS Configuration**: Update `allow_origins` in `app.py` for production
2. **Authentication**: Add authentication middleware for production use
3. **Secrets**: Use Azure Key Vault for sensitive configuration
4. **Network**: Consider Azure Virtual Network integration

## Next Steps

1. Test locally with `docker-compose up`
2. Push to Azure Container Registry
3. Create Azure Web App
4. Configure persistent storage (optional)
5. Set up monitoring and alerts
6. Configure custom domain (optional)

---

**Support**: For issues, check logs and container settings first.
