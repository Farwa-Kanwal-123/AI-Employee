"""
Gmail Watcher for FTE Silver Tier
Monitors Gmail for unread important emails and creates .md files in Needs_Action/
"""

import os
import base64
from datetime import datetime
from pathlib import Path
import json
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Configuration
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 
          'https://www.googleapis.com/auth/gmail.modify']
CREDENTIALS_FILE = 'credentials.json'
TOKEN_FILE = 'token.json'
NEEDS_ACTION_DIR = Path('Needs_Action')
PROCESSED_LOG = Path('Logs/processed_emails.json')

# Polling interval in seconds
POLL_INTERVAL = 60

# Labels that indicate importance
IMPORTANT_LABELS = [
    'IMPORTANT',
    'INBOX',
    'UNREAD',
    'STARRED',
]


def get_gmail_service():
    """Authenticate and build Gmail service."""
    creds = None
    token_path = Path(TOKEN_FILE)
    credentials_path = Path(CREDENTIALS_FILE)
    
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        token_path.parent.mkdir(parents=True, exist_ok=True)
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)


def get_processed_emails():
    """Load list of already processed email IDs."""
    if PROCESSED_LOG.exists():
        with open(PROCESSED_LOG, 'r') as f:
            return json.load(f)
    return []


def save_processed_email(email_id):
    """Save email ID to processed log."""
    processed = get_processed_emails()
    processed.append(email_id)
    
    # Keep only last 1000 IDs to prevent file bloat
    if len(processed) > 1000:
        processed = processed[-1000:]
    
    PROCESSED_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_LOG, 'w') as f:
        json.dump(processed, f, indent=2)


def decode_base64_url(data):
    """Decode URL-safe base64 encoded string."""
    return base64.urlsafe_b64decode(data + '=' * (-len(data) % 4)).decode('utf-8', errors='replace')


def extract_email_body(payload):
    """Extract plain text body from email payload."""
    body = ""
    
    # Try to find plain text part
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain' and 'body' in part:
                if 'data' in part['body']:
                    body = decode_base64_url(part['body']['data'])
                    break
                elif 'attachmentId' not in part['body']:
                    # Empty body
                    body = ""
        
        # If no plain text, try HTML
        if not body:
            for part in payload['parts']:
                if part['mimeType'] == 'text/html' and 'body' in part:
                    if 'data' in part['body']:
                        body = decode_base64_url(part['body']['data'])
                        # Simple HTML tag removal
                        body = ''.join(tag for tag in body if tag not in '<>')
                        break
    
    elif 'body' in payload and 'data' in payload['body']:
        body = decode_base64_url(payload['body']['data'])
    
    return body


def create_needs_action_file(email_data):
    """Create a .md file in Needs_Action folder for the email."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_subject = "".join(c for c in email_data['subject'] if c.isalnum() or c in ' -_')[:50]
    filename = f"{timestamp}_email_{safe_subject}.md"
    
    content = f"""---
type: email
status: needs_action
created: {datetime.now().isoformat()}
---

# Email: {email_data['subject']}

## Metadata
| Field | Value |
|-------|-------|
| **From** | {email_data['from']} |
| **To** | {email_data['to']} |
| **Date** | {email_data['date']} |
| **Email ID** | {email_data['id']} |
| **Thread ID** | {email_data['threadId']} |

## Content

{email_data['body']}

---
*Created by Gmail Watcher - Silver Tier FTE*
"""
    
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    filepath = NEEDS_ACTION_DIR / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Created: {filepath}")
    return filepath


def check_emails():
    """Check for new unread important emails."""
    try:
        service = get_gmail_service()
        processed = get_processed_emails()
        
        # Search for unread emails in inbox
        query = 'is:unread in:inbox'
        
        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=10
        ).execute()
        
        messages = results.get('messages', [])
        new_emails_count = 0
        
        for message in messages:
            msg_id = message['id']
            
            # Skip if already processed
            if msg_id in processed:
                continue
            
            # Get full message details
            msg = service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()
            
            # Extract headers
            headers = msg['payload']['headers']
            email_data = {
                'id': msg_id,
                'threadId': msg['threadId'],
                'subject': '',
                'from': '',
                'to': '',
                'date': '',
                'body': '',
                'labels': msg['labelIds']
            }
            
            for header in headers:
                name = header['name'].lower()
                value = header['value']
                if name == 'subject':
                    email_data['subject'] = value
                elif name == 'from':
                    email_data['from'] = value
                elif name == 'to':
                    email_data['to'] = value
                elif name == 'date':
                    email_data['date'] = value
            
            # Extract body
            email_data['body'] = extract_email_body(msg['payload'])
            
            # Create needs action file
            create_needs_action_file(email_data)
            
            # Mark as processed
            save_processed_email(msg_id)
            new_emails_count += 1
        
        if new_emails_count > 0:
            print(f"Processed {new_emails_count} new email(s)")
        else:
            print("No new emails")
        
        return new_emails_count
        
    except HttpError as error:
        print(f'An error occurred: {error}')
        return 0


def main():
    """Main loop for Gmail watcher."""
    print("Gmail Watcher started (Silver Tier FTE)")
    print(f"Monitoring for unread emails every {POLL_INTERVAL} seconds")
    print(f"Saving to: {NEEDS_ACTION_DIR.absolute()}")
    print("Press Ctrl+C to stop\n")
    
    try:
        while True:
            check_emails()
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("\nGmail Watcher stopped")


if __name__ == '__main__':
    main()
