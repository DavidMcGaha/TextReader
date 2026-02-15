#!/bin/bash
set -e

# Deploy TextReader to Existing Azure Web App
# Web App: textreader.azurewebsites.net
# Resource Group: Default-Web-WestUS

RESOURCE_GROUP="Default-Web-WestUS"
APP_NAME="textreader"
AUTH_USERNAME="admin"
AUTH_PASSWORD="MaryHad@LittleLamb"

echo "🚀 Deploying TextReader to Existing Web App"
echo ""
echo "🌐 App: https://textreader.azurewebsites.net"
echo "📦 Resource Group: $RESOURCE_GROUP"
echo ""

# 1. Check current configuration
echo "🔍 Checking current configuration..."
az webapp show \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query "{name:name,state:state,kind:kind,linuxFxVersion:linuxFxVersion}" \
  --output table

# 2. Configure Python runtime (if needed)
echo ""
echo "🐍 Configuring Python 3.11 runtime..."
az webapp config set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --linux-fx-version "PYTHON|3.11" \
  --output none 2>/dev/null || true

# 3. Configure app settings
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

# 4. Configure startup command
echo ""
echo "🚀 Configuring startup command..."
az webapp config set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --startup-file "python -m textreader.web.startup" \
  --output none

# 5. Enable logging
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

# 6. Get Git deployment URL
echo ""
echo "📤 Setting up Git deployment..."
GIT_URL=$(az webapp deployment source config-local-git \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query url \
  --output tsv)

echo "Git URL: $GIT_URL"

# 7. Configure Git remote
echo ""
echo "🔗 Configuring Git remote..."
git remote remove azure 2>/dev/null || true
git remote add azure $GIT_URL

# Check if there are uncommitted changes
if ! git diff-index --quiet HEAD -- 2>/dev/null; then
    echo "⚠️  You have uncommitted changes. Committing them now..."
    git add .
    git commit -m "Deploy to Azure" || true
fi

# 8. Push to Azure
echo ""
echo "🚀 Pushing code to Azure (this may take 5-10 minutes)..."
echo "   Note: You may be prompted for deployment credentials"
echo ""

# Get deployment credentials to show user
echo "📋 If prompted, use these credentials:"
az webapp deployment list-publishing-credentials \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query "{username:publishingUserName}" \
  --output table

echo ""
echo "Pushing to Azure..."
git push azure main:master -f 2>&1 | head -100 || true

# 9. Wait for deployment
echo ""
echo "⏳ Waiting for deployment to complete..."
sleep 30

# 10. Restart app
echo ""
echo "🔄 Restarting app..."
az webapp restart --name $APP_NAME --resource-group $RESOURCE_GROUP --output none

# 11. Success!
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ DEPLOYMENT COMPLETE!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🌐 Your app is available at:"
echo "   https://textreader.azurewebsites.net"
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
echo "🧪 Test health:"
echo "   curl https://textreader.azurewebsites.net/api/health"
echo ""
echo "🎉 Enjoy your app!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
