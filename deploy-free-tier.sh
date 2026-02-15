#!/bin/bash
set -e

# Deploy TextReader to Azure Free Tier (No Docker)
# This deploys the Python code directly to use the FREE tier

RESOURCE_GROUP="textreader-rg"
LOCATION="eastus"
APP_NAME="textreader"
PLAN_NAME="textreader-free-plan"

echo "🎉 Deploying TextReader to Azure FREE Tier"
echo ""

# 1. Create resource group
echo "📦 Creating resource group..."
az group create --name $RESOURCE_GROUP --location $LOCATION --output table

# 2. Create FREE App Service Plan (Linux with Python)
echo ""
echo "💰 Creating FREE App Service Plan..."
az appservice plan create \
  --name $PLAN_NAME \
  --resource-group $RESOURCE_GROUP \
  --sku FREE \
  --is-linux \
  --output table

# 3. Create Web App with Python 3.11 runtime
echo ""
echo "🐍 Creating Web App with Python 3.11..."
az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan $PLAN_NAME \
  --name $APP_NAME \
  --runtime "PYTHON:3.11" \
  --output table

# 4. Configure app settings
echo ""
echo "⚙️  Configuring app settings..."
az webapp config appsettings set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=true \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD=MaryHad@LittleLamb \
  --output table

# 5. Set startup command
echo ""
echo "🚀 Setting startup command..."
az webapp config set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --startup-file "python -m textreader.web.startup" \
  --output none

# 6. Configure deployment from local git
echo ""
echo "🔗 Configuring Git deployment..."
az webapp deployment source config-local-git \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --output table

# Get deployment credentials
echo ""
echo "🔑 Getting deployment credentials..."
DEPLOY_USER=$(az webapp deployment list-publishing-credentials \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query publishingUserName -o tsv)

DEPLOY_PASSWORD=$(az webapp deployment list-publishing-credentials \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query publishingPassword -o tsv)

GIT_URL=$(az webapp deployment source show \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query repoUrl -o tsv 2>/dev/null || echo "")

if [ -z "$GIT_URL" ]; then
  GIT_URL="https://${APP_NAME}.scm.azurewebsites.net/${APP_NAME}.git"
fi

# 7. Configure git remote and deploy
echo ""
echo "📤 Deploying code..."

# Check if we're in a git repo
if [ ! -d .git ]; then
  echo "Initializing git repository..."
  git init
  git add .
  git commit -m "Initial commit for Azure deployment"
fi

# Add Azure remote
git remote remove azure 2>/dev/null || true
git remote add azure $GIT_URL

echo ""
echo "Pushing to Azure (this may take 5-10 minutes)..."
echo "You'll be prompted for a password - use the one shown below"
echo ""

# Push to Azure
git push azure main || git push azure master

# 8. Show results
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Deployment complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
APP_URL=$(az webapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query defaultHostName -o tsv)
echo ""
echo "🌐 App URL: https://$APP_URL"
echo "🔐 Username: admin"
echo "🔑 Password: ChangeThisPassword123"
echo ""
echo "📝 Git Deployment:"
echo "   URL: $GIT_URL"
echo "   User: $DEPLOY_USER"
echo "   Pass: $DEPLOY_PASSWORD"
echo ""
echo "⏳ Wait 2-3 minutes for the app to start, then test:"
echo "   curl https://$APP_URL/health"
echo "   curl -u admin:ChangeThisPassword123 https://$APP_URL/api/library"
echo ""
echo "💰 Cost: FREE! (60 min/day compute, 1GB storage)"
echo ""
echo "📊 View logs:"
echo "   az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "⚠️  Note: Free tier has limitations:"
echo "   • 60 minutes compute per day"
echo "   • Sleeps after 20 minutes idle"
echo "   • Cold start ~10-20 seconds"
echo "   • Good for testing/personal use"
echo ""
