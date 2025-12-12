# Setup & Installation Guide

## Prerequisites

- Python 3.13+
- Slack workspace with admin access
- Git (for cloning)

## Step 1: Create Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click **"Create New App"** → **"From scratch"**
3. **App name:** Slack Message Receiver (or your choice)
4. **Workspace:** Select your workspace
5. Click **"Create App"**

## Step 2: Get App-Level Token (xapp-)

1. In app settings, go to **"Socket Mode"** (left sidebar)
2. Toggle **"Enable Socket Mode"** to ON
3. Click **"Generate an app-level token"**
4. **Token name:** connection (or any name)
5. **Scopes:** Add `connections:write`
6. Click **"Generate"**
7. **Copy the token** (starts with `xapp-`)
   ```
   xapp-1-XXXXXXXXXXXXX
   ```

## Step 3: Get Bot Token (xoxb-)

1. Go to **"OAuth & Permissions"** (left sidebar)
2. Scroll to **"Scopes"** section
3. Under **"Bot Token Scopes"**, add these scopes:
   - `channels:history`
   - `channels:read`
   - `groups:history`
   - `groups:read`
   - `im:history`
   - `mpim:history`
4. Scroll to top, click **"Install to Workspace"**
5. Click **"Allow"** to authorize
6. Copy the **"Bot User OAuth Token"** (starts with `xoxb-`)
   ```
   xoxb-XXXXXXXXXXXXX
   ```

## Step 4: Enable Event Subscriptions

1. Go to **"Event Subscriptions"** (left sidebar)
2. Toggle **"Enable Events"** to ON
3. Scroll to **"Subscribe to bot events"**
4. Click **"Add Bot User Event"** and add:
   - `message.channels`
   - `message.groups`
   - `message.im`
   - `message.mpim`
5. Click **"Save Changes"**

## Step 5: Clone Repository

```bash
git clone <your-repo-url>
cd slackMessage
```

## Step 6: Setup Python Environment

```bash
# Create virtual environment
python3.13 -m venv .venv

# Activate it
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows
```

## Step 7: Install Dependencies

```bash
pip install -r requirements.txt
```

Or with UV (faster):

```bash
pip install uv
uv sync
```

## Step 8: Configure Environment Variables

```bash
# Copy template
cp .env.example .env

# Edit .env and add your tokens
nano .env  # or use your editor
```

`.env` file contents:

```env
SLACK_APP_TOKEN=xapp-1-XXXXXXXXXXXXX
SLACK_BOT_TOKEN=xoxb-XXXXXXXXXXXXX
MAX_MESSAGES_STORED=200
LOG_LEVEL=INFO
```

## Step 9: Test Connection

```bash
# Run the server
fastapi run app/main.py

# You should see:
# - "Connected to Slack Socket Mode successfully"
# - "Application startup complete"
# - "Uvicorn running on http://0.0.0.0:8000"
```

## Step 10: Test Message Reception

1. In your Slack workspace, invite the bot to a channel:

   ```
   /invite @Slack Message Receiver
   ```

2. Send a test message in that channel:

   ```
   hello world
   ```

3. In another terminal, check if it was received:

   ```bash
   curl http://localhost:8000/messages
   ```

4. You should see your message in JSON:
   ```json
   [
     {
       "user": "U123456789",
       "text": "hello world",
       "channel": "C123456789",
       "ts": "1702473600.123",
       "thread_ts": null,
       "received_at": "2025-12-12T16:00:00.000000"
     }
   ]
   ```

## Step 11: Verify Endpoints

```bash
# Health check
curl http://localhost:8000/health

# Get 10 most recent messages
curl http://localhost:8000/messages?limit=10

# Get all messages
curl http://localhost:8000/messages/all

# Get channel messages
curl http://localhost:8000/messages/channel/C123456789

# Check storage status
curl http://localhost:8000/storage/status

# Check Slack connection status
curl http://localhost:8000/slack/status
```

## Step 12: API Documentation

Visit in your browser:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Troubleshooting

### "Slack tokens not configured"

- Check `.env` file exists
- Verify `SLACK_APP_TOKEN` and `SLACK_BOT_TOKEN` are set
- No spaces or extra quotes in values

### "Connection failed"

- Check tokens are correct (copy-paste from Slack settings)
- Verify app is installed to workspace
- Make sure Socket Mode is enabled in app settings

### "Bot not appearing in channels"

- Invite bot with `/invite @BotName`
- Check bot is installed to workspace (OAuth & Permissions page)
- Try: In channel → Integrations → Add apps

### "Messages not arriving"

- Verify Event Subscriptions are enabled
- Check bot events are subscribed: `message.channels`, `message.groups`, `message.im`, `message.mpim`
- Send a test message after app is running
- Check logs for errors

### "Port 8000 already in use"

```bash
# Use different port
fastapi run app/main.py --port 8001
```

### "ModuleNotFoundError"

```bash
# Make sure virtual environment is activated
source .venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

## Development Mode

Run with auto-reload (file changes restart server):

```bash
fastapi dev app/main.py
```

## Production Deployment

Before deploying:

1. **Set strong LOG_LEVEL:**

   ```env
   LOG_LEVEL=WARNING
   ```

2. **Use production ASGI server:**

   ```bash
   pip install gunicorn
   gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app
   ```

3. **Add database for persistence** (see CODE_WORKFLOW.md)

4. **Add authentication** to API endpoints

5. **Add rate limiting** to prevent abuse

6. **Monitor logs and metrics**

## Next Steps

- Read [README.md](README.md) for feature overview
- Read [CODE_WORKFLOW.md](CODE_WORKFLOW.md) for technical details
- Check [API docs](http://localhost:8000/docs) for endpoint details

## Support

If you encounter issues:

1. Check logs for error messages
2. Verify Slack app configuration
3. Ensure tokens are correct
4. Check firewall/network (Slack may need outbound HTTPS)
5. Consult [Slack API documentation](https://api.slack.com)
