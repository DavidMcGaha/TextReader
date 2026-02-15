# Azure Deployment - Step-by-Step Guide

## Prerequisites

- Azure account (free tier works)
- Azure CLI installed
- Docker installed locally
- Git repository (optional, for CI/CD)

## Step 1: Install Azure CLI

```bash
# macOS
brew install azure-cli

# Linux
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Windows
# Download from https://aka.ms/installazurecliwindows

# Verify installation
az --version
```

## Step 2: Login to Azure

```bash
# Login to your Azure account
az login

# Follow the browser prompt to authenticate

# Verify login
az account show
```

## Step 3: Create Resource Group

```bash
# Create resource group (change location if needed)
az group create \
  --name textreader-rg \
  --location eastus

# Verify
az group show --name textreader-rg
```

## Step 4: Create Azure Container Registry (ACR)

```bash
# Create container registry
az acr create \
  --resource-group textreader-rg \
  --name textreaderacr \
  --sku Basic

# Enable admin access
az acr update --name textreaderacr --admin-enabled true

# Login to ACR
az acr login --name textreaderacr

# Verify
az acr list --resource-group textreader-rg --output table
```

## Step 5: Build and Push Docker Image

```bash
# Navigate to your project directory
cd /home/david/Projects/TextReader

# Build the Docker image
docker build -t textreader:latest .

# Tag for ACR
docker tag textreader:latest textreaderacr.azurecr.io/textreader:latest

# Push to ACR
docker push textreaderacr.azurecr.io/textreader:latest

# Verify image in ACR
az acr repository list --name textreaderacr --output table
az acr repository show-tags --name textreaderacr --repository textreader --output table
```

## Step 6: Create App Service Plan

```bash
# Create Linux App Service Plan (B1 Basic tier)
az appservice plan create \
  --name textreader-plan \
  --resource-group textreader-rg \
  --is-linux \
  --sku B1

# Verify
az appservice plan show --name textreader-plan --resource-group textreader-rg
```

## Step 7: Create Web App

```bash
# Get ACR credentials
ACR_USERNAME=$(az acr credential show --name textreaderacr --query username --output tsv)
ACR_PASSWORD=$(az acr credential show --name textreaderacr --query passwords[0].value --output tsv)

# Create Web App from ACR image
az webapp create \
  --resource-group textreader-rg \
  --plan textreader-plan \
  --name textreader-app \
  --deployment-container-image-name textreaderacr.azurecr.io/textreader:latest

# Configure ACR credentials
az webapp config container set \
  --name textreader-app \
  --resource-group textreader-rg \
  --docker-custom-image-name textreaderacr.azurecr.io/textreader:latest \
  --docker-registry-server-url https://textreaderacr.azurecr.io \
  --docker-registry-server-user $ACR_USERNAME \
  --docker-registry-server-password $ACR_PASSWORD

# Verify
az webapp show --name textreader-app --resource-group textreader-rg --query defaultHostName --output tsv
```

## Step 8: Configure Authentication

```bash
# Set authentication credentials
az webapp config appsettings set \
  --name textreader-app \
  --resource-group textreader-rg \
  --settings \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD="ChangeThisSecurePassword123!"

# Configure continuous deployment from ACR
az webapp deployment container config \
  --name textreader-app \
  --resource-group textreader-rg \
  --enable-cd true

# Get the webhook URL (for CI/CD)
WEBHOOK_URL=$(az webapp deployment container show-cd-url --name textreader-app --resource-group textreader-rg --query CI_CD_URL --output tsv)

# Configure ACR webhook
az acr webhook create \
  --registry textreaderacr \
  --name textreaderwebhook \
  --actions push \
  --uri $WEBHOOK_URL
```

## Step 9: Restart and Verify

```bash
# Restart the app
az webapp restart \
  --name textreader-app \
  --resource-group textreader-rg

# Wait a moment for startup (30-60 seconds)
sleep 30

# Get the app URL
APP_URL=$(az webapp show --name textreader-app --resource-group textreader-rg --query defaultHostName --output tsv)

echo "Your app is available at: https://$APP_URL"

# Test health endpoint (no auth required)
curl https://$APP_URL/health

# Test with authentication
curl -u admin:ChangeThisSecurePassword123! https://$APP_URL/api/library
```

## Step 10: View Logs (Optional)

```bash
# Stream logs
az webapp log tail \
  --name textreader-app \
  --resource-group textreader-rg

# Or view in browser
# Azure Portal → App Services → textreader-app → Log stream
```

---

## Complete Deployment Script

Save this as `deploy-to-azure.sh`:

```bash
#!/bin/bash
set -e

# Configuration
RESOURCE_GROUP="textreader-rg"
LOCATION="eastus"
ACR_NAME="textreaderacr"
APP_PLAN="textreader-plan"
APP_NAME="textreader-app"
AUTH_USERNAME="admin"
AUTH_PASSWORD="ChangeThisPassword123!"

echo "🚀 Deploying TextReader to Azure..."

# 1. Create resource group
echo "📦 Creating resource group..."
az group create --name $RESOURCE_GROUP --location $LOCATION

# 2. Create ACR
echo "🐳 Creating Azure Container Registry..."
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic
az acr update --name $ACR_NAME --admin-enabled true

# 3. Build and push image
echo "🔨 Building Docker image..."
docker build -t textreader:latest .

echo "📤 Pushing to ACR..."
az acr login --name $ACR_NAME
docker tag textreader:latest $ACR_NAME.azurecr.io/textreader:latest
docker push $ACR_NAME.azurecr.io/textreader:latest

# 4. Create App Service Plan
echo "📋 Creating App Service Plan..."
az appservice plan create \
  --name $APP_PLAN \
  --resource-group $RESOURCE_GROUP \
  --is-linux \
  --sku B1

# 5. Create Web App
echo "🌐 Creating Web App..."
ACR_USERNAME=$(az acr credential show --name $ACR_NAME --query username --output tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value --output tsv)

az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan $APP_PLAN \
  --name $APP_NAME \
  --deployment-container-image-name $ACR_NAME.azurecr.io/textreader:latest

az webapp config container set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --docker-custom-image-name $ACR_NAME.azurecr.io/textreader:latest \
  --docker-registry-server-url https://$ACR_NAME.azurecr.io \
  --docker-registry-server-user $ACR_USERNAME \
  --docker-registry-server-password $ACR_PASSWORD

# 6. Configure authentication
echo "🔐 Enabling authentication..."
az webapp config appsettings set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --settings \
    AUTH_ENABLED=true \
    AUTH_USERNAME=$AUTH_USERNAME \
    AUTH_PASSWORD=$AUTH_PASSWORD

# 7. Enable continuous deployment
echo "🔄 Enabling continuous deployment..."
az webapp deployment container config \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --enable-cd true

WEBHOOK_URL=$(az webapp deployment container show-cd-url --name $APP_NAME --resource-group $RESOURCE_GROUP --query CI_CD_URL --output tsv)

az acr webhook create \
  --registry $ACR_NAME \
  --name textreaderwebhook \
  --actions push \
  --uri $WEBHOOK_URL \
  2>/dev/null || echo "Webhook already exists"

# 8. Restart app
echo "♻️  Restarting app..."
az webapp restart --name $APP_NAME --resource-group $RESOURCE_GROUP

# 9. Show results
echo ""
echo "✅ Deployment complete!"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
APP_URL=$(az webapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query defaultHostName --output tsv)
echo "🌐 App URL: https://$APP_URL"
echo "🔐 Username: $AUTH_USERNAME"
echo "🔑 Password: $AUTH_PASSWORD"
echo ""
echo "📝 Test commands:"
echo "  curl https://$APP_URL/health"
echo "  curl -u $AUTH_USERNAME:$AUTH_PASSWORD https://$APP_URL/api/library"
echo ""
echo "📊 View logs:"
echo "  az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
```

Make it executable and run:

```bash
chmod +x deploy-to-azure.sh
./deploy-to-azure.sh
```

---

## Updating Your Deployment

When you make code changes:

```bash
# 1. Rebuild image
docker build -t textreader:latest .

# 2. Tag and push
docker tag textreader:latest textreaderacr.azurecr.io/textreader:latest
docker push textreaderacr.azurecr.io/textreader:latest

# 3. App will auto-update (if webhook configured)
# Or manually restart:
az webapp restart --name textreader-app --resource-group textreader-rg
```

---

## Troubleshooting

### App won't start

```bash
# Check logs
az webapp log tail --name textreader-app --resource-group textreader-rg

# Check configuration
az webapp config show --name textreader-app --resource-group textreader-rg

# Verify container image
az acr repository show --name textreaderacr --repository textreader
```

### Can't pull image from ACR

```bash
# Verify ACR credentials
az acr credential show --name textreaderacr

# Re-configure container settings
az webapp config container set \
  --name textreader-app \
  --resource-group textreader-rg \
  --docker-registry-server-url https://textreaderacr.azurecr.io \
  --docker-registry-server-user $(az acr credential show --name textreaderacr --query username -o tsv) \
  --docker-registry-server-password $(az acr credential show --name textreaderacr --query passwords[0].value -o tsv)
```

### Authentication not working

```bash
# Verify app settings
az webapp config appsettings list --name textreader-app --resource-group textreader-rg

# Check if AUTH_ENABLED is set
az webapp config appsettings list --name textreader-app --resource-group textreader-rg --query "[?name=='AUTH_ENABLED']"

# Re-set if needed
az webapp config appsettings set --name textreader-app --resource-group textreader-rg \
  --settings AUTH_ENABLED=true AUTH_USERNAME=admin AUTH_PASSWORD=NewPassword
```

---

## Clean Up (Delete Everything)

```bash
# WARNING: This deletes everything!
az group delete --name textreader-rg --yes --no-wait
```

---

## Cost Estimate

| Resource | Tier | Monthly Cost |
|----------|------|--------------|
| App Service Plan | B1 Basic | ~$13 |
| Container Registry | Basic | ~$5 |
| **Total** | | **~$18** |

---

## Next Steps

1. ✅ Deploy using the script above
2. ✅ Test the app at your Azure URL
3. ✅ Set up a custom domain (optional)
4. ✅ Configure SSL certificate (free with App Service)
5. ✅ Set up monitoring and alerts

**Your app is now live on Azure!** 🎉
