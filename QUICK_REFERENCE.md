# Quick Reference

## Project Structure

```
slackMessage/
├── app/                           # Main application package
│   ├── __init__.py
│   ├── config.py                  # Environment configuration
│   ├── main.py                    # FastAPI app entry point
│   ├── storage.py                 # In-memory message queue
│   ├── routes/                    # REST API endpoints
│   │   ├── __init__.py
│   │   └── messages.py            # API route handlers
│   └── slack/                     # Slack integration
│       ├── __init__.py
│       ├── client.py              # Socket Mode client
│       ├── handler.py             # Event processor
│       └── models.py              # Data models
├── .env                           # Configuration (gitignored)
├── .env.example                   # Configuration template
├── .gitignore                     # Git ignore rules
├── .venv/                         # Virtual environment
├── CODE_WORKFLOW.md               # Technical architecture
├── README.md                      # Project overview
├── SETUP.md                       # Installation guide
├── pyproject.toml                 # Project metadata
└── requirements.txt               # Python dependencies
```

## Common Commands

### Setup

```bash
# Create virtual environment
python3.13 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy config template
cp .env.example .env
# Edit .env with your Slack tokens
```

### Running

```bash
# Production mode
fastapi run app/main.py

# Development mode (auto-reload)
fastapi dev app/main.py

# Specific port
fastapi run app/main.py --port 8001
```

### Testing

```bash
# Get recent messages
curl http://localhost:8000/messages

# Get specific count
curl http://localhost:8000/messages?limit=10

# Health check
curl http://localhost:8000/health

# All messages
curl http://localhost:8000/messages/all

# Channel filter
curl http://localhost:8000/messages/channel/C123456789

# Pretty print JSON
curl http://localhost:8000/messages | python3 -m json.tool
```

## Environment Variables

```env
SLACK_APP_TOKEN=xapp-...        # Socket Mode token (required)
SLACK_BOT_TOKEN=xoxb-...        # Bot token (required)
MAX_MESSAGES_STORED=200          # Queue capacity (default: 200)
LOG_LEVEL=INFO                   # Logging level (default: INFO)
```

## API Endpoints

| Method | Path                     | Purpose           |
| ------ | ------------------------ | ----------------- |
| GET    | `/health`                | Status check      |
| GET    | `/messages`              | Recent messages   |
| GET    | `/messages/all`          | All messages      |
| GET    | `/messages/channel/{id}` | Channel messages  |
| GET    | `/storage/status`        | Queue stats       |
| GET    | `/slack/status`          | Connection status |

**Query parameters:**

- `limit`: Number of messages (1-200, default: 50)

## Key Files Explained

### `app/config.py`

- Loads environment variables
- Uses Pydantic BaseSettings
- Validates required tokens

### `app/main.py`

- FastAPI application definition
- Lifespan context manager (startup/shutdown)
- Initializes Socket Mode client

### `app/slack/client.py`

- Wraps Slack SDK SocketModeClient
- Manages WebSocket connection
- Registers event listeners

### `app/slack/handler.py`

- Filters Slack events
- Validates message fields
- Normalizes data format

### `app/storage.py`

- Thread-safe message queue
- FIFO with auto-expiration
- In-memory (no persistence)

### `app/routes/messages.py`

- REST API endpoint handlers
- Returns JSON responses
- Accesses storage for data

## Troubleshooting

### Connection issues

```bash
# Check if server is running
curl http://localhost:8000/health

# Check logs for errors
# Look for "Connected to Slack Socket Mode" message
```

### Token errors

```bash
# Verify tokens in .env
grep SLACK_ .env

# Tokens should not have quotes
# xapp-... and xoxb-... only
```

### Port already in use

```bash
# Use different port
fastapi run app/main.py --port 8001

# Or find and kill process
lsof -i :8000
kill <PID>
```

### Messages not arriving

1. Check bot is invited to channel: `/invite @BotName`
2. Verify Event Subscriptions enabled
3. Check bot events subscribed: `message.channels`, `message.groups`, `message.im`, `message.mpim`
4. Check logs for "Processing events_api"

## Development Notes

### Adding features

1. Database persistence: Modify `storage.py`
2. Authentication: Add middleware in `main.py`
3. New endpoints: Add to `routes/messages.py`
4. New event types: Update `handler.py` filters

### Code organization

- Models: `app/slack/models.py`
- Configuration: `app/config.py`
- Slack integration: `app/slack/`
- API routes: `app/routes/`
- Core logic: `app/main.py`, `app/storage.py`

### Error handling

- All exceptions logged
- Socket Mode events always acknowledged (prevents duplicates)
- API returns appropriate HTTP status codes

## Production Checklist

- [ ] Set `LOG_LEVEL=WARNING`
- [ ] Use strong random tokens
- [ ] Add database for persistence
- [ ] Add authentication to API
- [ ] Add rate limiting
- [ ] Monitor error logs
- [ ] Setup alerting
- [ ] Use production ASGI server (gunicorn)
- [ ] Enable HTTPS
- [ ] Scale horizontally if needed

## Resources

- [Slack API Docs](https://api.slack.com)
- [Socket Mode Guide](https://api.slack.com/socket-mode)
- [FastAPI Docs](https://fastapi.tiangolo.com)
- [Python Slack SDK](https://slack.dev/python-slack-sdk)

## More Info

- **Architecture details:** See `CODE_WORKFLOW.md`
- **Installation help:** See `SETUP.md`
- **Project overview:** See `README.md`
