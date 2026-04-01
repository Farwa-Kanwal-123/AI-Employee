# Email MCP Server

Simple HTTP server for sending emails via Gmail API.

## Setup

### 1. Install Dependencies

```bash
cd mcp_servers/email-mcp
npm install
```

### 2. Ensure credentials.json exists

Copy `credentials.json` from parent directory or ensure it's at:
```
../../credentials.json
```

### 3. Run the Server

```bash
npm start
```

First run will open browser for OAuth authentication.

## API Endpoints

### POST /send

Send an email.

**Request Body:**
```json
{
  "to": "recipient@example.com",
  "subject": "Hello",
  "body": "This is the email body",
  "cc": "cc@example.com",
  "is_html": false
}
```

**Response:**
```json
{
  "success": true,
  "message": "Email sent successfully",
  "messageId": "18d4f2a3b5c6e7f8",
  "threadId": "18d4f2a3b5c6e7f8"
}
```

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "service": "email-mcp",
  "timestamp": "2026-03-25T12:00:00.000Z"
}
```

## Queue Processing

The server automatically processes email queue files from:
```
../../Logs/email_queue/
```

Files are moved to `processed/` subfolder after successful sending.

## Usage with cURL

```bash
# Send email
curl -X POST http://localhost:3000/send \
  -H "Content-Type: application/json" \
  -d '{
    "to": "test@example.com",
    "subject": "Test Email",
    "body": "Hello from MCP!"
  }'

# Health check
curl http://localhost:3000/health
```

## Integration with FTE

When approval handler approves an email action, it creates a JSON file in the queue folder. The MCP server processes these automatically every 5 seconds.
