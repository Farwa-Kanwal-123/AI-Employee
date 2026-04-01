# SKILL: Send Email

## Overview
Agent skill for sending emails via Gmail using MCP (Model Context Protocol) server integration.

## Skill Metadata
- **Name:** `send_email`
- **Version:** 1.0.0
- **Tier:** Silver
- **Category:** Communication

## Description
Enables the AI Employee to send emails through Gmail API via MCP server. Supports plain text and HTML content, attachments, CC/BCC recipients.

## Configuration File
`mcp_email_config.json`

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `to` | string | Yes | Primary recipient email address |
| `subject` | string | Yes | Email subject line |
| `body` | string | Yes | Email body content (plain text or HTML) |
| `cc` | string | No | CC recipients (comma-separated) |
| `bcc` | string | No | BCC recipients (comma-separated) |
| `attachments` | array | No | List of file paths to attach |
| `is_html` | boolean | No | Set to true if body contains HTML (default: false) |

## MCP Server Configuration

Add to your MCP settings:

```json
{
  "mcpServers": {
    "gmail": {
      "command": "python",
      "args": ["-m", "mcp_server_gmail"],
      "env": {
        "GOOGLE_APPLICATION_CREDENTIALS": "credentials.json"
      }
    }
  }
}
```

## Usage Examples

### Basic Email
```python
send_email(
    to="recipient@example.com",
    subject="Meeting Reminder",
    body="Hi, this is a reminder about our meeting tomorrow at 10 AM."
)
```

### Email with CC and HTML
```python
send_email(
    to="client@example.com",
    subject="Project Update",
    body="<h1>Project Status</h1><p>We are on track.</p>",
    cc="manager@example.com",
    is_html=True
)
```

### Email with Attachment
```python
send_email(
    to="team@example.com",
    subject="Weekly Report",
    body="Please find attached the weekly report.",
    attachments=["Reports/weekly_report.pdf"]
)
```

## Error Handling

| Error | Description | Resolution |
|-------|-------------|------------|
| `AUTH_ERROR` | Gmail authentication failed | Re-authenticate using OAuth flow |
| `INVALID_RECIPIENT` | Recipient email format invalid | Validate email address format |
| `QUOTA_EXCEEDED` | Gmail API quota exceeded | Wait and retry later |
| `ATTACHMENT_NOT_FOUND` | Attachment file doesn't exist | Verify file path |

## Security Notes
- Credentials stored in `credentials.json` (never commit to version control)
- OAuth token stored in `token.json` (auto-generated)
- All emails sent from authenticated Gmail account

## Related Files
- `Gmail_Watcher.py` - Incoming email monitoring
- `mcp_email_config.json` - MCP configuration
- `credentials.json` - Google API credentials
- `Logs/processed_emails.json` - Processed email tracking

## Dependencies
- `google-api-python-client`
- `google-auth-httplib2`
- `google-auth-oauthlib`
- `mcp` (Model Context Protocol)
