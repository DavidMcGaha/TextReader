# Deploy to Azure Free Tier (Without Docker)

## Yes! You CAN use Azure's FREE tier 🎉

By deploying the **Python code directly** (without Docker), you can use Azure's completely free tier.

---

## How It Works

Instead of deploying a Docker container, we deploy the Python source code directly to Azure App Service. Azure will:
1. Detect it's a Python app
2. Install dependencies from `requirements.txt`
3. Run the startup command we specify
4. Give you a free URL

---

## Quick Deploy to FREE Tier

```bash
cd /home/david/Projects/TextReader

# Edit password first
nano deploy-free-tier.sh
# Change: AUTH_PASSWORD=ChangeThisPassword123

# Deploy
./deploy-free-tier.sh
```

**Time**: 10-15 minutes  
**Cost**: $0.00 (100% FREE!)

---

## What You Get (FREE Tier)

✅ **Compute**: 60 minutes/day  
✅ **Storage**: 1 GB  
✅ **Custom domain**: Supported  
✅ **HTTPS**: Included  
✅ **Authentication**: Works perfectly  
✅ **Cost**: $0.00/month  

---

## Limitations of FREE Tier

⚠️ **60 min/day compute limit** - Resets daily  
⚠️ **Sleeps after 20 min idle** - 10-20 sec cold start  
⚠️ **No always-on** - Not for production  
⚠️ **Shared resources** - May be slow  

**Perfect for**: Testing, personal use, demos, development  
**Not ideal for**: Production, high traffic, always-on services

---

## How to Deploy

### Step 1: Prerequisites

```bash
# Must have:
# ✅ Azure account (free: https://azure.com/free)
# ✅ Azure CLI installed
# ✅ Git installed

# Login
az login
```

### Step 2: Run Deployment Script

```bash
cd /home/david/Projects/TextReader

# Optional: Change password
nano deploy-free-tier.sh
# Edit: AUTH_PASSWORD=YourSecurePassword

# Deploy
./deploy-free-tier.sh
```

The script will:
1. Create FREE App Service Plan
2. Create Web App with Python 3.11
3. Configure authentication
4. Set up Git deployment
5. Push your code
6. Show you the URL

### Step 3: Wait and Test

```bash
# Wait 2-3 minutes for startup

# Test health
curl https://textreader-app.azurewebsites.net/health

# Test with auth
curl -u admin:password https://textreader-app.azurewebsites.net/api/library
```

---

## How It's Different from Docker Deployment

| Aspect | Docker (B1 Basic) | Code Deploy (FREE) |
|--------|-------------------|-------------------|
| **Cost** | $18/month | $0/month |
| **Deployment** | Docker image | Git push |
| **Setup** | Build container | Direct code |
| **Always-on** | ✅ Yes | ❌ No (sleeps) |
| **Compute** | Unlimited | 60 min/day |
| **Cold starts** | None | 10-20 seconds |
| **Best for** | Production | Testing/personal |

---

## Manual Steps (If Script Fails)

### 1. Create Resources

```bash
# Resource group
az group create --name textreader-rg --location eastus

# FREE App Service Plan
az appservice plan create \
  --name textreader-free-plan \
  --resource-group textreader-rg \
  --sku FREE \
  --is-linux

# Web App with Python
az webapp create \
  --resource-group textreader-rg \
  --plan textreader-free-plan \
  --name textreader-app \
  --runtime "PYTHON:3.11"
```

### 2. Configure Settings

```bash
# App settings
az webapp config appsettings set \
  --name textreader-app \
  --resource-group textreader-rg \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=true \
    AUTH_ENABLED=true \
    AUTH_USERNAME=admin \
    AUTH_PASSWORD=YourPassword

# Startup command
az webapp config set \
  --resource-group textreader-rg \
  --name textreader-app \
  --startup-file "python -m textreader.web.startup"
```

### 3. Deploy Code

```bash
# Set up Git deployment
az webapp deployment source config-local-git \
  --name textreader-app \
  --resource-group textreader-rg

# Get Git URL
GIT_URL=$(az webapp show --name textreader-app --resource-group textreader-rg --query deploymentLocalGitUrl -o tsv)

# Deploy
git remote add azure $GIT_URL
git push azure main
```

---

## Updating Your App

After making code changes:

```bash
# Commit changes
git add .
git commit -m "Update app"

# Push to Azure
git push azure main

# Azure automatically rebuilds and redeploys
```

---

## Monitoring

### View Logs

```bash
# Stream logs
az webapp log tail --name textreader-app --resource-group textreader-rg

# Or in Azure Portal:
# App Services → textreader-app → Log stream
```

### Check Status

```bash
# App status
az webapp show --name textreader-app --resource-group textreader-rg --query state

# App URL
az webapp show --name textreader-app --resource-group textreader-rg --query defaultHostName -o tsv
```

---

## Troubleshooting

### App won't start

```bash
# Check logs
az webapp log tail --name textreader-app --resource-group textreader-rg

# Common issues:
# - Missing dependencies in requirements.txt
# - Wrong startup command
# - Python version mismatch
```

### Authentication not working

```bash
# Verify settings
az webapp config appsettings list --name textreader-app --resource-group textreader-rg

# Re-set if needed
az webapp config appsettings set --name textreader-app \
  --settings AUTH_ENABLED=true AUTH_USERNAME=admin AUTH_PASSWORD=NewPass
```

### Git push fails

```bash
# Check deployment status
az webapp deployment list-publishing-credentials --name textreader-app --resource-group textreader-rg

# Get credentials
az webapp deployment list-publishing-credentials --name textreader-app --resource-group textreader-rg \
  --query "{username: publishingUserName, password: publishingPassword}"
```

---

## Upgrade to Paid Tier (If Needed)

If you need more than 60 min/day:

```bash
# Upgrade to B1 Basic ($13/month)
az appservice plan update \
  --name textreader-free-plan \
  --resource-group textreader-rg \
  --sku B1

# Now you have:
# ✅ Unlimited compute
# ✅ Always-on
# ✅ No cold starts
```

---

## Cost Comparison

| Usage | FREE Tier | B1 Basic | Docker + ACR |
|-------|-----------|----------|--------------|
| Testing/Personal | ✅ Perfect | Overkill | Overkill |
| Low traffic (<1hr/day) | ✅ Perfect | Unnecessary | Unnecessary |
| Medium traffic | ❌ Too limited | ✅ Good | ✅ Good |
| Production | ❌ Not suitable | ✅ Good | ✅ Best |
| **Cost** | **$0** | **$13/mo** | **$18/mo** |

---

## Comparison with Other Free Options

| Platform | Cost | Compute Limit | Sleep | Cold Start |
|----------|------|---------------|-------|------------|
| **Azure FREE** | $0 | 60 min/day | 20 min idle | 10-20s |
| **Fly.io** | $0 | Unlimited* | Never | ~1s |
| **Render.com** | $0 | 750 hrs/mo | 15 min idle | ~30s |

*Fly.io: 3 shared VMs free, may have usage limits

---

## Recommendations

### Use Azure FREE tier if:
- ✅ You want to stay in Azure ecosystem
- ✅ Light usage (<60 min/day)
- ✅ Don't need always-on
- ✅ Testing/development

### Use Fly.io FREE tier if:
- ✅ Need unlimited compute
- ✅ Want faster cold starts
- ✅ Need always-on for free
- ✅ Don't mind non-Azure

### Use Azure B1 if:
- ✅ Production deployment
- ✅ Need always-on
- ✅ Can afford $13/month
- ✅ Want best reliability

---

## Security Note

The FREE tier app is just as secure as paid tiers:
- ✅ HTTPS included
- ✅ Authentication works
- ✅ Same security features
- ✅ Azure-managed infrastructure

Only difference is compute limits, not security.

---

## Ready to Deploy?

```bash
cd /home/david/Projects/TextReader
./deploy-free-tier.sh
```

**Estimated time**: 10-15 minutes  
**Cost**: $0.00  
**Result**: Live web app with authentication!

---

## Need Help?

- **Script issues**: Check logs with `az webapp log tail`
- **Git issues**: Verify credentials with `az webapp deployment list-publishing-credentials`
- **App issues**: Check Azure Portal → App Services → textreader-app
- **Questions**: See AZURE_DEPLOYMENT_GUIDE.md for detailed troubleshooting
