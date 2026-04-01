# LinkedIn MCP Server

MCP server for posting to LinkedIn automatically as part of FTE Silver Tier requirements.

## Setup

### 1. Create LinkedIn App

1. Go to https://www.linkedin.com/developers/apps
2. Click "Create app"
3. Fill in app details:
   - App name: FTE Silver Tier
   - LinkedIn Page: (select or create)
   - Privacy policy URL: (can use placeholder)
   - User agreement URL: (can use placeholder)

### 2. Get Access Token

1. In your app dashboard, go to "Auth" tab
2. Note down:
   - Client ID
   - Client Secret
3. Generate access token with scope: `w_member_social`

### 3. Configure Environment

Create `.env` file in `mcp_servers/linkedin-mcp/`:

```bash
LINKEDIN_ACCESS_TOKEN=your_access_token_here
LINKEDIN_PERSON_URN=urn:li:person:YOUR_ID
```

### 4. Install & Run

```bash
cd mcp_servers/linkedin-mcp
python server.py
```

## Available Tools

### `post_to_linkedin`

Create a new LinkedIn post.

**Parameters:**
- `text` (required): Post content
- `title` (optional): Post title
- `image_url` (optional): Image to share

**Example:**
```json
{
  "tool": "post_to_linkedin",
  "parameters": {
    "text": "Excited to announce our new AI product! #AI #Innovation",
    "title": "Product Launch"
  }
}
```

### `get_profile`

Get current user's LinkedIn profile information.

**Parameters:** None

## Integration with FTE

### Auto-Post Workflow

1. **Content Creation:**
   - AI creates business update content
   - Saves to `Pending_Approval/LINKEDIN_POST_*.md`

2. **Human Approval:**
   - User reviews content
   - Moves to `Approved/` folder

3. **Execution:**
   - Approval handler calls LinkedIn MCP
   - Post published to LinkedIn
   - Logs result

### Example Business Posts

```markdown
---
type: linkedin_post
created: 2026-03-27T14:00:00
status: pending_approval
---

# New Client Success Story

We just helped another client automate 80% of their email processing 
using our AI Employee system!

Results:
- 20 hours/week saved
- 95% accuracy in email classification
- Zero missed urgent messages

#AI #Automation #Productivity
```

## Testing

### Test Connection

```bash
curl -X POST http://localhost:3001 \
  -H "Content-Type: application/json" \
  -d '{"tool": "get_profile"}'
```

### Test Post

```bash
curl -X POST http://localhost:3001 \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "post_to_linkedin",
    "parameters": {
      "text": "Test post from FTE Silver Tier"
    }
  }'
```

## Troubleshooting

### "Invalid access token"
- Token expired - generate new one
- Check token has `w_member_social` scope

### "Missing required field"
- Ensure `text` parameter is provided
- Check JSON formatting

### Rate Limiting
- LinkedIn allows ~50 posts/day per user
- Add delays between posts

## Security Notes

- Never commit `.env` file with tokens
- Rotate access tokens monthly
- Use test credentials during development
- Log all posting activity

## Related Files

- `approval_handler.py` - Executes approved posts
- `SKILL_Post_LinkedIn.md` - Skill definition
- `mcp_config.json` - MCP configuration

---

*LinkedIn MCP Server v1.0 - Silver Tier FTE*
