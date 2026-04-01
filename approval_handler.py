#!/usr/bin/env python3
"""
Approval Handler for FTE Silver Tier - Human-in-the-Loop System
Monitors Pending_Approval folder and executes actions when files are moved to Approved/Rejected

Features:
- Monitors every 10 seconds
- Supports EMAIL_ and WHATSAPP_ approval files
- Executes actions via MCP queue files
- Proper logging with decision reasons
- Archives executed/rejected requests
"""

import os
import shutil
import json
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("ApprovalHandler")

# ==================== PATHS ====================
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
PENDING_DIR = VAULT_ROOT / "Pending_Approval"
APPROVED_DIR = VAULT_ROOT / "Approved"
REJECTED_DIR = VAULT_ROOT / "Rejected"
DONE_DIR = VAULT_ROOT / "Done"
LOGS_DIR = VAULT_ROOT / "Logs"
APPROVAL_LOG = LOGS_DIR / "approval_history.json"
EMAIL_QUEUE_DIR = LOGS_DIR / "email_queue"
WHATSAPP_QUEUE_DIR = LOGS_DIR / "whatsapp_queue"

# Monitoring interval in seconds
CHECK_INTERVAL = 10
# ===============================================


def load_approval_history():
    """Load approval history from log file."""
    if APPROVAL_LOG.exists():
        try:
            with open(APPROVAL_LOG, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load approval history: {e}")
    return []


def save_approval_history(history):
    """Save approval history to log file."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(APPROVAL_LOG, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=2, default=str)


def log_approval_action(action_type: str, filename: str, details: dict):
    """Log an approval action to history."""
    history = load_approval_history()

    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action_type,
        "filename": filename,
        "details": details
    }

    history.append(entry)

    # Keep last 500 entries to prevent file bloat
    if len(history) > 500:
        history = history[-500:]

    save_approval_history(history)
    logger.info(f"Logged: {action_type} - {filename}")


def execute_email_action(file_path: Path) -> bool:
    """
    Execute email sending action from approved request.
    Creates a queue file for MCP email server to process.
    """
    logger.info(f"Executing email action: {file_path.name}")

    try:
        content = file_path.read_text(encoding='utf-8')

        # Parse frontmatter (YAML-like metadata)
        email_data = {}
        body_start = 0

        lines = content.split('\n')
        in_frontmatter = False

        for i, line in enumerate(lines):
            if line.strip() == '---':
                if not in_frontmatter:
                    in_frontmatter = True
                else:
                    body_start = i + 1
                    break
            elif in_frontmatter and ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                # Don't strip values that might have intentional spaces
                email_data[key] = value.strip()

        # Extract body (everything after frontmatter)
        body = '\n'.join(lines[body_start:]).strip()
        
        # Remove any remaining markdown headers from body
        body_lines = []
        for line in body.split('\n'):
            if not line.startswith('#') and not line.startswith('---'):
                body_lines.append(line)
        body = '\n'.join(body_lines).strip()

        # Prepare email payload for MCP
        email_payload = {
            "to": email_data.get('to', ''),
            "subject": email_data.get('subject', ''),
            "body": body,
            "cc": email_data.get('cc', ''),
            "is_html": email_data.get('is_html', 'false').lower() == 'true'
        }

        # Validate required fields
        if not email_payload['to'] or not email_payload['subject']:
            logger.error(f"Missing required fields in email: {email_data}")
            log_approval_action("email_validation_failed", file_path.name, {
                "error": "Missing 'to' or 'subject' field"
            })
            return False

        # Save to queue directory for MCP email server
        EMAIL_QUEUE_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        queue_file = EMAIL_QUEUE_DIR / f"{timestamp}_send_email.json"

        with open(queue_file, 'w', encoding='utf-8') as f:
            json.dump(email_payload, f, indent=2)

        logger.info(f"✓ Email queued: {queue_file.name}")
        logger.info(f"  To: {email_payload['to']}")
        logger.info(f"  Subject: {email_payload['subject']}")
        
        log_approval_action("email_queued", file_path.name, {
            "to": email_payload['to'],
            "subject": email_payload['subject'],
            "queue_file": str(queue_file),
            "status": "queued_for_mcp"
        })

        return True

    except Exception as e:
        logger.error(f"✗ Failed to execute email action: {e}")
        log_approval_action("email_failed", file_path.name, {"error": str(e)})
        return False


def execute_whatsapp_reply(file_path: Path) -> bool:
    """
    Execute WhatsApp reply action from approved request.
    Creates a queue file for WhatsApp sender to process.
    """
    logger.info(f"Executing WhatsApp reply: {file_path.name}")

    try:
        content = file_path.read_text(encoding='utf-8')

        # Parse frontmatter
        whatsapp_data = {}
        body_start = 0

        lines = content.split('\n')
        in_frontmatter = False

        for i, line in enumerate(lines):
            if line.strip() == '---':
                if not in_frontmatter:
                    in_frontmatter = True
                else:
                    body_start = i + 1
                    break
            elif in_frontmatter and ':' in line:
                key, value = line.split(':', 1)
                whatsapp_data[key.strip()] = value.strip()

        # Extract reply message
        reply_message = '\n'.join(lines[body_start:]).strip()

        # Prepare WhatsApp payload
        whatsapp_payload = {
            "recipient": whatsapp_data.get('recipient', ''),
            "chat_name": whatsapp_data.get('chat_name', ''),
            "message": reply_message,
            "original_message_id": whatsapp_data.get('original_message_id', '')
        }

        # Validate required fields
        if not whatsapp_payload['recipient'] or not whatsapp_payload['message']:
            logger.error(f"Missing required fields in WhatsApp reply: {whatsapp_data}")
            log_approval_action("whatsapp_validation_failed", file_path.name, {
                "error": "Missing 'recipient' or 'message' field"
            })
            return False

        # Save to queue directory
        WHATSAPP_QUEUE_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        queue_file = WHATSAPP_QUEUE_DIR / f"{timestamp}_send_whatsapp.json"

        with open(queue_file, 'w', encoding='utf-8') as f:
            json.dump(whatsapp_payload, f, indent=2)

        logger.info(f"✓ WhatsApp reply queued: {queue_file.name}")
        logger.info(f"  To: {whatsapp_payload['recipient']}")
        logger.info(f"  Message: {whatsapp_payload['message'][:50]}...")
        
        log_approval_action("whatsapp_queued", file_path.name, {
            "recipient": whatsapp_payload['recipient'],
            "chat_name": whatsapp_payload['chat_name'],
            "queue_file": str(queue_file),
            "status": "queued_for_sender"
        })

        return True

    except Exception as e:
        logger.error(f"✗ Failed to execute WhatsApp reply: {e}")
        log_approval_action("whatsapp_failed", file_path.name, {"error": str(e)})
        return False


def process_approved_file(file_path: Path) -> bool:
    """
    Process a file moved to Approved folder.
    Determines action type and executes accordingly.
    """
    logger.info(f"Processing approved file: {file_path.name}")

    try:
        content = file_path.read_text(encoding='utf-8')

        # Determine action type based on filename and content
        action_type = determine_action_type(file_path.name, content)

        logger.info(f"Detected action type: {action_type}")

        # Execute based on action type
        success = False
        if action_type == "email":
            success = execute_email_action(file_path)
        elif action_type == "whatsapp":
            success = execute_whatsapp_reply(file_path)
        else:
            logger.warning(f"Unknown action type: {action_type}, treating as generic")
            success = execute_generic_action(file_path, action_type)

        if success:
            # Archive to monthly subfolder
            archive_dir = APPROVED_DIR / datetime.now().strftime('%Y-%m')
            archive_dir.mkdir(parents=True, exist_ok=True)

            archived_path = archive_dir / file_path.name
            shutil.move(str(file_path), str(archived_path))

            log_approval_action("approved_and_executed", file_path.name, {
                "action_type": action_type,
                "archive_path": str(archived_path),
                "executed_at": datetime.now().isoformat()
            })

            logger.info(f"✓ File archived: {archived_path}")
            return True
        else:
            logger.warning(f"✗ Action failed, keeping in Pending_Approval: {file_path.name}")
            return False

    except Exception as e:
        logger.error(f"✗ Error processing approved file: {e}")
        log_approval_action("process_error", file_path.name, {"error": str(e)})
        return False


def determine_action_type(filename: str, content: str) -> str:
    """
    Determine the action type from filename and content.
    
    Priority:
    1. Filename prefix (APPROVAL_EMAIL_, APPROVAL_WHATSAPP_)
    2. Content metadata (action_type field)
    3. Content analysis (to: field, recipient: field)
    """
    filename_upper = filename.upper()
    content_lower = content.lower()

    # Check filename prefix first (most reliable)
    if filename_upper.startswith('APPROVAL_EMAIL_'):
        return "email"
    elif filename_upper.startswith('APPROVAL_WHATSAPP_'):
        return "whatsapp"

    # Check content for action_type field
    if 'action_type: send_email' in content_lower:
        return "email"
    elif 'action_type: send_whatsapp' in content_lower:
        return "whatsapp"
    elif 'action_type: whatsapp_reply' in content_lower:
        return "whatsapp"

    # Check for email indicators
    if 'to:' in content_lower and '@' in content:
        return "email"

    # Check for WhatsApp indicators
    if 'recipient:' in content_lower or 'chat_name:' in content_lower:
        return "whatsapp"

    # Default to generic
    return "generic"


def process_rejected_file(file_path: Path) -> bool:
    """
    Process a file moved to Rejected folder.
    Moves to Done/Rejected/ for record keeping and logs the rejection.
    """
    logger.info(f"Processing rejected file: {file_path.name}")

    try:
        # Read content before moving for logging
        content = file_path.read_text(encoding='utf-8')

        # Extract reason for rejection if available
        rejection_reason = "User moved to Rejected folder"
        if 'rejection_reason:' in content.lower():
            for line in content.split('\n'):
                if 'rejection_reason:' in line.lower():
                    rejection_reason = line.split(':', 1)[1].strip()
                    break

        # Log rejection with details
        log_approval_action("rejected", file_path.name, {
            "reason": rejection_reason,
            "rejected_at": datetime.now().isoformat(),
            "content_preview": content[:300]
        })

        # Move to Done/Rejected/ instead of deleting (for audit trail)
        rejected_archive_dir = DONE_DIR / "Rejected" / datetime.now().strftime('%Y-%m')
        rejected_archive_dir.mkdir(parents=True, exist_ok=True)

        archived_path = rejected_archive_dir / file_path.name
        shutil.move(str(file_path), str(archived_path))

        logger.info(f"✓ Rejected file archived: {archived_path}")
        return True

    except Exception as e:
        logger.error(f"✗ Error processing rejected file: {e}")
        log_approval_action("rejection_error", file_path.name, {"error": str(e)})
        return False


def ensure_directory(path: Path):
    """Ensure path is a directory, handle if it's a file."""
    if path.exists():
        if not path.is_dir():
            # It's a file, rename it and create directory
            backup_path = path.with_suffix(path.suffix + '.bak')
            path.rename(backup_path)
            path.mkdir(parents=True, exist_ok=True)
            logger.warning(f"{path} was a file, renamed to {backup_path} and created directory")
    else:
        path.mkdir(parents=True, exist_ok=True)


def check_pending_folder():
    """Check Pending_Approval folder for files awaiting user decision."""
    ensure_directory(PENDING_DIR)

    files = [f for f in PENDING_DIR.iterdir() if f.is_file()]
    
    if files:
        logger.debug(f"Pending files waiting: {len(files)}")
        for file_path in files:
            logger.debug(f"  - {file_path.name}")


def check_approved_folder():
    """Check Approved folder for newly approved files to execute."""
    ensure_directory(APPROVED_DIR)

    # Get all files directly in Approved (not in subfolders)
    files = [f for f in APPROVED_DIR.iterdir() if f.is_file()]

    for file_path in files:
        process_approved_file(file_path)


def check_rejected_folder():
    """Check Rejected folder for newly rejected files to archive."""
    ensure_directory(REJECTED_DIR)

    # Get all files directly in Rejected (not in subfolders)
    files = [f for f in REJECTED_DIR.iterdir() if f.is_file()]

    for file_path in files:
        process_rejected_file(file_path)


def print_status():
    """Print current status of approval system."""
    pending_count = len([f for f in PENDING_DIR.iterdir() if f.is_file()]) if PENDING_DIR.exists() else 0
    approved_count = len([f for f in APPROVED_DIR.iterdir() if f.is_file()]) if APPROVED_DIR.exists() else 0
    rejected_count = len([f for f in REJECTED_DIR.iterdir() if f.is_file()]) if REJECTED_DIR.exists() else 0

    print(f"\n{'='*60}")
    print(f"  Pending Approval:  {pending_count} file(s)")
    print(f"  Approved (ready):  {approved_count} file(s)")
    print(f"  Rejected (ready):  {rejected_count} file(s)")
    print(f"{'='*60}\n")


def main():
    """Main loop for approval handler - Human-in-the-Loop system."""
    print("=" * 60)
    print("Approval Handler Started (Silver Tier FTE)")
    print("Human-in-the-Loop System")
    print("=" * 60)
    print(f"Pending:    {PENDING_DIR}")
    print(f"Approved:   {APPROVED_DIR}")
    print(f"Rejected:   {REJECTED_DIR}")
    print(f"Done:       {DONE_DIR}")
    print(f"Log:        {APPROVAL_LOG}")
    print(f"\nCheck interval: {CHECK_INTERVAL} seconds")
    print("\nWorkflow:")
    print("  1. Files created in Pending_Approval/ await your decision")
    print("  2. Move to Approved/  → Action executes via MCP")
    print("  3. Move to Rejected/  → Request archived")
    print("\nPress Ctrl+C to stop\n")

    # Ensure all directories exist
    ensure_directory(PENDING_DIR)
    ensure_directory(APPROVED_DIR)
    ensure_directory(REJECTED_DIR)
    ensure_directory(DONE_DIR)
    ensure_directory(LOGS_DIR)
    EMAIL_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    WHATSAPP_QUEUE_DIR.mkdir(parents=True, exist_ok=True)

    # Print initial status
    print_status()

    try:
        while True:
            check_pending_folder()
            check_approved_folder()
            check_rejected_folder()

            # Check every 10 seconds
            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        print("\n\nStopping Approval Handler...")
        print("Any pending approvals will remain in Pending_Approval/")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        logger.info("Approval Handler stopped")


if __name__ == "__main__":
    import time
    main()
