#!/usr/bin/env python3
"""
Process Needs Action - Intelligent Decision System for FTE Silver Tier

Reads files from Needs_Action folder and:
1. Reads Company_Handbook rules
2. Decides if approval is needed based on content analysis
3. Creates approval requests or auto-processes

Decision Matrix:
- ALWAYS APPROVAL: payment, invoice, money, urgent, unknown sender
- AUTO-REPLY OK: simple greetings, meeting confirm, known contact
- AUTO-PROCESS: informational, newsletters, system notifications
"""

from pathlib import Path
from datetime import datetime
import os
import logging
import re
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Processor")

# ==================== PATHS ====================
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
NEEDS_ACTION_DIR = VAULT_ROOT / "Needs_Action"
PLANS_DIR = VAULT_ROOT / "Plans"
DONE_DIR = VAULT_ROOT / "Done"
PENDING_APPROVAL_DIR = VAULT_ROOT / "Pending_Approval"
DASHBOARD_FILE = VAULT_ROOT / "Dashboard.md"
LOGS_DIR = VAULT_ROOT / "Logs"
COMPANY_HANDBOOK = VAULT_ROOT / "Company_Handbook.md"
# ===============================================

# ==================== DECISION RULES ====================

# Keywords that ALWAYS require human approval (high priority)
ALWAYS_APPROVAL_KEYWORDS = [
    # Financial
    'payment', 'invoice', 'money', 'bank', 'transfer', 'transaction',
    'refund', 'credit card', 'debit', 'salary', 'bill', 'fees',
    
    # Urgency
    'urgent', 'asap', 'emergency', 'immediately', 'deadline', 'critical',
    
    # Legal/Compliance
    'contract', 'legal', 'agreement', 'terms', 'policy change',
    
    # External commitments
    'meeting with', 'client call', 'presentation', 'interview',
    
    # Security
    'password', 'login', 'access', 'security', 'breach',
]

# Keywords that suggest AUTO-REPLY is OK (medium priority)
AUTO_REPLY_KEYWORDS = [
    # Greetings
    'hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening',
    'salam', 'namaste',
    
    # Simple confirmations
    'confirmed', 'available', 'yes i can', 'sure', 'okay', 'thanks',
    
    # Meeting logistics (non-critical)
    'meeting time', 'calendar invite', 'zoom link', 'location',
    
    # Information requests
    'when', 'what time', 'where', 'how to',
]

# Keywords for AUTO-PROCESS (no reply needed)
AUTO_PROCESS_KEYWORDS = [
    # Informational
    'newsletter', 'unsubscribe', 'notification', 'alert', 'update',
    'reminder', 'summary', 'report',
    
    # System messages
    'welcome to', 'account created', 'verification', 'otp',
    'login detected', 'new device',
    
    # Marketing
    'special offer', 'discount', 'sale', 'promotion',
]

# Known contacts (will be loaded from Company_Handbook)
KNOWN_CONTACTS = []

# Sender domains that are always external (need approval)
EXTERNAL_DOMAINS = [
    'noreply', 'no-reply', 'automated', 'bot',
]


def load_company_handbook_rules():
    """
    Load rules and known contacts from Company_Handbook.md
    Returns dict with contacts and custom rules.
    """
    rules = {
        'contacts': [],
        'custom_approval_keywords': [],
        'auto_approve_domains': []
    }
    
    if not COMPANY_HANDBOOK.exists():
        logger.warning(f"Company Handbook not found: {COMPANY_HANDBOOK}")
        return rules
    
    try:
        content = COMPANY_HANDBOOK.read_text(encoding='utf-8')
        
        # Extract email addresses (potential known contacts)
        email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        emails = re.findall(email_pattern, content)
        rules['contacts'] = list(set(emails))
        
        # Look for contact names (simple heuristic: capitalized words near email)
        lines = content.split('\n')
        for line in lines:
            if '@' in line:
                # Extract potential name before email
                parts = line.split('@')
                if parts:
                    name_part = parts[0].split(':')[-1].strip()
                    if name_part and name_part[0].isupper():
                        rules['contacts'].append(name_part)
        
        logger.info(f"Loaded {len(rules['contacts'])} known contacts from handbook")
        
    except Exception as e:
        logger.error(f"Error reading Company Handbook: {e}")
    
    return rules


def extract_sender_info(content: str) -> dict:
    """
    Extract sender information from email/WhatsApp content.
    Returns dict with sender details.
    """
    info = {
        'sender': '',
        'sender_email': '',
        'chat_name': '',
        'is_known': False
    }
    
    lines = content.split('\n')
    
    # Look for sender in frontmatter or metadata
    for line in lines[:30]:  # Check first 30 lines
        line_lower = line.lower()
        
        if 'from:' in line_lower and not info['sender']:
            info['sender'] = line.split(':', 1)[1].strip()
        
        if 'sender:' in line_lower and not info['sender']:
            info['sender'] = line.split(':', 1)[1].strip()
        
        if 'chat_name:' in line_lower:
            info['chat_name'] = line.split(':', 1)[1].strip()
        
        # Extract email address
        if '@' in line:
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', line)
            if email_match:
                info['sender_email'] = email_match.group()
    
    # Check if sender is known
    if info['sender'] or info['sender_email']:
        info['is_known'] = is_known_contact(info['sender'], info['sender_email'])
    
    return info


def is_known_contact(sender: str, sender_email: str = '') -> bool:
    """
    Check if sender is a known contact.
    Uses Company_Handbook loaded contacts.
    """
    rules = load_company_handbook_rules()
    
    # Check email
    if sender_email:
        for contact in rules['contacts']:
            if contact.lower() in sender_email.lower() or sender_email.lower() in contact.lower():
                return True
    
    # Check name
    if sender:
        sender_lower = sender.lower()
        for contact in rules['contacts']:
            if contact.lower() in sender_lower or sender_lower in contact.lower():
                return True
    
    return False


def analyze_content(content: str) -> dict:
    """
    Analyze content for decision making.
    Returns analysis results with confidence scores.
    """
    content_lower = content.lower()
    
    analysis = {
        'requires_approval': False,
        'approval_reason': '',
        'confidence': 0.0,
        'detected_keywords': [],
        'suggested_action': 'review'  # review, auto_reply, auto_process
    }
    
    # Score for approval requirement
    approval_score = 0
    auto_reply_score = 0
    auto_process_score = 0
    
    # Check ALWAYS_APPROVAL keywords (highest priority)
    for keyword in ALWAYS_APPROVAL_KEYWORDS:
        if keyword in content_lower:
            approval_score += 10
            analysis['detected_keywords'].append(f"APPROVAL: {keyword}")
    
    # Check AUTO_REPLY keywords
    for keyword in AUTO_REPLY_KEYWORDS:
        if keyword in content_lower:
            auto_reply_score += 3
            analysis['detected_keywords'].append(f"AUTO_REPLY: {keyword}")
    
    # Check AUTO_PROCESS keywords
    for keyword in AUTO_PROCESS_KEYWORDS:
        if keyword in content_lower:
            auto_process_score += 5
            analysis['detected_keywords'].append(f"AUTO_PROCESS: {keyword}")
    
    # Check sender status
    sender_info = extract_sender_info(content)
    if not sender_info['is_known'] and sender_info['sender']:
        approval_score += 5
        analysis['detected_keywords'].append("APPROVAL: unknown sender")
    
    # Check for questions (might need reply)
    if '?' in content:
        auto_reply_score += 2
        analysis['detected_keywords'].append("QUESTION: contains question")
    
    # Check for reply indicators
    if content_lower.startswith('re:') or content_lower.startswith('fwd:'):
        auto_reply_score += 1
    
    # Make decision based on scores
    if approval_score > 0:
        analysis['requires_approval'] = True
        analysis['confidence'] = min(approval_score / 20.0, 1.0)
        analysis['suggested_action'] = 'approval_required'
        analysis['approval_reason'] = f"High priority keywords detected (score: {approval_score})"
    elif auto_process_score >= 5:
        analysis['requires_approval'] = False
        analysis['confidence'] = min(auto_process_score / 10.0, 1.0)
        analysis['suggested_action'] = 'auto_process'
        analysis['approval_reason'] = "Informational content, no action needed"
    elif auto_reply_score >= 3:
        analysis['requires_approval'] = False
        analysis['confidence'] = min(auto_reply_score / 10.0, 1.0)
        analysis['suggested_action'] = 'auto_reply'
        analysis['approval_reason'] = "Simple reply can be automated"
    else:
        # Default to approval for safety
        analysis['requires_approval'] = True
        analysis['confidence'] = 0.5
        analysis['suggested_action'] = 'approval_required'
        analysis['approval_reason'] = "Unable to determine intent, human review recommended"
    
    return analysis


def create_approval_request(file_path: Path, content: str, analysis: dict) -> Path:
    """
    Create an approval request file in Pending_Approval folder.
    Includes analysis results and suggested actions.
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_name = "".join(c for c in file_path.stem if c.isalnum() or c in ' -_')[:40]
    
    # Determine prefix based on file type
    prefix = "APPROVAL_"
    if file_path.stem.upper().startswith('EMAIL_'):
        prefix = "APPROVAL_EMAIL_"
    elif file_path.stem.upper().startswith('WHATSAPP_'):
        prefix = "APPROVAL_WHATSAPP_"
    
    approval_filename = f"{prefix}{safe_name}.md"
    approval_path = PENDING_APPROVAL_DIR / approval_filename
    
    # Extract metadata
    sender_info = extract_sender_info(content)
    
    # Determine action type
    action_type = "send_email"
    if 'WHATSAPP' in file_path.stem.upper():
        action_type = "whatsapp_reply"
    elif 'action_type:' in content.lower():
        for line in content.split('\n'):
            if 'action_type:' in line.lower():
                action_type = line.split(':', 1)[1].strip()
                break
    
    # Build approval request content
    approval_content = f"""---
type: approval_request
action_type: {action_type}
created: {datetime.now().isoformat()}
source_file: {file_path.name}
priority: {'HIGH' if analysis['confidence'] > 0.7 else 'MEDIUM' if analysis['confidence'] > 0.4 else 'LOW'}
approval_reason: {analysis['approval_reason']}
confidence: {analysis['confidence']:.2f}
"""
    
    # Add email-specific fields
    if action_type == "send_email":
        # Extract to/subject from content
        to_address = ""
        subject = ""
        for line in content.split('\n'):
            if line.lower().startswith('to:') and '@' in line:
                to_address = line.split(':', 1)[1].strip()
            if line.lower().startswith('subject:'):
                subject = line.split(':', 1)[1].strip()
        
        approval_content += f"""to: {to_address}
subject: {subject}
cc: 
is_html: false
"""
    
    # Add WhatsApp-specific fields
    if action_type == "whatsapp_reply":
        approval_content += f"""recipient: {sender_info.get('sender', sender_info.get('chat_name', ''))}
chat_name: {sender_info.get('chat_name', '')}
original_message_id: 
"""
    
    # Add sender info
    approval_content += f"""sender: {sender_info.get('sender', 'Unknown')}
sender_known: {str(sender_info.get('is_known', False)).lower()}
---

# Approval Required: {action_type.replace('_', ' ').title()}

## Decision Analysis
| Field | Value |
|-------|-------|
| **Priority** | {'🔴 HIGH' if analysis['confidence'] > 0.7 else '🟡 MEDIUM' if analysis['confidence'] > 0.4 else '🟢 LOW'} |
| **Confidence** | {analysis['confidence']:.0%} |
| **Reason** | {analysis['approval_reason']} |
| **Detected Keywords** | {', '.join(analysis['detected_keywords'][:5]) or 'None'} |

## Sender Information
| Field | Value |
|-------|-------|
| **Sender** | {sender_info.get('sender', 'Unknown')} |
| **Known Contact** | {'✓ Yes' if sender_info.get('is_known') else '✗ No'} |
| **Chat/Thread** | {sender_info.get('chat_name', 'N/A')} |

## Original Message Content

{content}

---

## Suggested Response

<!-- Add your response here if approving -->

---

## Instructions
- **To Approve:** Move this file to `Approved/` folder
- **To Reject:** Move this file to `Rejected/` folder
- Approval handler will execute the action automatically

*Generated by FTE Silver Tier - Intelligent Decision System*
*Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    PENDING_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    
    with open(approval_path, 'w', encoding='utf-8') as f:
        f.write(approval_content)
    
    logger.info(f"✓ Approval request created: {approval_path.name}")
    logger.info(f"  Reason: {analysis['approval_reason']}")
    logger.info(f"  Confidence: {analysis['confidence']:.0%}")
    
    return approval_path


def create_auto_reply(file_path: Path, content: str, analysis: dict) -> Path:
    """
    Create an auto-reply for simple messages.
    Moves original to Done folder.
    """
    # For now, just log and move to Done
    # In full implementation, this would call MCP to send reply
    
    logger.info(f"Auto-reply suggested for: {file_path.name}")
    logger.info(f"  Reason: {analysis['approval_reason']}")
    
    # Create a log entry
    auto_reply_log = LOGS_DIR / "auto_replies.json"
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "file": file_path.name,
        "reason": analysis['approval_reason'],
        "keywords": analysis['detected_keywords'],
        "status": "logged_not_sent"  # Would be "sent" if MCP configured
    }
    
    if auto_reply_log.exists():
        try:
            logs = json.load(open(auto_reply_log, 'r'))
        except:
            logs = []
    else:
        logs = []
    
    logs.append(log_entry)
    
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(auto_reply_log, 'w') as f:
        json.dump(logs, f, indent=2)
    
    return None


def update_task_log(logs_dir: Path, file_path: Path, plan_filename: str, processed_time: str):
    """Update task log with processing details."""
    timestamp = None
    stem = file_path.stem

    # Format 1: FILE_..._2026-03-25_17_58_17 (Bronze tier format)
    if stem.startswith("FILE_"):
        after = stem[5:]
        parts = after.rsplit('_', 3)
        if len(parts) == 4:
            date_part = parts[1]
            time_part = '_'.join(parts[2:])
            timestamp = f"{date_part}_{time_part}"
    
    # Format 2: 20260326_144607_email_... (Gmail Watcher format)
    elif len(stem) >= 15 and stem[0:8].isdigit() and '_' in stem:
        parts = stem.split('_', 2)
        if len(parts) >= 2 and len(parts[0]) == 8 and len(parts[1]) == 6:
            date_part = parts[0]
            time_part = parts[1]
            timestamp = f"{date_part[0:4]}-{date_part[4:6]}-{date_part[6:8]}_{time_part[0:2]}_{time_part[2:4]}_{time_part[4:6]}"
    
    # Format 3: EMAIL_ or WHATSAPP_ prefix
    elif stem.upper().startswith(('EMAIL_', 'WHATSAPP_')):
        # Use current time for timestamp
        now = datetime.now()
        timestamp = f"{now.strftime('%Y-%m-%d')}_{now.strftime('%H')}_{now.strftime('%M')}_{now.strftime('%S')}"

    if not timestamp:
        logger.warning(f"Could not extract timestamp from: {file_path.name}")
        return

    log_file = logs_dir / f"task_{timestamp}.md"

    if log_file.exists():
        try:
            content = log_file.read_text(encoding='utf-8')
            content = content.replace("status: detected", "status: processed")
            content = content.replace("processed_at: null", f"processed_at: {processed_time}")
            content = content.replace("plan_created: null", f"plan_created: {plan_filename}")
            log_file.write_text(content)
            logger.info(f"Log updated: {log_file.name}")
        except Exception as e:
            logger.error(f"Log update failed: {e}")


def create_enhanced_plan(file_path: Path, content: str, analysis: dict = None) -> Path:
    """Create an enhanced plan file with decision analysis."""
    PLANS_DIR.mkdir(parents=True, exist_ok=True)
    
    plan_filename = f"PLAN_{file_path.name}"
    plan_path = PLANS_DIR / plan_filename
    
    # Use provided analysis or create basic one
    if analysis is None:
        analysis = analyze_content(content)
    
    priority_badge = {
        'approval_required': '🔴 REQUIRES APPROVAL',
        'auto_reply': '🟡 AUTO-REPLY',
        'auto_process': '🟢 AUTO-PROCESS'
    }.get(analysis.get('suggested_action', 'review'), '⚪ REVIEW')
    
    plan_content = f"""---
type: processing_plan
created: {datetime.now().isoformat()}
source_file: {file_path.name}
decision: {analysis.get('suggested_action', 'review')}
requires_approval: {str(analysis.get('requires_approval', True)).lower()}
confidence: {analysis.get('confidence', 0.0):.2f}
---

# Plan: {file_path.stem}

## Decision: {priority_badge}

## Analysis Results
| Field | Value |
|-------|-------|
| **Suggested Action** | {analysis.get('suggested_action', 'review')} |
| **Requires Approval** | {'Yes' if analysis.get('requires_approval') else 'No'} |
| **Confidence** | {analysis.get('confidence', 0.0):.0%} |
| **Reason** | {analysis.get('approval_reason', 'N/A')} |

## Detected Keywords
{chr(10).join('- ' + kw for kw in analysis.get('detected_keywords', [])[:10]) or '- None detected'}

## Processing Steps
1. ✓ Read and analyze content
2. ✓ Extract sender information
3. ✓ Apply decision rules
4. {'⚠️  Created approval request in Pending_Approval/' if analysis.get('requires_approval') else '✓ Auto-processed'}
5. ✓ Updated dashboard and logs

---
*Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    with open(plan_path, 'w', encoding='utf-8') as f:
        f.write(plan_content)
    
    logger.info(f"Plan created: {plan_filename}")
    return plan_path


def main():
    """
    Main processing loop - Intelligent Decision System.
    
    Workflow:
    1. Read files from Needs_Action/
    2. Analyze content using decision rules
    3. Create approval request OR auto-process
    4. Move to appropriate folder
    5. Log all actions
    """
    print("=" * 60)
    print("Process Needs Action - Intelligent Decision System")
    print("Silver Tier FTE")
    print("=" * 60)
    print(f"Input:      {NEEDS_ACTION_DIR}")
    print(f"Plans:      {PLANS_DIR}")
    print(f"Done:       {DONE_DIR}")
    print(f"Approval:   {PENDING_APPROVAL_DIR}")
    print(f"Dashboard:  {DASHBOARD_FILE}")
    print(f"Logs:       {LOGS_DIR}")
    print("\nDecision Rules:")
    print("  - Payment/Invoice/Urgent → ALWAYS APPROVAL")
    print("  - Unknown sender → ALWAYS APPROVAL")
    print("  - Simple greeting → AUTO-REPLY OK")
    print("  - Informational → AUTO-PROCESS")
    print("\nPress Ctrl+C to stop\n")

    # Ensure directories exist
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    PLANS_DIR.mkdir(parents=True, exist_ok=True)
    DONE_DIR.mkdir(parents=True, exist_ok=True)
    PENDING_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    # Load Company Handbook rules
    print("Loading Company Handbook rules...")
    rules = load_company_handbook_rules()
    print(f"  Known contacts: {len(rules['contacts'])}")
    print()

    # Get all files in Needs_Action
    all_files = [f for f in NEEDS_ACTION_DIR.iterdir() if f.is_file()]

    print(f"Checked folder → {NEEDS_ACTION_DIR}")
    print(f"Total files found: {len(all_files)}")

    for f in all_files:
        print(f"  → {f.name}")

    if not all_files:
        print("\nNothing to process - Needs_Action folder is empty")
        return

    print("\n" + "=" * 60 + "\n")

    # Process each file
    for file_path in all_files:
        logger.info(f"Processing: {file_path.name}")

        # Read content
        try:
            content = file_path.read_text(encoding='utf-8')
        except Exception as e:
            logger.warning(f"Could not read {file_path.name}: {e}")
            continue

        # Analyze content
        analysis = analyze_content(content)
        
        logger.info(f"Decision: {analysis['suggested_action']}")
        logger.info(f"  Confidence: {analysis['confidence']:.0%}")
        logger.info(f"  Reason: {analysis['approval_reason']}")
        
        if analysis['detected_keywords']:
            logger.info(f"  Keywords: {', '.join(analysis['detected_keywords'][:5])}")

        # Create enhanced plan
        plan_filename = f"PLAN_{file_path.name}"
        create_enhanced_plan(file_path, content, analysis)

        # Take action based on analysis
        if analysis['requires_approval']:
            # Create approval request
            create_approval_request(file_path, content, analysis)
            activity_text = f"Created approval request for {file_path.name}"
        else:
            # Auto-process (for now, just log)
            if analysis['suggested_action'] == 'auto_reply':
                create_auto_reply(file_path, content, analysis)
            logger.info(f"Auto-processed (no approval needed)")
            activity_text = f"Processed {file_path.name}"
        
        # Update dashboard
        from dashboard_updater import update_dashboard
        update_dashboard(activity_text)

        # Move to Done
        dest_path = DONE_DIR / file_path.name
        try:
            os.rename(file_path, dest_path)
            logger.info(f"Moved to Done: {dest_path.name}")
        except Exception as e:
            logger.error(f"Failed to move file: {e}")

        # Update task log
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        update_task_log(LOGS_DIR, file_path, plan_filename, current_time)

        print("-" * 60)

    logger.info("\n" + "=" * 60)
    logger.info("Processing complete!")
    logger.info("=" * 60)
    logger.info(f"Files processed: {len(all_files)}")


if __name__ == "__main__":
    main()
