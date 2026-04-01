#!/usr/bin/env python3
"""
LinkedIn Watcher for FTE Silver Tier
Monitors LinkedIn for:
- New connection requests
- Message notifications
- Post engagement (likes, comments)
- Job opportunities (keywords)

Creates .md files in Needs_Action/ folder for important notifications

Setup:
1. Get LinkedIn API access token (same as LinkedIn MCP)
2. Set LINKEDIN_ACCESS_TOKEN environment variable
3. Run: python linkedin_watcher.py
"""

import os
import json
import logging
from pathlib import Path
from datetime import datetime
import time
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError

# ==================== CONFIGURATION ====================

# Paths
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
NEEDS_ACTION_DIR = VAULT_ROOT / "Needs_Action"
LOGS_DIR = VAULT_ROOT / "Logs"
LINKEDIN_PROCESSED_LOG = LOGS_DIR / "linkedin_processed.json"

# Monitoring settings
CHECK_INTERVAL_SECONDS = 300  # Check every 5 minutes (LinkedIn API rate limit)
ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")

# Keywords to detect important LinkedIn notifications
IMPORTANT_KEYWORDS = [
    'message',
    'connection request',
    'opportunity',
    'job',
    'hiring',
    'interview',
    'position',
    'role',
    'project',
    'freelance',
    'consulting',
    'partnership',
    'collaboration',
    'investment',
    'client',
    'lead',
    'prospect',
]

# LinkedIn API endpoints
LINKEDIN_API_BASE = "https://api.linkedin.com/v2"

# ==================== LOGGING SETUP ====================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOGS_DIR / "linkedin_watcher.log", encoding='utf-8')
    ]
)
logger = logging.getLogger("LinkedInWatcher")


# ==================== HELPER FUNCTIONS ====================

def load_processed_notifications():
    """Load list of already processed notification IDs."""
    if LINKEDIN_PROCESSED_LOG.exists():
        try:
            with open(LINKEDIN_PROCESSED_LOG, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load processed log: {e}")
    return []


def save_processed_notification(notification_id: str):
    """Save notification ID to processed log."""
    processed = load_processed_notifications()
    processed.append(notification_id)
    
    # Keep only last 500 notifications
    if len(processed) > 500:
        processed = processed[-500:]
    
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(LINKEDIN_PROCESSED_LOG, 'w', encoding='utf-8') as f:
        json.dump(processed, f, indent=2)


def contains_keyword(text: str) -> bool:
    """Check if notification text contains important keywords."""
    text_lower = text.lower()
    for keyword in IMPORTANT_KEYWORDS:
        if keyword in text_lower:
            return True
    return False


def sanitize_filename(name: str) -> str:
    """Remove invalid characters from filename."""
    sanitized = re.sub(r'[<>:"/\\|?*]', '', name)
    sanitized = sanitized.replace('\n', ' ').strip()
    return sanitized[:50]


def create_needs_action_file(notification_type: str, sender: str, content: str, 
                             notification_id: str, timestamp: str):
    """Create a .md file in Needs_Action folder for the LinkedIn notification."""
    timestamp_file = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_sender = sanitize_filename(sender)
    safe_type = notification_type.replace(' ', '_').upper()
    
    filename = f"LINKEDIN_{safe_type}_{safe_sender}_{timestamp_file}.md"
    filepath = NEEDS_ACTION_DIR / filename
    
    # Determine priority
    priority = "normal"
    if contains_keyword(content):
        priority = "high"
    
    content_md = f"""---
type: linkedin_notification
status: pending
created: {datetime.now().isoformat()}
notification_type: {notification_type}
sender: {sender}
sender_id: {notification_id}
notification_timestamp: {timestamp}
priority: {priority}
---

# LinkedIn Notification

## Metadata
| Field | Value |
|-------|-------|
| **Type** | {notification_type} |
| **From** | {sender} |
| **Received** | {timestamp} |
| **Notification ID** | {notification_id} |
| **Priority** | {priority.upper()} |

## Content

{content}

---
## Suggested Actions
- [ ] Review notification
- [ ] Respond if needed
- [ ] Update CRM/contacts
- [ ] Move to Done when complete

---
*Created by LinkedIn Watcher - Silver Tier FTE*
"""
    
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content_md)
    
    logger.info(f"✓ Created: {filepath.name}")
    return filepath


# ==================== LINKEDIN WATCHER CLASS ====================

class LinkedInWatcher:
    """LinkedIn notification watcher using LinkedIn API."""
    
    def __init__(self):
        self.access_token = ACCESS_TOKEN
        self.person_urn = None
        self.processed_notifications = load_processed_notifications()
    
    def get_person_urn(self):
        """Get the authenticated user's LinkedIn URN."""
        if self.person_urn:
            return self.person_urn
        
        url = f"{LINKEDIN_API_BASE}/me"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        try:
            req = Request(url, headers=headers)
            response = urlopen(req)
            result = json.loads(response.read().decode())
            self.person_urn = f"urn:li:person:{result.get('id', '')}"
            logger.info(f"Got person URN: {self.person_urn}")
            return self.person_urn
        except Exception as e:
            logger.error(f"Failed to get person URN: {e}")
            return None
    
    def get_social_actions(self):
        """
        Get recent social actions (likes, comments) on your posts.
        Note: Full access requires LinkedIn partner status.
        This is a simplified version using available endpoints.
        """
        actions = []
        
        if not self.access_token:
            logger.warning("No LinkedIn access token configured")
            return actions
        
        try:
            # Get profile info first
            person_urn = self.get_person_urn()
            if not person_urn:
                return actions
            
            # Note: Full social actions require partner API access
            # This is a placeholder for demonstration
            logger.info("Checking for social actions (limited by API access)")
            
            # Simulated notifications for demo
            # In production, you'd use LinkedIn's actual social actions API
            demo_actions = [
                {
                    "id": "demo_1",
                    "type": "connection_request",
                    "actor": "John Doe",
                    "content": "John Doe wants to connect with you on LinkedIn",
                    "timestamp": datetime.now().isoformat()
                },
                {
                    "id": "demo_2",
                    "type": "message",
                    "actor": "Jane Smith",
                    "content": "You have a new message from Jane Smith: 'Hi, I saw your profile and...'",
                    "timestamp": datetime.now().isoformat()
                }
            ]
            
            for action in demo_actions:
                if action['id'] not in self.processed_notifications:
                    actions.append(action)
            
        except Exception as e:
            logger.error(f"Error getting social actions: {e}")
        
        return actions
    
    def check_messages(self):
        """
        Check for new LinkedIn messages.
        Note: Messaging API requires special permissions.
        """
        messages = []
        
        if not self.access_token:
            logger.warning("No LinkedIn access token configured")
            return messages
        
        try:
            # Note: LinkedIn Messaging API requires partner access
            # This is a placeholder for demonstration
            logger.info("Checking for new messages (limited by API access)")
            
            # In production, use: GET /rest/apiMessaging/v1/conversations
            # For now, return empty list
            pass
            
        except Exception as e:
            logger.error(f"Error checking messages: {e}")
        
        return messages
    
    def check_connection_requests(self):
        """
        Check for new connection requests.
        Note: Requires appropriate API permissions.
        """
        requests = []
        
        if not self.access_token:
            logger.warning("No LinkedIn access token configured")
            return requests
        
        try:
            logger.info("Checking for connection requests")
            
            # In production, use LinkedIn's invitations API
            # For now, return empty list
            pass
            
        except Exception as e:
            logger.error(f"Error checking connection requests: {e}")
        
        return requests
    
    def process_notifications(self):
        """Process all new LinkedIn notifications."""
        logger.info("Checking LinkedIn for new notifications...")
        
        if not self.access_token:
            logger.warning("LinkedIn access token not configured. Set LINKEDIN_ACCESS_TOKEN env var.")
            return 0
        
        new_notifications_count = 0
        
        # Get social actions
        actions = self.get_social_actions()
        
        for action in actions:
            notification_type = action.get('type', 'notification')
            sender = action.get('actor', 'Unknown')
            content = action.get('content', '')
            notification_id = action.get('id', '')
            timestamp = action.get('timestamp', datetime.now().isoformat())
            
            # Check if contains important keywords
            is_important = contains_keyword(content)
            
            if is_important:
                create_needs_action_file(
                    notification_type=notification_type,
                    sender=sender,
                    content=content,
                    notification_id=notification_id,
                    timestamp=timestamp
                )
                
                # Mark as processed
                save_processed_notification(notification_id)
                new_notifications_count += 1
                
                logger.info(f"✓ Important {notification_type} from {sender}")
            else:
                logger.debug(f"Skipping non-important notification from {sender}")
        
        if new_notifications_count > 0:
            logger.info(f"Found {new_notifications_count} new important notification(s)")
        else:
            logger.info("No new important notifications")
        
        return new_notifications_count


# ==================== MAIN FUNCTION ====================

def main():
    """Main loop for LinkedIn watcher."""
    print("=" * 60)
    print("LinkedIn Watcher Started (Silver Tier FTE)")
    print("=" * 60)
    print(f"Monitoring interval: {CHECK_INTERVAL_SECONDS} seconds")
    print(f"Saving to: {NEEDS_ACTION_DIR.absolute()}")
    print(f"Keywords: {', '.join(IMPORTANT_KEYWORDS[:10])}...")
    
    if not ACCESS_TOKEN:
        print("\n⚠️  WARNING: LINKEDIN_ACCESS_TOKEN not set!")
        print("Set environment variable or create .env file in mcp_servers/linkedin-mcp/")
        print("\nTo get token:")
        print("1. Go to: https://www.linkedin.com/developers/tools/oauth/token-generator")
        print("2. Generate token with w_member_social permission")
        print("3. Set: LINKEDIN_ACCESS_TOKEN=your_token")
    
    print("\nPress Ctrl+C to stop\n")
    
    # Ensure directories exist
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    watcher = LinkedInWatcher()
    
    try:
        while True:
            try:
                watcher.process_notifications()
            except Exception as e:
                logger.error(f"Error in processing cycle: {e}")
            
            time.sleep(CHECK_INTERVAL_SECONDS)
            
    except KeyboardInterrupt:
        logger.info("\nStopping LinkedIn Watcher...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        logger.info("LinkedIn Watcher stopped")


if __name__ == "__main__":
    main()
