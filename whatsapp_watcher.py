#!/usr/bin/env python3
"""
WhatsApp Watcher for FTE Silver Tier
Monitors WhatsApp Web for unread messages and creates .md files in Needs_Action/

Requirements:
    pip install playwright
    playwright install chromium
"""

import os
import re
from pathlib import Path
from datetime import datetime
import time
import logging
import json

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# ==================== CONFIGURATION ====================

# Paths
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
NEEDS_ACTION_DIR = VAULT_ROOT / "Needs_Action"
LOGS_DIR = VAULT_ROOT / "Logs"
SESSION_DIR = VAULT_ROOT / "Logs" / "whatsapp_session"
PROCESSED_LOG = LOGS_DIR / "whatsapp_processed.json"

# Monitoring settings
CHECK_INTERVAL_SECONDS = 30
USER_DATA_DIR = str(SESSION_DIR)

# Keywords to detect important messages (case-insensitive)
IMPORTANT_KEYWORDS = [
    'urgent',
    'asap',
    'invoice',
    'payment',
    'help',
    'important',
    'emergency',
    'deadline',
    'meeting',
    'call me',
    'reply',
]

# WhatsApp Web URL
WHATSAPP_WEB_URL = "https://web.whatsapp.com"

# ==================== LOGGING SETUP ====================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOGS_DIR / "whatsapp_watcher.log", encoding='utf-8')
    ]
)
logger = logging.getLogger("WhatsAppWatcher")


# ==================== HELPER FUNCTIONS ====================

def load_processed_messages():
    """Load list of already processed message IDs."""
    if PROCESSED_LOG.exists():
        try:
            with open(PROCESSED_LOG, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load processed log: {e}")
    return []


def save_processed_message(msg_id: str):
    """Save message ID to processed log."""
    processed = load_processed_messages()
    processed.append(msg_id)
    
    # Keep only last 500 messages to prevent file bloat
    if len(processed) > 500:
        processed = processed[-500:]
    
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_LOG, 'w', encoding='utf-8') as f:
        json.dump(processed, f, indent=2)


def contains_keyword(text: str) -> bool:
    """Check if message text contains important keywords."""
    text_lower = text.lower()
    for keyword in IMPORTANT_KEYWORDS:
        if keyword in text_lower:
            return True
    return False


def sanitize_filename(name: str) -> str:
    """Remove invalid characters from filename."""
    # Remove or replace invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '', name)
    sanitized = sanitized.replace('\n', ' ').strip()
    # Limit length
    return sanitized[:50]


def create_needs_action_file(chat_name: str, sender: str, message: str, timestamp: str, msg_id: str):
    """Create a .md file in Needs_Action folder for the WhatsApp message."""
    timestamp_file = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_chat = sanitize_filename(chat_name)
    safe_sender = sanitize_filename(sender)
    
    filename = f"WHATSAPP_{safe_chat}_{timestamp_file}.md"
    filepath = NEEDS_ACTION_DIR / filename
    
    content = f"""---
type: whatsapp
status: pending
created: {datetime.now().isoformat()}
sender: {sender}
chat_name: {chat_name}
message_timestamp: {timestamp}
message_id: {msg_id}
---

# WhatsApp Message

## Metadata
| Field | Value |
|-------|-------|
| **Sender** | {sender} |
| **Chat** | {chat_name} |
| **Received** | {timestamp} |
| **Message ID** | {msg_id} |

## Message Content

{message}

---
## Actions
- [ ] Review message
- [ ] Respond if needed
- [ ] Move to Done when complete

---
*Created by WhatsApp Watcher - Silver Tier FTE*
"""
    
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Created: {filepath.name}")
    return filepath


# ==================== WHATSAPP SCRAPER CLASS ====================

class WhatsAppWatcher:
    """WhatsApp Web watcher using Playwright."""
    
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.processed_messages = load_processed_messages()
    
    def start_browser(self):
        """Start browser with persistent session."""
        logger.info("Starting browser with WhatsApp session...")
        
        playwright = sync_playwright().start()
        
        # Launch Chromium with user data directory for session persistence
        self.browser = playwright.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,  # Keep visible for QR code scan on first run
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-dev-shm-usage'
            ]
        )
        
        logger.info("Browser started")
    
    def navigate_to_whatsapp(self):
        """Navigate to WhatsApp Web."""
        try:
            self.page = self.browser.pages[0] if self.browser.pages else self.browser.new_page()
            self.page.goto(WHATSAPP_WEB_URL, wait_until='networkidle')
            logger.info("Navigated to WhatsApp Web")
            
            # Wait for WhatsApp to load (check for main container)
            try:
                self.page.wait_for_selector('#pane-side', timeout=30000)
                logger.info("WhatsApp Web loaded successfully")
            except PlaywrightTimeout:
                logger.warning("WhatsApp Web not fully loaded - may need QR scan")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error navigating to WhatsApp: {e}")
            return False
    
    def get_unread_chats(self):
        """Get list of chats with unread messages."""
        unread_chats = []
        
        try:
            # Wait for chat list to be available
            self.page.wait_for_selector('#pane-side', timeout=10000)
            
            # Get all chat elements - multiple selector patterns for different WA versions
            chat_selectors = [
                '#pane-side div[role="row"]',
                '#pane-side > div > div > div',
                '#pane-side div[data-testid="chat-list-item"]',
                '#pane-side div._al_d',  # New WhatsApp Web class
            ]
            
            chat_elements = []
            for selector in chat_selectors:
                elements = self.page.query_selector_all(selector)
                if elements:
                    chat_elements = elements
                    logger.info(f"Using selector: {selector}")
                    break
            
            if not chat_elements:
                # Fallback: get all div children
                pane_side = self.page.query_selector('#pane-side')
                if pane_side:
                    chat_elements = pane_side.query_selector_all('div[role="row"], div._al_d')
            
            logger.info(f"Found {len(chat_elements)} total chat elements")
            
            for chat in chat_elements:
                try:
                    # Multiple ways to detect unread - new WhatsApp Web uses different indicators
                    is_unread = False
                    
                    # Method 1: Check for unread badge (green circle)
                    unread_badge = chat.query_selector('span[title="unread message"]')
                    if unread_badge:
                        is_unread = True
                    
                    # Method 2: Check for unread count badge (number)
                    if not is_unread:
                        count_badge = chat.query_selector('div[aria-label*="unread"], span[aria-label*="unread"]')
                        if count_badge:
                            is_unread = True
                    
                    # Method 3: Check for bold text (unread chats are bold)
                    if not is_unread:
                        chat_title = chat.query_selector('div[title][role="gridcell"]')
                        if chat_title:
                            # Unread chats often have specific styling
                            class_name = chat.get_attribute('class') or ''
                            if '_al_b' in class_name or 'P6B2P' in class_name:
                                is_unread = True
                    
                    # Method 4: Check for green dot (unread indicator)
                    if not is_unread:
                        green_dot = chat.query_selector('div._al_f, span._al_f')
                        if green_dot:
                            is_unread = True
                    
                    if is_unread:
                        # Get chat name - try multiple methods
                        chat_name = "Unknown"
                        
                        # Try title attribute
                        title_el = chat.query_selector('div[title]:not([data-testid])')
                        if title_el:
                            chat_name = title_el.get_attribute('title')
                        
                        # Try inner text if title not found
                        if chat_name == "Unknown":
                            text_el = chat.query_selector('span[dir="auto"]')
                            if text_el:
                                chat_name = text_el.inner_text()
                        
                        # Get unread count
                        unread_count = 1
                        count_el = chat.query_selector('span[aria-label]')
                        if count_el:
                            try:
                                count_text = count_el.get_attribute('aria-label')
                                count_match = re.search(r'\d+', count_text)
                                if count_match:
                                    unread_count = int(count_match.group())
                            except:
                                pass
                        
                        unread_chats.append({
                            'name': chat_name,
                            'element': chat,
                            'unread_count': unread_count
                        })
                        logger.info(f"✓ Unread chat found: {chat_name} ({unread_count} messages)")
                        
                except Exception as e:
                    logger.debug(f"Error processing chat element: {e}")
                    continue
            
            logger.info(f"Found {len(unread_chats)} chats with unread messages")
            
        except Exception as e:
            logger.error(f"Error getting unread chats: {e}")
        
        return unread_chats
    
    def get_messages_from_chat(self, chat_element):
        """Get recent messages from a chat using JavaScript evaluation."""
        messages = []
        
        try:
            # Click on the chat to open it
            chat_element.click()
            time.sleep(3)  # Wait for chat to load
            
            # Wait for message container
            try:
                self.page.wait_for_selector('#main footer', timeout=5000)
            except PlaywrightTimeout:
                logger.warning("Could not find message footer")
                return messages
            
            # Use JavaScript to extract all messages at once
            messages_data = self.page.evaluate('''() => {
                const msgs = [];
                const messageElements = document.querySelectorAll('#main div[data-id]');
                
                messageElements.forEach((msg, index) => {
                    const msgId = msg.getAttribute('data-id');
                    if (!msgId) return;
                    
                    // Get sender name
                    let sender = "Unknown";
                    const senderEl = msg.querySelector('div[data-testid="message-sender-name"]');
                    if (senderEl) sender = senderEl.innerText;
                    
                    // Get message text - try multiple approaches
                    let messageText = "";
                    
                    // Method 1: Look for spans with actual message content (not timestamps)
                    const allSpans = msg.querySelectorAll('span');
                    allSpans.forEach(span => {
                        const text = span.innerText.trim();
                        // Skip if it's a timestamp or too short
                        if (text && 
                            text.length > 5 && 
                            text.length < 500 &&
                            !text.match(/^\\d{1,2}:\\d{2}\\s*(AM|PM)?$/i) &&
                            !text.match(/^\\d{1,2}\\/\\d{1,2}\\/\\d{2,4}$/) &&
                            !text.includes('AM') && 
                            !text.includes('PM') &&
                            text !== sender) {
                            messageText += text + " ";
                        }
                    });
                    
                    // Method 2: Try aria-label on message container
                    if (!messageText) {
                        const ariaLabel = msg.getAttribute('aria-label');
                        if (ariaLabel && ariaLabel.length > 10) {
                            messageText = ariaLabel;
                        }
                    }
                    
                    // Method 3: Get text from message bubble divs
                    if (!messageText) {
                        const bubbleDivs = msg.querySelectorAll('div[role="gridcell"]');
                        bubbleDivs.forEach(div => {
                            const text = div.innerText.trim();
                            if (text && 
                                text.length > 5 && 
                                text.length < 500 &&
                                !text.match(/^\\d{1,2}:\\d{2}\\s*(AM|PM)?$/i)) {
                                messageText += text + " ";
                            }
                        });
                    }
                    
                    // Get timestamp
                    let timestamp = "Unknown";
                    const timeEl = msg.querySelector('span[data-testid="message-meta-pre"]');
                    if (timeEl) {
                        timestamp = timeEl.getAttribute('title') || timeEl.innerText;
                    }
                    
                    // Only add if we have meaningful content
                    if (messageText && messageText.trim().length > 5) {
                        msgs.push({
                            id: msgId,
                            sender: sender,
                            text: messageText.trim(),
                            timestamp: timestamp
                        });
                    }
                });
                
                return msgs;
            }''')
            
            logger.info(f"JavaScript extracted {len(messages_data)} messages")
            
            # Debug: Show first few messages
            for i, msg_data in enumerate(messages_data[:3]):
                logger.info(f"Debug msg {i}: '{msg_data.get('text', '')[:100]}'")
            
            # Process extracted messages
            for msg_data in messages_data[-20:]:  # Last 20 messages
                msg_id = msg_data.get('id', '')
                
                if msg_id in self.processed_messages:
                    logger.debug(f"Skipping already processed: {msg_id}")
                    continue
                
                sender = msg_data.get('sender', 'Unknown')
                message_text = msg_data.get('text', '')
                timestamp = msg_data.get('timestamp', 'Unknown')
                
                logger.info(f"Message found: {sender} - '{message_text[:80] if message_text else '(empty)'}...'")
                
                if not message_text or len(message_text) < 5:
                    logger.debug("Skipping empty or too short message")
                    continue
                
                # Check if message contains important keywords
                has_keyword = contains_keyword(message_text)
                logger.info(f"Keyword check: {has_keyword} - Message: '{message_text[:50]}'")
                
                if has_keyword:
                    messages.append({
                        'id': msg_id,
                        'sender': sender,
                        'text': message_text,
                        'timestamp': timestamp
                    })
                    logger.info(f"✓ MATCH: Important message from {sender}: {message_text[:50]}...")
                else:
                    logger.info(f"✗ NO KEYWORD: Message skipped - '{message_text[:50]}'")
            
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        logger.info(f"Returning {len(messages)} matching messages")
        return messages
    
    def go_back_to_chat_list(self):
        """Go back to chat list from open chat."""
        try:
            # Click on back button (usually top left)
            back_button = self.page.query_selector('div[title="Back"]')
            if back_button:
                back_button.click()
                time.sleep(0.5)
        except:
            pass
    
    def process_unread_messages(self):
        """Process all unread messages and create .md files."""
        logger.info("Checking for unread messages...")
        
        unread_chats = self.get_unread_chats()
        new_messages_count = 0
        
        for chat in unread_chats:
            logger.info(f"Processing chat: {chat['name']}")
            
            messages = self.get_messages_from_chat(chat['element'])
            
            for msg in messages:
                create_needs_action_file(
                    chat_name=chat['name'],
                    sender=msg['sender'],
                    message=msg['text'],
                    timestamp=msg['timestamp'],
                    msg_id=msg['id']
                )
                
                # Mark as processed
                save_processed_message(msg['id'])
                self.processed_messages.append(msg['id'])
                new_messages_count += 1
            
            # Go back to chat list
            self.go_back_to_chat_list()
            time.sleep(0.5)
        
        if new_messages_count > 0:
            logger.info(f"Processed {new_messages_count} new important message(s)")
        else:
            logger.info("No new important messages")
        
        return new_messages_count
    
    def close(self):
        """Close browser."""
        try:
            if self.browser:
                self.browser.close()
                logger.info("Browser closed")
        except Exception as e:
            logger.debug(f"Browser already closed: {e}")


# ==================== MAIN FUNCTION ====================

def main():
    """Main loop for WhatsApp watcher."""
    print("=" * 60)
    print("WhatsApp Watcher Started (Silver Tier FTE)")
    print("=" * 60)
    print(f"Monitoring interval: {CHECK_INTERVAL_SECONDS} seconds")
    print(f"Saving to: {NEEDS_ACTION_DIR.absolute()}")
    print(f"Session: {USER_DATA_DIR}")
    print(f"Keywords: {', '.join(IMPORTANT_KEYWORDS)}")
    print("\n⚠️  First run: Scan QR code when browser opens")
    print("Press Ctrl+C to stop\n")
    
    # Ensure directories exist
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    watcher = WhatsAppWatcher()
    
    try:
        # Start browser
        watcher.start_browser()
        
        # Navigate to WhatsApp
        if not watcher.navigate_to_whatsapp():
            logger.warning("Could not load WhatsApp Web. Keep browser open and scan QR if needed.")
        
        logger.info("Starting monitoring loop...")
        
        while True:
            try:
                watcher.process_unread_messages()
            except Exception as e:
                logger.error(f"Error in processing cycle: {e}")
            
            time.sleep(CHECK_INTERVAL_SECONDS)
            
    except KeyboardInterrupt:
        logger.info("\nStopping WhatsApp Watcher...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        watcher.close()
        logger.info("WhatsApp Watcher stopped")


if __name__ == "__main__":
    main()
