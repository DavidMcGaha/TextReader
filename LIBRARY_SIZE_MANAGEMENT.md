# Library Size Management

## Overview

TextReader now includes automatic library size management to prevent unlimited storage growth. This is especially important for cloud deployments where storage costs money.

## Features

✅ **Automatic Cleanup** - Deletes oldest files when library exceeds size limit  
✅ **Configurable Limit** - Default 500MB, adjustable in config  
✅ **Smart Deletion** - Removes oldest items first (by creation date)  
✅ **Full File Cleanup** - Deletes both audio files and metadata  
✅ **API Support** - Trigger cleanup via REST API  
✅ **CLI Command** - Manual cleanup with `textreader cleanup`

## Configuration

Located in `~/.textreader/config.json`:

```json
{
  "library": {
    "storage_path": "~/textreader/library",
    "metadata_path": "~/textreader/metadata.json",
    "max_total_size_mb": 500,
    "auto_cleanup": true
  }
}
```

### Settings

- **max_total_size_mb**: Maximum total library size in MB (default: 500)
- **auto_cleanup**: Automatically cleanup when adding new items (default: true)

## Usage

### Automatic Cleanup

When `auto_cleanup` is enabled (default), the library automatically checks size after each conversion:

```bash
textreader convert article.pdf
# If library exceeds 500MB, oldest files are automatically deleted
```

### Manual Cleanup

```bash
# Check status and cleanup if needed
textreader cleanup

# Force cleanup even if under limit
textreader cleanup --force
```

### Via API

```bash
# Check library stats
curl http://localhost:8000/api/library/stats

# Manual cleanup
curl -X POST http://localhost:8000/api/library/cleanup

# Force cleanup
curl -X POST "http://localhost:8000/api/library/cleanup?force=true"
```

## How It Works

1. **Size Check**: After adding items, total audio file size is calculated
2. **Threshold Check**: If total size > max_total_size_mb, cleanup is triggered
3. **Smart Deletion**: Items are sorted by creation date (oldest first)
4. **File Removal**: Audio files and metadata are deleted until under limit
5. **Logging**: All deletions are logged with item names and sizes

## Example Output

```bash
$ textreader cleanup

Library Storage Status

Current size: 547.3 MB / 500.0 MB (109.5%)
Total items: 45

⚠ Cleaning up old files...

✓ Cleanup complete

Deleted: 5 items
Freed: 52.8 MB
New size: 494.5 MB / 500.0 MB
```

## Cloud Deployment Considerations

### Azure Web App Service

For Azure deployments, consider:

- **B1 Basic**: 10GB storage included
- **Recommended limit**: 500MB (default) for frequently updated content
- **Adjust based on usage**: 
  - High turnover (daily reads): 300-500MB
  - Archive/reference: 1000-2000MB
  - Tight budget: 200-300MB

### Docker Storage

```bash
# Set via environment variable
docker run -e TEXTREADER_MAX_SIZE_MB=300 textreader

# Or in docker-compose.yml
environment:
  - LIBRARY_MAX_SIZE_MB=300
```

### Cost Optimization

```python
# For 100 articles/month at ~10MB each
# Without cleanup: 1000MB/month = $0.05/month
# With 500MB limit: 500MB max = $0.025/month (50% savings)
```

## Monitoring

### Check Library Status

```bash
# CLI
textreader list --stats

# API
curl http://localhost:8000/api/library/stats
```

**Response includes:**
```json
{
  "total_items": 42,
  "total_duration_seconds": 12450,
  "total_size_bytes": 523534234,
  "total_size_mb": 499.2,
  "max_size_mb": 500.0,
  "size_percentage": 99.8
}
```

## Disable Auto-Cleanup

If you prefer manual control:

```json
{
  "library": {
    "auto_cleanup": false,
    "max_total_size_mb": 500
  }
}
```

Then manually cleanup when needed:
```bash
textreader cleanup
```

## Advanced: Custom Size Limits

```bash
# Set via CLI
textreader config --set library.max_total_size_mb 1000

# Or edit config directly
nano ~/.textreader/config.json
```

## Troubleshooting

**Cleanup not triggering?**
- Check `auto_cleanup` is `true`
- Verify files actually exist on disk
- Check permissions on library directory

**Want to keep specific items?**
- Currently, cleanup uses creation date only
- Most recent items are preserved
- Future: Add "pinned" items feature

**Size calculation seems wrong?**
- Only counts audio files in metadata
- Orphaned files (not in metadata) don't count
- Run cleanup to sync

## Future Enhancements

- 🔄 Pin/protect important items from cleanup
- 📊 Cleanup history and statistics
- ⏰ Scheduled cleanup (time-based)
- 🎯 Smart cleanup (keep high-rated items)
- 📁 Per-tag size limits

---

**Questions?** Open an issue or check the documentation.
