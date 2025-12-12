# Slack Message Receiver

A lightweight, production-ready FastAPI application that receives real-time Slack messages using Socket Mode and exposes them via REST API endpoints.

## Features

- **Real-time message reception** via Slack Socket Mode (WebSocket)
- **Zero polling overhead** - events pushed directly to your app
- **No firewall issues** - outbound connection only
- **Thread-safe storage** - in-memory FIFO queue (max 200 messages)
- **Clean REST API** - simple endpoints to retrieve messages
- **Minimal dependencies** - FastAPI + Slack SDK only
- **Production-ready** - proper error handling and logging

## Quick Start

### Prerequisites

- Python 3.13+
- Slack App with Socket Mode enabled
- `xapp-` token (App-Level Token)
- `xoxb-` token (Bot User OAuth Token)

### Installation

1. **Clone and setup:**

```bash
git clone <repo>
cd slackMessage
python -m venv .venv
source .venv/bin/activate
```

2. **Install dependencies:**

```bash
pip install -r requirements.txt
```

3. **Configure tokens:**

```bash
cp .env.example .env
# Edit .env with your Slack tokens
```

4. **Run:**

```bash
fastapi run app/main.py
```

Server runs at `http://localhost:8000`

## API Endpoints

| Endpoint                 | Method | Description                    |
| ------------------------ | ------ | ------------------------------ |
| `/health`                | GET    | App status & Slack connection  |
| `/messages`              | GET    | Last N messages (default 50)   |
| `/messages/all`          | GET    | All stored messages            |
| `/messages/channel/{id}` | GET    | Messages from specific channel |
| `/storage/status`        | GET    | Queue capacity & usage         |
| `/slack/status`          | GET    | Socket Mode connection details |

### Example Requests

```bash
# Get last 20 messages
curl http://localhost:8000/messages?limit=20

# Get all messages
curl http://localhost:8000/messages/all

# Check health
curl http://localhost:8000/health

# Get channel messages
curl http://localhost:8000/messages/channel/C123456789
```

## Architecture

```
Slack Channel
    ↓
Socket Mode WebSocket
    ↓
SlackSocketModeClient (async listener)
    ↓
EventHandler (filter + validate)
    ↓
MessageStorage (thread-safe deque)
    ↓
FastAPI Routes (REST API)
```

## Project Structure

```
slackMessage/
├── app/
│   ├── config.py              # Settings & env loading
│   ├── main.py                # FastAPI app & lifespan
│   ├── storage.py             # In-memory message queue
│   ├── routes/
│   │   └── messages.py        # REST API endpoints
│   └── slack/
│       ├── client.py          # Socket Mode client
│       ├── handler.py         # Event processing
│       └── models.py          # Data classes
├── .env.example               # Config template
├── .gitignore                 # Git ignore rules
├── pyproject.toml             # Project metadata
├── requirements.txt           # Dependencies
└── README.md                  # This file
```

## Configuration

Create `.env` file:

```env
SLACK_APP_TOKEN=xapp-1-XXXXXXXXXXXXX
SLACK_BOT_TOKEN=xoxb-XXXXXXXXXXXXX
MAX_MESSAGES_STORED=200
LOG_LEVEL=INFO
```

## How It Works

1. **Startup**: FastAPI lifespan opens Socket Mode WebSocket connection
2. **Connection**: Slack authenticates using `xapp-` token
3. **Event arrival**: Slack pushes message event through WebSocket
4. **Processing**: EventHandler validates and normalizes message
5. **Storage**: Message added to thread-safe deque
6. **Acknowledgment**: Sent back to Slack immediately
7. **API access**: Messages available via REST endpoints

For detailed technical breakdown, see [CODE_WORKFLOW.md](CODE_WORKFLOW.md).

## Message Storage

- **Capacity**: 200 messages (configurable)
- **Type**: FIFO queue (auto-expires old messages when full)
- **Thread-safe**: Safe concurrent reads/writes
- **In-memory**: No persistence between restarts

## Slack App Setup

1. Create app at [api.slack.com/apps](https://api.slack.com/apps)
2. **Socket Mode**:
   - Enable "Socket Mode"
   - Generate "App-Level Token" (xapp-) with `connections:write`
3. **OAuth & Permissions**:
   - Add scopes: `channels:history`, `channels:read`, `groups:history`, `groups:read`, `im:history`
   - Install to workspace
   - Copy Bot User OAuth Token (xoxb-)
4. **Event Subscriptions**:
   - Enable Events
   - Subscribe to bot events: `message.channels`, `message.groups`, `message.im`, `message.mpim`

## Development

### Run with auto-reload:

```bash
fastapi dev app/main.py
```

### Check logs:

```bash
fastapi run app/main.py
# Logs show Socket Mode events in real-time
```

### API documentation:

- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Dependencies

- **fastapi** - Web framework
- **uvicorn** - ASGI server
- **slack-sdk** - Slack API client
- **pydantic** - Data validation
- **pydantic-settings** - Configuration management
- **python-dotenv** - `.env` file loading

## Error Handling

- **Connection errors**: Logged, connection retries on next startup
- **Event processing errors**: Logged, still acknowledged to Slack (prevents duplicate attempts)
- **API errors**: Standard HTTP status codes

## Production Considerations

- Messages stored in-memory only (consider database for persistence)
- Single instance only (consider load balancer for scaling)
- No authentication on API endpoints (add if needed)
- Rate limiting not implemented (add if needed)

## License

MIT

## Support

For issues or questions, check:

- [CODE_WORKFLOW.md](CODE_WORKFLOW.md) - Technical details
- [SETUP.md](SETUP.md) - Installation help
- Slack API docs: [api.slack.com](https://api.slack.com)
