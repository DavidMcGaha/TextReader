# TextReader - Quick Start Guide

**Version**: 1.0.0  
**Last Updated**: February 14, 2026

---

## 📖 What is TextReader?

TextReader is a comprehensive text-to-audio platform that converts articles, books, and documents into high-quality audio files. Listen to your reading list on any device, anywhere.

### Key Features
- 🎧 Convert text, URLs, PDFs, EPUBs to audio
- 🔄 Automatic RSS feed monitoring
- 📁 File watcher for zero-touch conversion
- 🌐 Browser extension for one-click saving
- 📱 Cross-device sync (Linux, Windows, Android)
- 🚀 Webhook API for integrations

---

## 🚀 Quick Start (5 minutes)

### 1. Installation

```bash
# Clone repository
git clone https://github.com/yourusername/textreader.git
cd textreader

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install
pip install -e .
```

### 2. Convert Your First Article

```bash
# Convert a web article
textreader convert https://example.com/article

# Convert with specific TTS engine
textreader convert https://example.com/article --engine gtts

# Convert local PDF
textreader convert document.pdf --title "My Document"
```

### 3. Listen

```bash
# Play most recent
textreader play

# List your library
textreader list

# Play specific item
textreader play <id>
```

---

## 🎯 Common Use Cases

### Use Case 1: Daily News Digest

**Setup RSS feeds for automatic conversion**:

```bash
# Subscribe to feeds
textreader feeds add https://news.site.com/feed --title "Tech News"
textreader feeds add https://blog.example.com/rss --title "Dev Blog"

# Start server (feeds auto-check in background)
textreader serve
```

Articles are automatically converted as they appear!

---

### Use Case 2: Research Paper Library

**Auto-convert PDFs dropped in a folder**:

```bash
# Start watching your Downloads folder
textreader watch start ~/Downloads

# Drop PDFs → Automatic conversion → Added to library
```

---

### Use Case 3: Read-It-Later Workflow

**Install browser extension**:

1. Load extension in Chrome (`chrome://extensions/`)
2. Configure API URL in settings
3. Click extension icon on any article
4. Audio is queued for conversion

Listen later on your commute!

---

### Use Case 4: Batch Processing

**Convert multiple articles at once**:

```bash
# Create URLs file
cat > reading-list.txt << 'EOF'
https://article1.com
https://article2.com
https://article3.com
EOF

# Batch convert
textreader batch reading-list.txt

# All articles converted concurrently!
```

---

## 💡 Essential Commands

### Conversion
```bash
# URL to audio
textreader convert https://example.com/article

# Direct text
textreader convert --text "Hello world, this is a test."

# From stdin
cat article.md | textreader convert -

# File (PDF, EPUB, TXT, MD, HTML)
textreader convert document.pdf
```

### Library Management
```bash
# List all
textreader list

# Search
textreader list --search "python"

# Filter by tag
textreader list --tag "articles"

# Statistics
textreader list --stats
```

### Playback
```bash
# Play most recent
textreader play

# Play by ID
textreader play abc123

# Search and play
textreader play --search "tutorial"
```

### Automation
```bash
# RSS feeds
textreader feeds add <url>
textreader feeds list
textreader feeds check --all

# File watcher
textreader watch start ~/Downloads
textreader watch status

# API keys
textreader apikey create "My App"
textreader apikey list
```

### Server
```bash
# Start web server + API
textreader serve

# Access:
# - API: http://localhost:5000/docs
# - Dashboard: http://localhost:5000
```

---

## 🔧 Configuration

Configuration is stored in `~/.textreader/config.json`.

### Quick Config
```bash
# Show current config
textreader config --show

# Change TTS engine
textreader config --set tts.engine gtts

# Change output directory
textreader config --set library.storage_path ~/my-audio
```

### Common Settings
```json
{
  "tts": {
    "engine": "gtts",
    "rate": 150,
    "volume": 1.0
  },
  "audio": {
    "format": "mp3",
    "bitrate": "128k"
  },
  "library": {
    "storage_path": "~/textreader/library"
  }
}
```

---

## 🌐 Web API

### Start Server
```bash
textreader serve
```

### API Documentation
Visit `http://localhost:5000/docs` for interactive API documentation.

### Quick API Examples

**Convert via webhook**:
```bash
# Create API key
KEY=$(textreader apikey create "My App" | grep "tr_" | awk '{print $NF}')

# Queue conversion
curl -X POST http://localhost:5000/api/webhook/convert \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "url",
    "source": "https://example.com/article",
    "title": "My Article"
  }'
```

**Check job status**:
```bash
curl http://localhost:5000/api/jobs/<job_id>
```

---

## 🔄 Cross-Device Sync

### Register Devices
```bash
# On your desktop
textreader sync device register \
  --name "MyLaptop" \
  --type desktop

# On your phone (via Termux)
textreader sync device register \
  --name "MyPhone" \
  --type mobile
```

### Sync Library
```bash
# Push to device
textreader sync push <device_id>

# Pull from device
textreader sync pull <device_id>
```

---

## 🎨 Browser Extension

### Chrome Installation
1. Open `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select `browser-extension` folder

### Usage
1. Navigate to any article
2. Click TextReader icon
3. Review title (edit if needed)
4. Click "Convert to Audio"
5. Done! Audio queued for conversion

### Configure
- Click "Settings" in popup
- Enter API URL: `http://localhost:5000`
- (Optional) Enter API key
- Click "Save Settings"

---

## 🐛 Troubleshooting

### Conversion Fails
```bash
# Check logs
tail -f ~/.textreader/textreader.log

# Verify dependencies
pip list | grep -E "gtts|pyttsx3|pydub"

# Test TTS engines
textreader convert --text "test" --engine gtts
textreader convert --text "test" --engine pyttsx3
```

### Server Won't Start
```bash
# Check if port is in use
lsof -i :5000

# Use different port
textreader config --set web.port 8000
textreader serve
```

### Audio Won't Play
```bash
# Check pygame
pip install pygame

# Verify audio file exists
ls ~/textreader/library/

# Check file format
file ~/textreader/library/*.mp3
```

---

## 📚 Advanced Features

### Custom Workflows

**Zapier Integration**:
```bash
# Create webhook URL
textreader apikey create "Zapier"

# Use webhook in Zapier:
# POST http://localhost:5000/api/webhook/convert
```

**IFTTT Integration**:
```bash
# Same webhook approach
# Trigger: New RSS item
# Action: POST to TextReader webhook
```

### Cron Jobs
```bash
# Check feeds every hour
0 * * * * /path/to/venv/bin/textreader feeds check --all

# Clean old jobs daily
0 2 * * * find ~/.textreader/jobs -mtime +7 -delete
```

---

## 💡 Tips & Tricks

1. **Batch Convert Bookmarks**: Export browser bookmarks → Feed URLs to batch command
2. **Audio Chapters**: Long books auto-split into chapters
3. **Resume Anywhere**: Playback position syncs across devices
4. **Tag Everything**: Use tags for organization (work, personal, urgent)
5. **Smart Feeds**: Subscribe to arXiv, Medium tags, subreddit RSS
6. **Mobile Listening**: Sync to Android device via Termux
7. **Quality vs Speed**: gtts = better quality, pyttsx3 = faster/offline

---

## 🆘 Getting Help

- **Documentation**: Check `README.md` and `PROJECT_STATUS.md`
- **Logs**: `~/.textreader/textreader.log`
- **API Docs**: `http://localhost:5000/docs` (when server running)
- **GitHub Issues**: Report bugs or request features

---

## 🎓 Next Steps

1. ✅ Complete this quick start guide
2. 📖 Read through `PROJECT_STATUS.md` for all features
3. 🔌 Try browser extension
4. 🤖 Set up RSS feeds for your interests
5. 📱 Set up sync for mobile listening
6. 🔗 Integrate with your workflow (Zapier, IFTTT, etc.)

---

**Happy listening! 🎧**
