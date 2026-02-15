#!/bin/bash
set -e

# Configuration
RESOURCE_GROUP="textreader-rgw"
LOCATION="westus"
ACR_NAME="textreaderacr"
APP_PLAN="textreader-plan"
APP_NAME="textreader-app"
AUTH_USERNAME="admin"
AUTH_PASSWORD="MaryHad@LittleLamb"

echo "🚀 Deploying TextReader to Azure..."
echo ""

# 1. Create resource group
echo "📦 Creating resource group..."
az group create --name $RESOURCE_GROUP --location $LOCATION --output table

# 2. Create ACR
echo ""
echo "🐳 Creating Azure Container Registry..."
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic --output table
az acr update --name $ACR_NAME --admin-enabled true --output none

# 3. Build and push image
echo ""
echo "🔨 Building Docker image..."
docker build -t textreader:latest .

echo ""
echo "📤 Pushing to ACR..."
az acr login --name $ACR_NAME
docker tag textreader:latest $ACR_NAME.azurecr.io/textreader:latest
docker push $ACR_NAME.azurecr.io/textreader:latest

# 4. Create App Service Plan
echo ""
echo "📋 Creating App Service Plan..."
az appservice plan create \
  --name $APP_PLAN \
  --resource-group $RESOURCE_GROUP \
  --is-linux \
  --sku B1 \
  --output table

# 5. Create Web App
echo ""
echo "🌐 Creating Web App..."
ACR_USERNAME=$(az acr credential show --name $ACR_NAME --query username --output tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value --output tsv)

az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan $APP_PLAN \
  --name $APP_NAME \
  --deployment-container-image-name $ACR_NAME.azurecr.io/textreader:latest \
  --output table

az webapp config container set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --docker-custom-image-name $ACR_NAME.azurecr.io/textreader:latest \
  --docker-registry-server-url https://$ACR_NAME.azurecr.io \
  --docker-registry-server-user $ACR_USERNAME \
  --docker-registry-server-password $ACR_PASSWORD \
  --output none

# 6. Configure authentication
echo ""
echo "🔐 Enabling authentication..."
az webapp config appsettings set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --settings \
    AUTH_ENABLED=true \
    AUTH_USERNAME=$AUTH_USERNAME \
    AUTH_PASSWORD=$AUTH_PASSWORD \
  --output none

# 7. Enable continuous deployment
echo ""
echo "🔄 Enabling continuous deployment..."
az webapp deployment container config \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --enable-cd true \
  --output none

WEBHOOK_URL=$(az webapp deployment container show-cd-url --name $APP_NAME --resource-group $RESOURCE_GROUP --query CI_CD_URL --output tsv)

az acr webhook create \
  --registry $ACR_NAME \
  --name textreaderwebhook \
  --actions push \
  --uri $WEBHOOK_URL \
  --output none \
  2>/dev/null || echo "  ℹ️  Webhook already exists"

# 8. Restart app
echo ""
echo "♻️  Restarting app..."
az webapp restart --name $APP_NAME --resource-group $RESOURCE_GROUP --output none

# 9. Wait for startup
echo ""
echo "⏳ Waiting for app to start (30 seconds)..."
sleep 30

# 10. Show results
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Deployment complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
APP_URL=$(az webapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query defaultHostName --output tsv)
echo ""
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
echo ""
echo "💰 Estimated cost: ~\$18/month"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
