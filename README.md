# Medium RSS Monitor 🚀

Monitors Medium RSS feeds and sends notifications to Growl when new articles are published. Perfect for tracking your favorite Medium authors or your own publications.

![Python Version](https://img.shields.io/badge/python-3.9+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-production--ready-brightgreen)

## ✨ Features

- **🔔 Real-time Notifications**: Get Growl notifications for new Medium articles
- **📊 Persistent Storage**: Redis-backed storage with file fallback
- **🔄 Smart Detection**: Prevents duplicate notifications
- **⚙️ Configurable**: Easy setup via environment variables
- **🐳 Docker Support**: Ready for containerized deployment
- **📈 Stats Tracking**: Monitor performance and article counts
- **🛡️ Robust Error Handling**: Graceful degradation and retry logic

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Redis (optional, for persistent storage)
- Growl notification server

### Installation

1. **Clone and setup**:
   ```bash
   git clone https://github.com/cumulus13/medium-monitor
   cd medium-monitor
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your Medium username
   ```

4. **Run the monitor**:
   ```bash
   python monitor.py cumulus13
   ```
   Or using environment variable:
   ```bash
   export MEDIUM_USERNAME=cumulus13
   python monitor.py
   ```

## ⚙️ Configuration

### Environment Variables (.env)

```env
# Required
MEDIUM_USERNAME=your_medium_username

# Optional - RSS2JSON API key (get from https://rss2json.com)
RSS2JSON_API_KEY=your_api_key_here

# Optional - Growl notifications
GROWL_SERVER=localhost
GROWL_PORT=23053
GROWL_PASSWORD=your_growl_password
GROWL_APP_NAME=Medium Monitor

# Optional - Storage
REDIS_URL=redis://localhost:6379/0
CHECK_INTERVAL_MINUTES=5
```

### Command Line Arguments

```bash
# Monitor specific user
python monitor.py username

# Use environment variable
python monitor.py

# Run with custom check interval (overrides .env)
CHECK_INTERVAL_MINUTES=2 python monitor.py username
```

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# 1. Configure .env file
cp .env.example .env
# Edit .env with your settings

# 2. Start services
docker-compose up -d

# 3. View logs
docker-compose logs -f medium-monitor

# 4. Stop services
docker-compose down
```

### Manual Docker

```bash
# Build image
docker build -t medium-monitor .

# Run container
docker run -d \
  --name medium-monitor \
  --env-file .env \
  -v ./data:/app/data \
  medium-monitor
```

## 📊 Storage Options

### Redis (Recommended)
- Persistent storage
- Fast lookups
- Automatic cleanup of old articles

```bash
# Start Redis
docker run -d -p 6379:6379 --name redis redis:7-alpine
```

### File Storage (Fallback)
- JSON-based storage in `~/.medium_monitor/articles.json`
- No external dependencies
- Suitable for single instances

## 🔔 Notification Setup

### Growl Configuration

1. **Install Growl** on your notification server
2. **Configure password** (optional but recommended)
3. **Update `.env`** with your Growl server details

### Supported Notification Types
- **New Article**: When a new Medium article is detected
- **Monitor Status**: System updates (startup, shutdown, periodic stats)

## 🏗️ Project Structure

```
medium-monitor/
├── config.py          # Configuration management
├── monitor.py         # Main monitoring script
├── notifier.py        # Growl notification handlers
├── storage.py         # Data persistence (Redis/File)
├── requirements.txt   # Python dependencies
├── .env.example       # Environment template
├── docker-compose.yml # Container orchestration
├── Dockerfile         # Container definition
└── data/              # Persistent data storage
```

## 🧪 Testing

### Manual Test
```bash
# Test RSS feed fetching
curl "https://api.rss2json.com/v1/api.json?rss_url=https://medium.com/feed/@username"

# Test Growl connection
python -c "from notifier import notifier; notifier.send_system_notification('Test', 'Hello from Medium Monitor!')"
```

### Check Storage Status
```bash
# Connect to Redis
redis-cli
> KEYS "article:*"
> ZCARD "article_index"
```

## 📈 Monitoring & Logs

### Log Files
- Location: `~/.medium_monitor/medium_monitor.log`
- Rotation: Daily
- Retention: 7 days

### Example Log Output
```
2026-01-17 06:08:47.611 | INFO | Starting Medium RSS Monitor for @cumulus13
2026-01-17 06:08:47.616 | DEBUG | Growl notification sent
2026-01-17 06:08:48.545 | INFO | New article found: Python vs Java...
```

### Statistics
The application tracks:
- Total checks performed
- New articles found
- Error counts
- System uptime

## 🔧 Troubleshooting

### Common Issues

1. **Redis connection failed**
   ```bash
   # Check Redis is running
   redis-cli ping
   
   # Update REDIS_URL in .env
   REDIS_URL=redis://localhost:6379/0
   ```

2. **Growl notifications not working**
   ```bash
   # Test Growl server connectivity
   telnet localhost 23053
   
   # Check Growl password in .env
   ```

3. **No new articles detected**
   ```bash
   # Check RSS feed directly
   curl "https://medium.com/feed/@username"
   
   # Verify username spelling
   ```

4. **Duplicate notifications**
   ```bash
   # Clear storage
   redis-cli FLUSHALL
   # or delete ~/.medium_monitor/articles.json
   ```

### Debug Mode
Enable verbose logging:
```python
# In config.py, change log level
logger.add("medium_monitor.log", level="DEBUG")
```

## 🔒 Security Notes

- **API Keys**: Keep RSS2JSON API keys secure
- **Growl Passwords**: Use strong passwords for Growl
- **Redis Security**: Set Redis passwords in production
- **Environment Variables**: Never commit `.env` to version control

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 👤 Author
        
[Hadi Cahyadi](mailto:cumulus13@gmail.com)
    

[![Buy Me a Coffee](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)](https://www.buymeacoffee.com/cumulus13)

[![Donate via Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/cumulus13)
 
[Support me on Patreon](https://www.patreon.com/cumulus13)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 🐛 Issue Tracking

Found a bug? Please create an issue with:
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment details

## 📚 API Reference

### RSS2JSON API
- URL: `https://api.rss2json.com/v1/api.json`
- Parameters: `rss_url`, `api_key` (optional)
- Rate Limits: 10,000 requests/day (with API key)

### Medium RSS Feed
- URL: `https://medium.com/feed/@username`
- Format: RSS 2.0
- Update Frequency: Real-time

### Internal Endpoints (for monitoring)
```bash
# Check application health
curl http://localhost:8080/health  # If health endpoint added

# Get statistics
curl http://localhost:8080/stats   # If stats endpoint added
```

## 🚀 Performance Tips

- **Redis Cache**: Use Redis for better performance with multiple users
- **Check Interval**: Adjust based on needs (default: 5 minutes)
- **Batch Processing**: For monitoring multiple users, modify the code to batch requests
- **Connection Pooling**: Redis connection is pooled by default

## 🔗 Useful Links

- [RSS2JSON API](https://rss2json.com)
- [Growl Documentation](http://growl.info/documentation)
- [Redis Documentation](https://redis.io/documentation)

## 🌟 Support

If you find this project useful, please consider:
- Starring the repository ⭐
- Reporting issues 🐛
- Contributing improvements 🔧
- Sharing with others 📢

---

**Happy Monitoring!** 🎉 Track your favorite Medium authors without constantly refreshing your feed.