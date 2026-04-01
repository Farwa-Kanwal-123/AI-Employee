# 🥈 FTE Silver Tier - Personal AI Employee

**Tagline:** Your Life and Business on Autopilot - Agent-Driven, Human-in-the-Loop

---

## 📋 Overview

This is a complete **Silver Tier** implementation of the Personal AI Employee Hackathon. It automates:

- ✅ **Gmail** - Monitor incoming emails
- ✅ **WhatsApp** - Monitor urgent messages
- ✅ **LinkedIn** - Auto-post content on schedule
- ✅ **Approval Workflow** - Human-in-the-loop for sensitive actions
- ✅ **Task Scheduling** - Automated processing on schedule

---

## 🚀 Quick Start

### One Command to Run Everything:

```bash
# Option 1: Double-click this file
START_ALL.bat

# Option 2: Run in terminal
python server.py
```

**That's it!** All services will start automatically.

---

## 📁 Project Structure

```
silver_tier/
├── 📄 Core Scripts
│   ├── server.py                  # Master server (run this!)
│   ├── START_ALL.bat              # One-click start
│   ├── Gmail_Watcher.py           # Monitor Gmail
│   ├── whatsapp_watcher.py        # Monitor WhatsApp
│   ├── linkedin_auto_post.py      # Auto-post to LinkedIn
│   ├── process_needs_action.py    # Process incoming items
│   └── approval_handler.py        # Handle approvals
│
├── 📄 MCP Servers
│   └── email-mcp/
│       └── index.js               # Email sending via Gmail API
│
├── 📄 Skill Documents
│   ├── SKILL_Create_Approval_Request.md
│   ├── SKILL_Process_Email.md
│   ├── SKILL_Send_Email.md
│   └── SKILL_Post_LinkedIn.md
│
├── 📁 Folders
│   ├── Needs_Action/              # Incoming items to process
│   ├── Pending_Approval/          # Awaiting human decision
│   ├── Approved/                  # Ready to execute
│   ├── Rejected/                  # Declined requests
│   ├── Done/                      # Completed items
│   ├── Plans/                     # Plan.md files
│   └── Logs/                      # Activity logs
│
└── 📄 Configuration
    ├── credentials.json           # Google OAuth
    ├── token.json                 # Gmail token (auto-generated)
    └── Company_Handbook.md        # Business rules
```

---

## ⚙️ Setup

### Prerequisites

1. **Python 3.13+** installed
2. **Node.js v24+** installed (for MCP servers)
3. **Google OAuth credentials** (credentials.json)

### Installation

```bash
# 1. Install Python dependencies
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
pip install playwright schedule pyperclip
playwright install chromium

# 2. Install Node.js dependencies (for MCP)
cd mcp_servers/email-mcp
npm install

# 3. Setup Google OAuth
# - Download credentials.json from Google Cloud Console
# - Place in silver_tier/ folder
# - First run will generate token.json automatically
```

### First Run

```bash
# Start everything
python server.py

# Or double-click
START_ALL.bat
```

---

## 📊 Features

### 1. Gmail Watcher
- **Monitors:** Gmail every 60 seconds
- **Detects:** Unread important emails
- **Creates:** .md files in Needs_Action/
- **Keywords:** urgent, invoice, payment, important

### 2. WhatsApp Watcher
- **Monitors:** WhatsApp Web every 30 seconds
- **Detects:** Unread messages with keywords
- **Creates:** .md files in Needs_Action/
- **Keywords:** urgent, asap, help, invoice, payment

### 3. LinkedIn Auto-Post
- **Posts:** Automatically on schedule
- **Schedule:** Monday, Wednesday, Friday at 10:00 AM
- **Templates:** Motivation, Client Success, Industry Insight, Quick Tip
- **Method:** Browser automation (no API needed)

### 4. Approval Workflow
- **Monitors:** Pending_Approval/ folder every 10 seconds
- **Executes:** When file moved to Approved/
- **Archives:** When file moved to Rejected/
- **Logs:** All actions to approval_history.json

### 5. Task Scheduling
- **Process Needs Action:** Every 30 minutes
- **LinkedIn Posts:** Mon/Wed/Fri 10:00 AM
- **Dashboard Update:** Every 2 minutes (auto-refresh)
- **Status Updates:** Every 5 minutes

---

## 🎯 Usage

### Start All Services

```bash
python server.py
```

### Individual Commands

```bash
# Gmail Watcher
python Gmail_Watcher.py

# WhatsApp Watcher
python whatsapp_watcher.py

# LinkedIn Auto-Post
python linkedin_auto_post.py

# Process Needs Action
python process_needs_action.py

# Approval Handler
python approval_handler.py
```

### Check Task Scheduler

```bash
# LinkedIn Auto-Post schedule
schtasks /query /tn "LinkedIn Auto-Post"
```

---

## 📋 Decision Matrix

### When Approval is Required:

| Content | Decision | Reason |
|---------|----------|--------|
| Payment/Invoice | 🔴 ALWAYS | Financial risk |
| Unknown sender | 🔴 ALWAYS | Security |
| Urgent/ASAP | 🔴 ALWAYS | Priority |
| LinkedIn post | 🟡 OPTIONAL | Brand consistency |
| Simple reply | 🟢 AUTO | Low risk |
| Newsletter | 🟢 AUTO | No action needed |

---

## 🔧 Troubleshooting

### Gmail Watcher Not Starting

```bash
# Reinstall dependencies
pip install --upgrade google-api-python-client google-auth-oauthlib

# Delete token and re-authenticate
del token.json
python Gmail_Watcher.py
```

### WhatsApp Not Detecting Messages

```bash
# Reinstall Playwright
playwright install chromium

# Clear session
rmdir /s /q Logs\whatsapp_session
python whatsapp_watcher.py
```

### LinkedIn Post Failing

```bash
# Make sure you're logged in
# Run manual test first
python linkedin_auto_post.py

# Check "Keep me signed in" is checked
```

### Approval Handler Not Executing

```bash
# Check if file is in Approved/ folder
dir Approved\

# Check logs
type Logs\approval_history.json
```

---

## 📊 Logs

| Log File | Purpose |
|----------|---------|
| `Logs/approval_history.json` | All approval actions |
| `Logs/processed_emails.json` | Processed Gmail messages |
| `Logs/whatsapp_processed.json` | Processed WhatsApp messages |
| `Logs/linkedin_posts.json` | LinkedIn post history |
| `Logs/whatsapp_watcher.log` | WhatsApp watcher logs |

---

## 🔐 Security

### Credential Management

- ✅ **Never commit** credentials.json or token.json
- ✅ **Use environment variables** for sensitive data
- ✅ **Rotate tokens** monthly
- ✅ **Keep sessions private** (whatsapp_session/, linkedin_session/)

### Human-in-the-Loop

All sensitive actions require approval:
- Payments over $50
- Emails to unknown recipients
- LinkedIn posts (optional)
- External commitments

---

## 📈 Monitoring

### Check Status

Every 5 minutes, status is displayed:

```
============================================================
📊 FTE SILVER TIER - STATUS
============================================================
⏰ Time: 2026-04-01 14:25:00
📧 Gmail Watcher: ● Running
💬 WhatsApp Watcher: ● Running
✅ Approval Handler: ● Running
🔄 Process Needs Action: ● Running (every 30 min)
📱 LinkedIn Scheduler: ● Running (Mon/Wed/Fri 10 AM)
============================================================
```

### View Logs

```bash
# Recent approvals
type Logs\approval_history.json

# LinkedIn posts
type Logs\linkedin_posts.json
```

---

## 🎓 Silver Tier Requirements

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| 2+ Watcher scripts | ✅ DONE | Gmail + WhatsApp |
| LinkedIn auto-post | ✅ DONE | Browser automation |
| Claude reasoning | ✅ DONE | Plan.md files |
| 1+ MCP server | ✅ DONE | Email MCP |
| Human-in-the-loop | ✅ DONE | Approval workflow |
| Scheduling | ✅ DONE | Task Scheduler |
| Agent Skills | ✅ DONE | 4 skill documents |

---

## 📞 Support

### Documentation

- `Company_Handbook.md` - Business rules
- `SKILL_*.md` files - Agent skill definitions
- `WHATSAPP_WATCHER_README.md` - WhatsApp setup
- `LINKEDIN_AUTO_POST_GUIDE.md` - LinkedIn setup

### Common Issues

| Issue | Solution |
|-------|----------|
| OAuth error | Delete token.json, re-authenticate |
| Playwright error | Run `playwright install chromium` |
| LinkedIn not posting | Check login, run manual test |
| Task Scheduler error | Run as Administrator |

---

## 🚀 Submission

### GitHub Repository

```bash
# Commit all files except:
# - credentials.json
# - token.json
# - *_session/ folders
# - Logs/ (optional)
```

### Demo Video (5-10 min)

Show:
1. ✅ Gmail Watcher receiving email
2. ✅ WhatsApp Watcher receiving message
3. ✅ Process Needs Action creating approval
4. ✅ Approval Handler executing action
5. ✅ LinkedIn Auto-Post publishing
6. ✅ Logs and Dashboard

### Submit Form

https://forms.gle/JR9T1SJq5rmQyGkGA

---

## 📝 License

MIT License - Built for Personal AI Employee Hackathon 0

---

## 🎉 Credits

**Built with:**
- Claude Code (Reasoning Engine)
- Obsidian (Dashboard)
- Playwright (Browser Automation)
- Google Gmail API
- Python & Node.js

**Hackathon:** Personal AI Employee Hackathon 0: Building Autonomous FTEs in 2026

---

# 🎊 **SILVER TIER - COMPLETE!** 🎊

**Start with:** `python server.py` or `START_ALL.bat`
