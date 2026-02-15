# Future Deployments to Azure

Your TextReader app is deployed to Azure at: **https://textreader.azurewebsites.net**

This guide shows how to deploy updates when you make code changes.

---

## Quick Deployment (ZIP Method)

This is the simplest way to deploy updates to your existing Azure Web App.

### Steps

```bash
# 1. Go to project directory
cd /home/david/Projects/TextReader

# 2. Create deployment ZIP (excludes venv, git, tests)
zip -r deploy.zip . -x "venv/*" -x ".git/*" -x "tests/*" -x "*.pyc" -x "__pycache__/*"

# 3. Deploy to Azure
az webapp deployment source config-zip \
  --name textreader \
  --resource-group Default-Web-WestUS \
  --src deploy.zip

# 4. Restart app (optional, usually automatic)
az webapp restart \
  --name textreader \
  --resource-group Default-Web-WestUS
```

**Time**: 5-10 minutes

---

## What Gets Deployed

The ZIP deployment includes:
- ✅ All Python code (`textreader/` directory)
- ✅ `requirements.txt` (dependencies)
- ✅ `setup.py` (package configuration)
- ✅ Configuration files
- ❌ `venv/` (excluded - Azure creates its own)
- ❌ `.git/` (excluded - not needed)
- ❌ `tests/` (excluded - not needed in production)

---

## Deployment Process

When you deploy:

1. **Upload**: ZIP file uploads to Azure
2. **Extract**: Azure extracts your code
3. **Install**: Azure runs `pip install -r requirements.txt`
4. **Start**: Azure starts app with uvicorn command
5. **Health Check**: Azure verifies app is running

---

## Current Configuration

Your app is configured with:

- **Resource Group**: `Default-Web-WestUS`
- **App Name**: `textreader`
- **Runtime**: Python 3.11
- **Startup Command**: `python -m uvicorn textreader.web.app:app --host 0.0.0.0 --port 8000`
- **Authentication**: Enabled (username: admin)
- **Library Cleanup**: 500MB limit, auto-cleanup enabled

---

## Useful Commands

### View Live Logs

```bash
az webapp log tail \
  --name textreader \
  --resource-group Default-Web-WestUS
```

Press `Ctrl+C` to stop viewing logs.

### Check App Status

```bash
az webapp show \
  --name textreader \
  --resource-group Default-Web-WestUS \
  --query "{name:name,state:state,defaultHostName:defaultHostName}"
```

### Restart App

```bash
az webapp restart \
  --name textreader \
  --resource-group Default-Web-WestUS
```

### Stop App (to save resources)

```bash
az webapp stop \
  --name textreader \
  --resource-group Default-Web-WestUS
```

### Start App (after stopping)

```bash
az webapp start \
  --name textreader \
  --resource-group Default-Web-WestUS
```

### Test Health Endpoint

```bash
curl https://textreader.azurewebsites.net/api/health
```

Should return: `{"status":"healthy"}`

---

## Updating Configuration

### Change Authentication Password

```bash
az webapp config appsettings set \
  --name textreader \
  --resource-group Default-Web-WestUS \
  --settings AUTH_PASSWORD="YourNewPassword123!"

az webapp restart --name textreader --resource-group Default-Web-WestUS
```

### Change Library Size Limit

```bash
az webapp config appsettings set \
  --name textreader \
  --resource-group Default-Web-WestUS \
  --settings LIBRARY_MAX_SIZE_MB=1000

az webapp restart --name textreader --resource-group Default-Web-WestUS
```

### View Current Settings

```bash
az webapp config appsettings list \
  --name textreader \
  --resource-group Default-Web-WestUS \
  --output table
```

---

## Troubleshooting

### App Won't Start After Deployment

1. **Check logs**:
   ```bash
   az webapp log tail --name textreader --resource-group Default-Web-WestUS
   ```

2. **Look for Python errors** (ImportError, ModuleNotFoundError, etc.)

3. **Verify startup command**:
   ```bash
   az webapp config show \
     --name textreader \
     --resource-group Default-Web-WestUS \
     --query "{startupCommand:appCommandLine}"
   ```

### "Authentication Failed" Errors

If you see authentication errors during deployment, use ZIP deployment (shown above) instead of Git deployment.

### Deployment Stuck on "Starting Site"

- This usually means the app is crashing on startup
- Check logs with `az webapp log tail`
- Verify dependencies in `requirements.txt`
- Ensure startup command is correct

### Site Returns 502/503 Error

- App is likely crashed or starting up
- Wait 30-60 seconds for cold start
- Check logs for errors
- Restart app if needed

---

## Adding New Dependencies

If you add new Python packages:

1. **Add to requirements.txt**:
   ```bash
   echo "new-package>=1.0.0" >> requirements.txt
   ```

2. **Deploy** (follows normal deployment process):
   ```bash
   zip -r deploy.zip . -x "venv/*" -x ".git/*" -x "tests/*" -x "*.pyc"
   az webapp deployment source config-zip \
     --name textreader \
     --resource-group Default-Web-WestUS \
     --src deploy.zip
   ```

Azure will automatically install the new packages.

---

## Performance Tips

### Cold Starts

Your app may sleep after idle time. First request after sleeping takes 10-20 seconds.

**To keep app awake**, set up a ping service:
- Use [UptimeRobot](https://uptimerobot.com) (free)
- Ping `https://textreader.azurewebsites.net/api/health` every 5 minutes

### Logs

Logs are automatically rotated. To keep logs minimal:
- Only log errors in production
- Use `INFO` level or higher

---

## Backup & Rollback

### Download Current Code

```bash
# Get deployment package
az webapp download \
  --name textreader \
  --resource-group Default-Web-WestUS
```

### Rollback to Previous Deployment

Azure keeps deployment history. To see previous deployments:

```bash
az webapp deployment list \
  --name textreader \
  --resource-group Default-Web-WestUS \
  --output table
```

---

## Security

### Current Security Features

- ✅ HTTPS enforced automatically
- ✅ Authentication enabled (HTTP Basic Auth)
- ✅ Azure-managed SSL certificate
- ✅ Credentials stored in Azure environment variables

### Best Practices

1. **Don't commit passwords** to Git
2. **Use environment variables** for secrets
3. **Rotate passwords regularly**
4. **Monitor logs** for suspicious activity

---

## Getting Help

### View All Commands

```bash
az webapp --help
```

### Azure Documentation

- [Azure App Service Docs](https://docs.microsoft.com/azure/app-service/)
- [Python on Azure](https://docs.microsoft.com/azure/app-service/quickstart-python)

### Quick Support

If something breaks:
1. Check logs: `az webapp log tail ...`
2. Verify status: `az webapp show ...`
3. Restart app: `az webapp restart ...`
4. Test health: `curl https://textreader.azurewebsites.net/api/health`

---

## Summary

**To deploy updates**:
```bash
cd /home/david/Projects/TextReader
zip -r deploy.zip . -x "venv/*" -x ".git/*" -x "tests/*" -x "*.pyc"
az webapp deployment source config-zip --name textreader --resource-group Default-Web-WestUS --src deploy.zip
```

**Your live app**: https://textreader.azurewebsites.net

**That's it!** 🚀
