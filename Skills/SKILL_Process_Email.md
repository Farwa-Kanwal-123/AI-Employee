# SKILL: Process Email

## Overview
Agent skill for processing incoming emails from Needs_Action folder, determining if approval is required, and handling responses.

## Skill Metadata
- **Name:** `process_email`
- **Version:** 1.0.0
- **Tier:** Silver
- **Category:** Communication + Decision Making

## Description
Reads email files from `Needs_Action/` folder, analyzes content to decide if human approval is needed or if an auto-reply can be sent, then takes appropriate action.

## Decision Logic

### Requires Approval (move to Pending_Approval)
- Email contains sensitive keywords (payment, invoice, contract, legal)
- Request involves deleting/modifying important files
- Sender is VIP (configured in settings)
- Email has attachments
- Content length exceeds threshold (complex requests)
- Contains phrases like "urgent", "asap", "immediately"
- Request involves external parties or commitments

### Auto-Reply Possible (send via MCP)
- Simple acknowledgment requests
- Meeting confirmations
- Information queries (can use knowledge base)
- Routine status updates
- Pre-approved response templates match

## Configuration File
`mcp_email_config.json`

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `email_file` | string | Yes | Path to email .md file in Needs_Action |
| `auto_reply_enabled` | boolean | No | Enable auto-reply mode (default: true) |
| `require_approval_for_unknown` | boolean | No | Require approval if confidence is low (default: true) |
| `vip_senders` | array | No | List of VIP sender emails requiring approval |

## Auto-Reply Templates

### Template: Acknowledgment
```
Subject: Re: {original_subject}

Dear Sender,

Thank you for your email. I have received your message and will review it shortly.

Best regards,
FTE Assistant
```

### Template: Meeting Confirmation
```
Subject: Re: {original_subject}

Thank you for the meeting invitation. I have noted the following details:

- Date: {meeting_date}
- Time: {meeting_time}
- Location: {meeting_location}

Looking forward to it.

Best regards,
FTE Assistant
```

### Template: Information Request
```
Subject: Re: {original_subject}

Thank you for your inquiry. Based on the information available:

{response_content}

If you need further clarification, please let me know.

Best regards,
FTE Assistant
```

## Workflow

```
┌─────────────────────┐
│  Needs_Action/      │
│  (new email .md)    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Read & Analyze     │
│  - Extract content  │
│  - Check keywords   │
│  - Check sender     │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐ ┌──────────────┐
│ Approval│ │  Auto-Reply  │
│ Required│ │   Possible   │
└────┬────┘ └─────┬────────┘
     │            │
     ▼            ▼
┌─────────────┐ ┌──────────────┐
│ Pending_    │ │  Send via    │
│ Approval/   │ │  MCP Server  │
└─────────────┘ └──────────────┘
```

## Usage Examples

### Example 1: Process Email with Approval
```python
process_email(
    email_file="Needs_Action/20260325_120000_email_Invoice_Payment.md",
    auto_reply_enabled=False
)
# Result: Creates approval request in Pending_Approval/
```

### Example 2: Process Email with Auto-Reply
```python
process_email(
    email_file="Needs_Action/20260325_100000_email_Meeting_Confirmation.md",
    auto_reply_enabled=True
)
# Result: Sends acknowledgment via MCP, moves to Done/
```

### Example 3: Batch Process All Emails
```python
process_email(batch=True)
# Result: Processes all emails in Needs_Action/
```

## Output Files

### Approval Request (Pending_Approval/)
```markdown
---
type: approval_request
action_type: send_email
created: 2026-03-25T12:00:00
source_file: original_email.md
to: sender@example.com
subject: Re: Original Subject
status: pending
decision_reason: Requires human approval - sensitive content detected
---

# Approval Required: Email Response

## Original Email
[Content from original email]

## Suggested Response
[AI-generated response]

## Reason for Approval
[Sensitive keyword detected: "invoice"]
```

### Auto-Reply Log (Logs/email_log.json)
```json
{
  "timestamp": "2026-03-25T12:00:00",
  "email_file": "20260325_100000_email_Meeting.md",
  "action": "auto_reply_sent",
  "recipient": "sender@example.com",
  "response_template": "acknowledgment",
  "confidence": 0.95
}
```

## Error Handling

| Error | Description | Resolution |
|-------|-------------|------------|
| `EMAIL_NOT_FOUND` | Email file doesn't exist | Verify file path |
| `MCP_UNAVAILABLE` | MCP server not responding | Check server status |
| `LOW_CONFIDENCE` | Can't determine action | Requires manual review |
| `TEMPLATE_NOT_FOUND` | Auto-reply template missing | Check template config |

## Integration Points

| Component | Integration |
|-----------|-------------|
| `Gmail_Watcher.py` | Creates email files in Needs_Action/ |
| `approval_handler.py` | Processes approval requests |
| `email-mcp` (MCP server) | Sends auto-reply emails |
| `process_needs_action.py` | Moves processed files to Done/ |

## Configuration Options

Add to `mcp_email_config.json`:

```json
{
  "email_processing": {
    "auto_reply": {
      "enabled": true,
      "confidence_threshold": 0.8,
      "templates": ["acknowledgment", "meeting_confirmation", "info_request"]
    },
    "approval": {
      "keywords": ["invoice", "payment", "contract", "legal", "urgent"],
      "vip_senders": ["boss@company.com", "client@important.com"],
      "require_for_attachments": true,
      "max_body_length_for_auto": 500
    }
  }
}
```

## Logging

All actions are logged to `Logs/email_processing_log.json`:

```json
{
  "timestamp": "2026-03-25T12:00:00",
  "action": "approval_requested",
  "source": "Needs_Action/email.md",
  "destination": "Pending_Approval/approval_request.md",
  "reason": "Sensitive keyword: invoice"
}
```

## Related Files
- `Gmail_Watcher.py` - Incoming email monitoring
- `SKILL_Send_Email.md` - Email sending skill
- `approval_handler.py` - Approval workflow
- `mcp_servers/email-mcp/index.js` - MCP email server
