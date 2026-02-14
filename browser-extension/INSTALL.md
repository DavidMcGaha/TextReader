# TextReader Browser Extension - Installation Guide

## Quick Start

### Chrome/Edge Installation

1. **Start TextReader Server**
   ```bash
   cd /path/to/TextReader
   source venv/bin/activate
   textreader serve
   ```

2. **Load Extension in Chrome**
   - Open Chrome and go to `chrome://extensions/`
   - Enable "Developer mode" (toggle in top-right corner)
   - Click "Load unpacked"
   - Navigate to and select the `browser-extension` folder
   - The TextReader icon should appear in your toolbar

3. **Configure Extension**
   - Click the TextReader icon in toolbar
   - Click "Settings" button
   - Verify API URL: `http://localhost:5000`
   - Click "Test Connection" (should show ✓ Connection successful!)
   - Click "Save Settings"

4. **Test Conversion**
   - Navigate to any article (try https://news.ycombinator.com)
   - Click an article to read
   - Click the TextReader extension icon
   - Review the extracted title
   - Click "Convert to Audio"
   - Check job status or view in TextReader dashboard

### Firefox Installation

1. **Start TextReader Server** (same as above)

2. **Prepare Firefox Manifest**
   ```bash
   cd browser-extension
   cp manifest-firefox.json manifest.json
   ```

3. **Load Extension in Firefox**
   - Open Firefox and go to `about:debugging#/runtime/this-firefox`
   - Click "Load Temporary Add-on"
   - Navigate to `browser-extension` folder
   - Select `manifest.json`

4. **Configure** (same as Chrome steps 3-4)

**Note**: Firefox temporary extensions are removed when Firefox restarts. For permanent installation, the extension needs to be packaged and signed by Mozilla.

## Testing

### Test Article Extraction

Good test sites:
- **Hacker News**: https://news.ycombinator.com (click any article)
- **Medium**: https://medium.com
- **Dev.to**: https://dev.to
- **Your own blog**: Any article with proper HTML structure

### Test Scenarios

1. **Basic Conversion**
   - Navigate to article
   - Click extension
   - Verify title extracted correctly
   - Click "Convert to Audio"
   - Should see success message with Job ID

2. **API Authentication**
   - Create API key: `textreader apikey create "Browser Extension"`
   - Copy the key (shown only once!)
   - Open extension settings
   - Paste API key
   - Test connection
   - Try conversion

3. **Different TTS Engines**
   - In popup, select "Local TTS (pyttsx3)"
   - Convert an article
   - Check if it uses local engine

4. **Error Handling**
   - Stop TextReader server
   - Try to convert
   - Should show connection error
   - Restart server
   - Click "Retry"

### Troubleshooting

**"Not connected" in footer**
- Check if TextReader server is running: `curl http://localhost:5000/api/health`
- Verify API URL in settings (no trailing slash)
- Check if port is correct (default: 5000)

**Article title not extracted**
- Some sites may not have standard article structure
- Manually edit the title in the popup
- URL will still be sent for server-side extraction

**Conversion fails**
- Check browser console (F12)
- Check TextReader server logs
- Verify API key if authentication is enabled
- Test API directly: 
  ```bash
  curl -X POST http://localhost:5000/api/webhook/convert \
    -H "Content-Type: application/json" \
    -d '{"type":"url","source":"https://example.com","title":"Test"}'
  ```

**Extension not loading**
- Check browser console for errors
- Verify all files are present
- Check manifest.json is valid JSON
- Try reloading the extension

## Development Mode

### Enable Detailed Logging

**Chrome:**
1. Go to `chrome://extensions/`
2. Click "service worker" under TextReader
3. Console will show detailed logs

**Firefox:**
1. Go to `about:debugging#/runtime/this-firefox`
2. Click "Inspect" under TextReader
3. Console tab shows logs

### File Changes

After editing extension files:
- **Chrome**: Click reload icon on extension card
- **Firefox**: Click "Reload" in debugging page

### Testing Content Script

1. Open any webpage
2. Open browser console (F12)
3. Type: `chrome.runtime.sendMessage({action: 'extractArticle'}, console.log)`
4. Should see extracted article data

## Architecture

```
┌─────────────────┐
│   Web Page      │
└────────┬────────┘
         │
         │ (Extract)
         ▼
┌─────────────────┐
│ Content Script  │ ◄── Detects article, extracts content
└────────┬────────┘
         │
         │ (Message)
         ▼
┌─────────────────┐
│  Popup UI       │ ◄── User clicks "Convert"
└────────┬────────┘
         │
         │ (Message)
         ▼
┌─────────────────┐
│ Background      │ ◄── Makes API call
│ Service Worker  │
└────────┬────────┘
         │
         │ (HTTP POST)
         ▼
┌─────────────────┐
│ TextReader API  │
│ /webhook/convert│
└────────┬────────┘
         │
         │ (Queue)
         ▼
┌─────────────────┐
│  Job Queue      │
└────────┬────────┘
         │
         │ (Process)
         ▼
┌─────────────────┐
│ Audio Generator │
└────────┬────────┘
         │
         │ (Store)
         ▼
┌─────────────────┐
│    Library      │
└─────────────────┘
```

## API Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/health` | GET | Check server status |
| `/api/webhook/convert` | POST | Queue conversion job |
| `/api/jobs/{id}` | GET | Check job status |

## Permissions Explained

- **activeTab**: Access current tab to extract article content
- **storage**: Save your settings (API URL, key, preferences)
- **scripting**: Inject content script to extract articles
- **host_permissions**: Connect to your TextReader server

**Privacy**: No data is sent anywhere except your configured TextReader server.

## Production Deployment

For production use:

1. **Update API URL**
   - Change from `localhost:5000` to your actual server URL
   - e.g., `https://textreader.yourserver.com`

2. **Enable Authentication**
   - Require API keys for webhook endpoint
   - Distribute keys to users

3. **Update Manifest**
   - Add your server domain to `host_permissions`
   - Update version number
   - Add better icons

4. **Package Extension**
   ```bash
   cd browser-extension
   zip -r textreader-extension.zip * -x "*.git*" -x "create-icons.sh"
   ```

5. **Submit to Store** (optional)
   - Chrome Web Store: https://chrome.google.com/webstore/devconsole
   - Firefox Add-ons: https://addons.mozilla.org/developers/

## Support

- Check TextReader main documentation
- Review browser console for errors
- Check server logs: `~/.textreader/textreader.log`
- Open issue on GitHub

Happy reading! 📖🎧
