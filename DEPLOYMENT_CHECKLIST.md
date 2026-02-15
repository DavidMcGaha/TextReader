# Azure Deployment Checklist

## Prerequisites ✅

- [ ] Azure account created (https://azure.com/free)
- [ ] Azure CLI installed
- [ ] Docker installed and running
- [ ] Logged into Azure (`az login`)

## Deployment Steps

### Option 1: Automated (Recommended)

- [ ] Edit `deploy-to-azure.sh` and change the password
- [ ] Run `./deploy-to-azure.sh`
- [ ] Wait 10-15 minutes
- [ ] Test the app URL provided at the end

### Option 2: Manual

- [ ] Create resource group
- [ ] Create Azure Container Registry
- [ ] Build Docker image
- [ ] Push to ACR
- [ ] Create App Service Plan
- [ ] Create Web App
- [ ] Configure authentication
- [ ] Test deployment

## After Deployment

- [ ] Test health endpoint: `curl https://YOUR-APP.azurewebsites.net/health`
- [ ] Test with authentication: `curl -u admin:password https://YOUR-APP.azurewebsites.net/api/library`
- [ ] Change default password if you forgot to earlier
- [ ] Bookmark your app URL
- [ ] Set up monitoring (optional)

## Verification

Your app should be accessible at:
- Health: `https://textreader-app.azurewebsites.net/health`
- API Docs: `https://textreader-app.azurewebsites.net/docs`
- Library: `https://textreader-app.azurewebsites.net/api/library` (requires auth)

## Troubleshooting

If something goes wrong:

1. Check logs: `az webapp log tail --name textreader-app --resource-group textreader-rg`
2. Verify app is running: `az webapp show --name textreader-app --resource-group textreader-rg`
3. Check container logs in Azure Portal
4. Verify ACR credentials
5. See AZURE_DEPLOYMENT_GUIDE.md for detailed troubleshooting

## Cost Monitoring

Monitor your costs in Azure Portal:
- Go to Cost Management + Billing
- Check "Cost analysis"
- Expected: ~$18/month

## Cleanup (Optional)

To delete everything and stop charges:
```bash
az group delete --name textreader-rg --yes
```

---

**Need help?** See:
- AZURE_DEPLOYMENT_GUIDE.md - Complete step-by-step
- AZURE_QUICK_START.md - Quick reference
- AUTHENTICATION.md - Security setup
