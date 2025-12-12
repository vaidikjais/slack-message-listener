# Code Workflow & Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     SLACK SERVERS                            │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ WebSocket (Socket Mode)
                   │ Real-time message push
                   │
┌──────────────────▼──────────────────────────────────────────┐
│               SLACK SOCKET MODE CLIENT                       │
│         (app/slack/client.py)                                │
│  - Opens persistent WebSocket                               │
│  - Registers event listeners                                │
│  - Auto-acknowledges events                                 │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ SlackMessage events
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                  EVENT HANDLER                               │
│         (app/slack/handler.py)                               │
│  - Filters message events                                   │
│  - Validates required fields                                │
│  - Normalizes data                                          │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ SlackMessage objects
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                MESSAGE STORAGE                               │
│         (app/storage.py)                                     │
│  - Thread-safe deque (maxlen=200)                           │
│  - FIFO queue                                               │
│  - Auto-expires old messages                                │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ API queries
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                 FASTAPI ROUTES                               │
│         (app/routes/messages.py)                             │
│  - GET /messages                                            │
│  - GET /health                                              │
│  - GET /slack/status                                        │
│  - GET /storage/status                                      │
│  - etc.                                                     │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ JSON response
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                    CLIENT / USER                             │
│              (curl, Python, JavaScript)                      │
└─────────────────────────────────────────────────────────────┘
```

## Detailed Component Flow

### 1. Application Startup (`app/main.py`)

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP PHASE
    storage = MessageStorage(max_size=200)
    event_handler = EventHandler(storage=storage)
    slack_client = SlackSocketModeClient(app_token, bot_token, event_handler)
    socket_mode_task = loop.create_task(slack_client.connect())

    yield  # App runs here

    # SHUTDOWN PHASE
    slack_client.disconnect()
    socket_mode_task.cancel()
```

**Timeline:**

1. FastAPI starts
2. Lifespan context manager enters startup phase
3. MessageStorage created (thread-safe deque)
4. EventHandler created with reference to storage
5. SlackSocketModeClient created (listener registered)
6. `connect()` launched as background task (WebSocket opens)
7. FastAPI returns control, app is now live
8. On shutdown, cleanup and disconnect

### 2. Socket Mode Connection (`app/slack/client.py`)

```python
class SlackSocketModeClient:
    def __init__(self, app_token, bot_token, event_handler):
        self.socket_mode_client = SocketModeClient(app_token=app_token)
        self._setup_event_handlers()

    def _setup_event_handlers(self):
        def handle_socket_mode_request(client, req):
            if req.type == "events_api":
                self.event_handler.handle_event(req.payload)

            # Acknowledge to Slack
            response = SocketModeResponse(envelope_id=req.envelope_id)
            client.send_socket_mode_response(response)

        self.socket_mode_client.socket_mode_request_listeners.append(
            handle_socket_mode_request
        )

    async def connect(self):
        self.socket_mode_client.connect()  # Open WebSocket
        self.is_connected = True
        while self.is_running:
            await asyncio.sleep(1)
```

**What happens:**

1. `SocketModeClient` is initialized with app token
2. Callback function is registered as event listener
3. `connect()` opens persistent WebSocket to Slack
4. Connection stays open indefinitely
5. Any event from Slack triggers the callback

### 3. Event Reception & Processing

**Real-time event flow:**

```
Slack User sends "hello" in #general
        ↓
Slack servers create message event
        ↓
Slack sends through Socket Mode WebSocket:
{
  "type": "events_api",
  "envelope_id": "xyz123",
  "payload": {
    "type": "event_callback",
    "event": {
      "type": "message",
      "user": "U123456",
      "text": "hello",
      "channel": "C789012",
      "ts": "1702473600.123"
    }
  }
}
        ↓
Slack SDK receives on WebSocket
        ↓
Slack SDK calls handle_socket_mode_request(client, req)
        ↓
EventHandler.handle_event(req.payload)
        ↓
Validation checks:
  - payload type == "event_callback"? ✓
  - event type == "message"? ✓
  - no subtype in (bot_message, message_changed, message_deleted)? ✓
  - user, text, channel, ts exist? ✓
        ↓
Create SlackMessage object
        ↓
storage.add_message(slack_message)
        ↓
Return SlackMessage
        ↓
Send SocketModeResponse (acknowledgment) to Slack
        ↓
Slack marks event as "delivered & processed"
```

### 4. Event Handler (`app/slack/handler.py`)

```python
class EventHandler:
    def handle_event(self, event_data):
        # Filter by payload type
        payload_type = event_data.get("type")
        if payload_type not in ("event_callback", "events_api"):
            return None

        event = event_data.get("event", {})

        # Filter by event type
        if event.get("type") != "message":
            return None

        # Skip non-user messages
        if event.get("subtype") in ("bot_message", "message_changed", "message_deleted"):
            return None

        # Extract & validate fields
        user = event.get("user")
        text = event.get("text", "")
        channel = event.get("channel")
        ts = event.get("ts")

        if not all([user, text, channel, ts]):
            return None

        # Create and store
        slack_message = SlackMessage(
            user=user,
            text=text,
            channel=channel,
            ts=ts,
            thread_ts=event.get("thread_ts"),
            received_at=datetime.utcnow(),
            raw_event=event,
        )

        self.storage.add_message(slack_message)
        return slack_message
```

**Filtering pipeline:**

1. Check payload type (only "event_callback" or "events_api")
2. Check event type (only "message")
3. Skip subtypes (bot messages, edits, deletes)
4. Validate all required fields present
5. Create and store if valid

### 5. Message Storage (`app/storage.py`)

```python
class MessageStorage:
    def __init__(self, max_size: int = 200):
        self.messages = deque(maxlen=max_size)  # Auto-expires old messages
        self.lock = threading.Lock()

    def add_message(self, message: SlackMessage):
        with self.lock:
            self.messages.append(message)

    def get_messages(self, limit: int = 50) -> List[dict]:
        with self.lock:
            # Return newest first
            return [msg.to_dict() for msg in reversed(self.messages)][:limit]

    def get_status(self) -> dict:
        with self.lock:
            return {
                "current_count": len(self.messages),
                "max_size": self.messages.maxlen,
                "usage_percent": (len(self.messages) / self.messages.maxlen) * 100,
            }
```

**Key features:**

- **Thread-safe**: All operations wrapped in lock
- **FIFO queue**: Oldest messages auto-removed when full
- **Memory bounded**: Never exceeds 200 messages
- **Fast retrieval**: O(n) to get all, reversed for newest first

### 6. REST API Routes (`app/routes/messages.py`)

```python
def configure_routes(storage, slack_client):
    @router.get("/health")
    async def health_check() -> dict:
        return {
            "status": "ok",
            "connected": slack_client.get_status().get("connected", False),
            "storage": storage.get_status(),
        }

    @router.get("/messages")
    async def get_messages(limit: int = Query(50, ge=1, le=200)) -> List[dict]:
        return storage.get_messages(limit=limit)

    @router.get("/messages/channel/{channel_id}")
    async def get_messages_by_channel(channel_id: str, limit: int = 50) -> List[dict]:
        all_messages = storage.get_all_messages()
        filtered = [msg for msg in all_messages if msg["channel"] == channel_id]
        return filtered[:limit]

    # ... other endpoints
```

**Available endpoints:**

- `GET /health` - Status check
- `GET /messages` - Recent messages
- `GET /messages/all` - All messages
- `GET /messages/channel/{id}` - Channel filter
- `GET /storage/status` - Storage info
- `GET /slack/status` - Connection info

## Data Models

### SlackMessage

```python
@dataclass
class SlackMessage:
    user: str              # U123456... (User ID)
    text: str              # "hello" (Message text)
    channel: str           # C123456... (Channel ID)
    ts: str                # "1702473600.123" (Slack timestamp)
    thread_ts: str = None  # "1702473600.456" (if reply)
    received_at: datetime  # When app received it
    raw_event: dict        # Original Slack event

    def to_dict(self) -> dict:
        return {
            "user": self.user,
            "text": self.text,
            "channel": self.channel,
            "ts": self.ts,
            "thread_ts": self.thread_ts,
            "received_at": self.received_at.isoformat(),
        }
```

## Error Handling

**Event processing errors:**

```python
try:
    if req.type == "events_api":
        self.event_handler.handle_event(req.payload)

    response = SocketModeResponse(envelope_id=req.envelope_id)
    client.send_socket_mode_response(response)

except Exception as e:
    logger.error(f"Error: {e}")
    # Still acknowledge to prevent Slack from retrying
    client.send_socket_mode_response(response)
```

**Why always acknowledge?**

- Slack retries unacknowledged events every few seconds
- Could cause duplicate message processing
- Always tell Slack "got it" even on error

## Concurrency Model

**Single Socket Mode connection:**

- One WebSocket thread listening for Slack events
- Events processed sequentially (thread-safe via lock)
- Thread-safe storage ensures no race conditions

**Async FastAPI:**

- Handles HTTP requests independently
- API reads from MessageStorage with lock
- No blocking between Socket Mode and API

**Timeline example:**

```
Time 0: Message 1 arrives
Time 0: EventHandler processes Message 1
Time 0: MessageStorage locks, adds Message 1
Time 0: Lock released, ack sent to Slack

Time 0.001: API request arrives
Time 0.001: Storage locks for read
Time 0.001: Returns messages
Time 0.001: Lock released, response sent

Time 1: Message 2 arrives
(continues...)
```

## Performance Characteristics

| Operation          | Time    | Notes                  |
| ------------------ | ------- | ---------------------- |
| Event reception    | Instant | Via WebSocket          |
| Event processing   | < 1ms   | Validation only        |
| Storage add        | < 1ms   | Deque append with lock |
| API list           | O(n)    | Linear scan, n ≤ 200   |
| API channel filter | O(n)    | Linear scan            |

## Scaling Considerations

**Current limitations:**

- In-memory storage (lost on restart)
- Single instance only (no clustering)
- 200 message limit
- No database persistence

**To improve:**

1. Add PostgreSQL for persistence
2. Use Redis for distributed caching
3. Implement message deduplication
4. Add authentication & rate limiting
5. Deploy multiple instances with load balancer

## Configuration

**Environment variables** (`app/config.py`):

```python
SLACK_APP_TOKEN      # xapp-... (required)
SLACK_BOT_TOKEN      # xoxb-... (required)
MAX_MESSAGES_STORED  # 200 (optional, default)
LOG_LEVEL            # INFO (optional, default)
```

Loaded from `.env` using `pydantic-settings`.
