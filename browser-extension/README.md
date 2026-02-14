# TextReader Browser Extension

Convert web articles to audio with one click!

## Features

- **One-Click Conversion**: Convert any web article to audio directly from your browser
- **Smart Article Detection**: Automatically extracts article content from web pages
- **Multiple TTS Engines**: Choose between Google TTS (gtts) or local TTS (pyttsx3)
- **API Integration**: Seamlessly connects to your TextReader server
- **Job Tracking**: Monitor conversion status via the API
- **Cross-Browser**: Compatible with Chrome and Firefox

## Installation

### For Chrome/Edge

1. Open Chrome/Edge and navigate to `chrome://extensions/`
2. Enable "Developer mode" (toggle in top right)
3. Click "Load unpacked"
4. Select the `browser-extension` folder
5. The TextReader extension icon should appear in your toolbar

### For Firefox

1. Open Firefox and navigate to `about:debugging#/runtime/this-firefox`
2. Click "Load Temporary Add-on"
3. Navigate to the `browser-extension` folder and select `manifest.json`
4. The extension will be loaded temporarily (for permanent installation, the extension needs to be signed)

## Setup

1. **Start TextReader Server**
   ```bash
   textreader serve
   ```
   The server should be running at `http://localhost:5000`

2. **Configure Extension**
   - Click the TextReader extension icon
   - Click "Settings"
   - Enter your API URL (default: `http://localhost:5000`)
   - (Optional) Enter your API key if authentication is enabled
   - Click "Test Connection" to verify
   - Click "Save Settings"

## Usage

### Convert Current Article

1. Navigate to any web article
2. Click the TextReader extension icon
3. Review/edit the article title
4. Select your preferred TTS engine
5. Click "Convert to Audio"
6. The article will be queued for conversion
7. You can view the job status by clicking the link

### Settings

Access settings by clicking "Settings" in the popup or right-click the extension icon → "Options"

**Available Settings:**
- **API URL**: Your TextReader server URL
- **API Key**: Optional authentication key
- **Default TTS Engine**: Choose gtts or pyttsx3
- **Auto-detect Articles**: Show badge when article is detected

## How It Works

```
Web Page → Content Script → Extract Article → Background Worker
                                                      ↓
                                              Send to Webhook API
                                                      ↓
                                              TextReader Job Queue
                                                      ↓
                                              Audio Conversion
                                                      ↓
                                              Available in Library
```

## Article Extraction

The extension uses smart content extraction to identify and extract article content:

- Detects `<article>` tags and semantic HTML
- Extracts title, author, publish date
- Removes ads, navigation, and clutter
- Falls back to main content if article tags not found
- Validates likely articles vs. non-article pages

## API Integration

The extension communicates with your TextReader server via the webhook API:

**Endpoint**: `POST /api/webhook/convert`

**Payload**:
```json
{
  "type": "url",
  "source": "https://example.com/article",
  "title": "Article Title",
  "engine": "gtts",
  "metadata": {
    "author": "Author Name",
    "published_date": "2024-01-01",
    "excerpt": "Article summary..."
  }
}
```

## Browser Permissions

The extension requires the following permissions:

- **activeTab**: To extract content from the current tab
- **storage**: To save your settings
- **scripting**: To inject content scripts
- **host_permissions**: To communicate with your TextReader server (localhost by default)

## Troubleshooting

### Extension Not Connecting

1. Verify TextReader server is running: `curl http://localhost:5000/api/health`
2. Check API URL in settings (no trailing slash)
3. Check browser console for errors
4. Verify API key if authentication is enabled

### Article Not Extracting

1. Some pages may not have proper article structure
2. Try editing the title manually
3. The URL will still be sent for conversion
4. TextReader will attempt to extract content server-side

### Conversion Fails

1. Check TextReader server logs
2. Verify the URL is accessible from your server
3. Check job status via the API or web dashboard

## Development

### File Structure

```
browser-extension/
├── manifest.json           # Extension manifest (Chrome V3)
├── popup.html             # Main popup UI
├── options.html           # Settings page
├── icons/                 # Extension icons
│   ├── icon16.png
│   ├── icon32.png
│   ├── icon48.png
│   └── icon128.png
├── scripts/
│   ├── content.js        # Content script (article extraction)
│   ├── background.js     # Service worker (API calls)
│   ├── popup.js          # Popup logic
│   └── options.js        # Settings logic
└── styles/
    ├── popup.css         # Popup styles
    └── options.css       # Settings styles
```

### Testing

1. Load the extension in developer mode
2. Open browser console (F12) and navigate to the extension
3. Check for errors in the service worker and content script
4. Test on various websites (news sites, blogs, documentation)

### Debugging

- **Service Worker**: `chrome://extensions/` → Click "service worker" under extension
- **Content Script**: F12 on any webpage → Console
- **Popup**: Right-click popup → Inspect

## Icons

The extension currently uses placeholder icons. To add custom icons:

1. Create PNG files in the following sizes:
   - 16x16 (toolbar)
   - 32x32 (toolbar @2x)
   - 48x48 (extension management)
   - 128x128 (Chrome Web Store)

2. Place them in the `icons/` folder

3. Icons should be simple and recognizable
   - Suggested: Book/headphones combination
   - Use TextReader brand colors: #667eea, #764ba2

## Future Enhancements

- [ ] Batch conversion support
- [ ] Custom article selection (highlight text)
- [ ] Keyboard shortcuts
- [ ] Context menu integration
- [ ] Reading list management
- [ ] Offline queue
- [ ] Progress notifications
- [ ] Audio preview

## License

Same as TextReader main project

## Support

For issues or questions:
1. Check TextReader server logs
2. Review browser console for errors
3. Open an issue on GitHub
