# Free and Low-Cost Hosting Options

## Azure Free Tier - Important Limitation ⚠️

**Unfortunately, the Azure App Service Free tier (F1) does NOT support Docker containers.**

### Why Docker Doesn't Work on Free Tier

- Free tier only available for **Windows** App Service Plans
- Docker containers require **Linux** App Service Plans
- Linux plans start at **B1 Basic** ($13/month minimum)
- This is an Azure limitation, not something we can work around

---

## Alternative 1: Azure Container Instances (ACI) - Cheapest Azure Option

**Cost**: ~$0.50-2/month (pay-per-use, no minimum)

Azure Container Instances lets you run containers without managing servers, and you only pay for compute time.

### Pros:
- ✅ Much cheaper than App Service (~$1-2/month for light use)
- ✅ Uses your Docker container
- ✅ Pay only for actual usage (per second billing)
- ✅ No always-on minimum cost

### Cons:
- ❌ No built-in domain/HTTPS (need to configure manually)
- ❌ Cold starts (container stops when not in use)
- ❌ No built-in CI/CD
- ❌ More manual setup

### How to Deploy to ACI:

```bash
#!/bin/bash
# deploy-to-aci.sh

RESOURCE_GROUP="textreader-rg"
LOCATION="eastus"
ACR_NAME="textreaderacr"
CONTAINER_NAME="textreader-aci"

# Create resource group (if not exists)
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create ACR (if not exists)
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic
az acr update --name $ACR_NAME --admin-enabled true

# Build and push
docker build -t textreader .
az acr login --name $ACR_NAME
docker tag textreader $ACR_NAME.azurecr.io/textreader:latest
docker push $ACR_NAME.azurecr.io/textreader:latest

# Get ACR credentials
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value -o tsv)

# Create container instance
az container create \
  --resource-group $RESOURCE_GROUP \
  --name $CONTAINER_NAME \
  --image $ACR_NAME.azurecr.io/textreader:latest \
  --registry-login-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_NAME \
  --registry-password $ACR_PASSWORD \
  --dns-name-label textreader-app \
  --ports 8000 \
  --environment-variables \
    PORT=8000 \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD=YourSecurePassword \
  --cpu 1 \
  --memory 1

# Get URL
FQDN=$(az container show --resource-group $RESOURCE_GROUP --name $CONTAINER_NAME --query ipAddress.fqdn -o tsv)
echo "App available at: http://$FQDN:8000"
```

**Cost breakdown**:
- ACR Basic: $5/month
- ACI: ~$0.0000012/second = ~$3/month if running 24/7, or ~$0.50/month if only running 4 hours/day
- **Total**: $5.50-8/month (vs $18 for App Service)

---

## Alternative 2: Deploy Python App Directly (No Docker) - FREE ✅

You can deploy the Python app directly to Azure's free tier without Docker!

### Pros:
- ✅ **Completely FREE** (no charges at all)
- ✅ 60 minutes/day compute time
- ✅ 1 GB storage
- ✅ Custom domain support

### Cons:
- ❌ Limited to 60 minutes/day compute
- ❌ Sleeps after 20 minutes idle (cold start ~10-20 seconds)
- ❌ Not suitable for production/heavy use

### How to Deploy Without Docker:

```bash
#!/bin/bash
# deploy-free-tier.sh

RESOURCE_GROUP="textreader-rg"
APP_NAME="textreader-app"
LOCATION="eastus"

# Create resource group
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create FREE App Service Plan (Windows)
az appservice plan create \
  --name textreader-free-plan \
  --resource-group $RESOURCE_GROUP \
  --sku FREE \
  --is-linux

# Create web app (Python 3.11)
az webapp create \
  --resource-group $RESOURCE_GROUP \
  --plan textreader-free-plan \
  --name $APP_NAME \
  --runtime "PYTHON:3.11"

# Configure deployment from local git
az webapp deployment source config-local-git \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP

# Set startup command
az webapp config set \
  --resource-group $RESOURCE_GROUP \
  --name $APP_NAME \
  --startup-file "python -m textreader.web.startup"

# Configure app settings
az webapp config appsettings set \
  --name $APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --settings \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD=YourPassword

# Get git URL and deploy
GIT_URL=$(az webapp deployment source show --name $APP_NAME --resource-group $RESOURCE_GROUP --query repoUrl -o tsv)

echo "Deploy with:"
echo "git remote add azure $GIT_URL"
echo "git push azure main"
```

---

## Alternative 3: Other Free/Cheap Hosting Providers

### Render.com Free Tier
- **Cost**: FREE
- **Limits**: Spins down after 15 min idle, 750 hours/month free
- **Docker**: ✅ Supported
- **Setup**: Connect GitHub repo, auto-deploys

**Render.yaml**:
```yaml
services:
  - type: web
    name: textreader
    env: docker
    plan: free
    envVars:
      - key: AUTH_ENABLED
        value: true
      - key: AUTH_USERNAME
        value: admin
      - key: AUTH_PASSWORD
        generateValue: true
```

### Railway.app
- **Cost**: $5 credit/month free (then pay-as-you-go)
- **Docker**: ✅ Supported
- **Setup**: Connect GitHub, one-click deploy
- **Good for**: Low-medium traffic

### Fly.io
- **Cost**: FREE tier (3 shared-cpu VMs, 3GB storage)
- **Docker**: ✅ Native Docker support
- **Setup**: `flyctl launch` from your directory
- **Good for**: Production-lite use

**fly.toml**:
```toml
app = "textreader"

[build]
  dockerfile = "Dockerfile"

[[services]]
  http_checks = []
  internal_port = 8000
  protocol = "tcp"

  [[services.ports]]
    port = 80
    handlers = ["http"]

  [[services.ports]]
    port = 443
    handlers = ["tls", "http"]
```

---

## Cost Comparison

| Option | Monthly Cost | Docker | Free Tier | Best For |
|--------|--------------|--------|-----------|----------|
| Azure App Service B1 | $18 | ✅ | ❌ | Production |
| Azure Container Instances | $5-8 | ✅ | ❌ | Low traffic |
| Azure Free Tier (No Docker) | $0 | ❌ | ✅ | Testing only |
| Render.com | $0 | ✅ | ✅ | Personal projects |
| Railway.app | $5 credit | ✅ | ~✅ | Small projects |
| Fly.io | $0 | ✅ | ✅ | Production-lite |

---

## Recommendation

### For Absolutely Free:
**Use Fly.io or Render.com** - Both have generous free tiers and support Docker.

### For Azure with Lower Cost:
**Use Azure Container Instances (ACI)** - Saves ~$10/month vs App Service.

### For Production:
**Keep Azure App Service B1** - Most reliable, best features.

---

## Deploy to Fly.io (FREE, Easiest Alternative)

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login
flyctl auth login

# Deploy (from your project directory)
cd /home/david/Projects/TextReader
flyctl launch

# Follow prompts:
# - Name: textreader
# - Region: Choose nearest
# - PostgreSQL: No
# - Redis: No

# Set secrets
flyctl secrets set AUTH_ENABLED=true AUTH_USERNAME=admin AUTH_PASSWORD=YourPassword

# Deploy
flyctl deploy

# Your app is live!
flyctl status
flyctl open
```

**Cost**: FREE (3 shared VMs included)

---

## Update deploy-to-azure.sh for ACI

I can update the deployment script to use Azure Container Instances instead of App Service if you want the cheaper Azure option (~$8/month vs $18/month).

Would you like me to:
1. Create a new `deploy-to-aci.sh` script? (Azure Container Instances - ~$8/month)
2. Create deployment configs for Fly.io? (FREE)
3. Create deployment configs for Render.com? (FREE)

Let me know which option interests you most!
