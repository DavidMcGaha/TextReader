#!/bin/bash
set -e

# Deploy TextReader to Azure Shared Tier (D1)
# Better than Free - 4x more compute, no Docker/quota issues

RESOURCE_GROUP="textreader-rg-shared"
LOCATION="eastus"
APP_NAME="textreader"
PLAN_NAME="textreader-shared-plan"
AUTH_USERNAME="admin"
AUTH_PASSWORD="MaryHad@LittleLamb"

echo "🚀 Deploying TextReader to Azure SHARED Tier (D1)"
echo ""
echo "💰 Cost: ~$10/month"
echo "📊 Compute: 240 min/day (4x more than Free)"
echo ""

# 1. Create resource group
echo "📦 Creating resource group..."
az group create --name $RESOURCE_GROUP --location $LOCATION --output table

# 2. Create SHARED App Service Plan (D1)
echo ""
echo "💰 Creating SHARED App Service Plan (D1)..."
az appservice plan create \
  --name $PLAN_NAME \
  --resource-group $RESOURCE_GROUP \
  --sku SHARED \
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
    AUTH_USERNAME=$AUTH_USERNAME \
    AUTH_PASSWORD=$AUTH_PASSWORD \
    LIBRARY_MAX_SIZE_MB=500 \
    LIBRARY_AUTO_CLEANUP=true \
  --output table

# 5. Configure startup command
echo ""
echo "🚀 Configuring startup command..."
az webapp config set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --startup-file "python -m textreader.web.startup" \
  --output table

# 6. Enable logging
echo ""
echo "📝 Enabling logging..."
az webapp log config \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --application-logging filesystem \
  --detailed-error-messages true \
  --failed-request-tracing true \
  --level information \
  --output none

# 7. Get Git deployment URL
echo ""
echo "📤 Setting up Git deployment..."
GIT_URL=$(az webapp deployment source config-local-git \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query url \
  --output tsv)

# 8. Get deployment credentials
echo ""
echo "🔑 Getting deployment credentials..."
CREDS=$(az webapp deployment list-publishing-credentials \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query "{username:publishingUserName,password:publishingPassword}" \
  --output json)

# 9. Deploy code via Git
echo ""
echo "📦 Deploying code via Git..."
git remote remove azure 2>/dev/null || true
git remote add azure $GIT_URL

# Check if there are uncommitted changes
if ! git diff-index --quiet HEAD --; then
    echo "⚠️  You have uncommitted changes. Committing them now..."
    git add .
    git commit -m "Prepare for Azure deployment" || true
fi

# Push to Azure
echo ""
echo "🚀 Pushing code to Azure (this may take 5-10 minutes)..."
git push azure main:master 2>&1 | grep -v "password" || true

# 10. Wait for deployment
echo ""
echo "⏳ Waiting for deployment to complete..."
sleep 30

# 11. Restart app
echo ""
echo "🔄 Restarting app..."
az webapp restart --name $APP_NAME --resource-group $RESOURCE_GROUP --output none

# 12. Success!
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ DEPLOYMENT COMPLETE!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🌐 Your app is available at:"
echo "   https://$APP_NAME.azurewebsites.net"
echo ""
echo "🔐 Login credentials:"
echo "   Username: $AUTH_USERNAME"
echo "   Password: $AUTH_PASSWORD"
echo ""
echo "🔍 Check status:"
echo "   az webapp show --name $APP_NAME --resource-group $RESOURCE_GROUP --query state"
echo ""
echo "📊 View logs:"
echo "   az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo ""
echo "💰 Cost: ~$10/month (D1 Shared tier)"
echo "📊 Compute: 240 minutes per day"
echo "⚠️  Sleeps after 20 min idle (10-20 sec cold start)"
echo ""
echo "🎉 Enjoy your app!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
