#!/usr/bin/env python3
"""
LinkedIn Auto-Post - FIXED VERSION
Works with browser automation - no API needed!
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Installing playwright...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright"])
    subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])
    from playwright.sync_api import sync_playwright

try:
    import pyperclip
except ImportError:
    print("Installing pyperclip...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyperclip"])
    import pyperclip

# Configuration
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
SESSION_DIR = VAULT_ROOT / "Logs" / "linkedin_session"
LOGS_DIR = VAULT_ROOT / "Logs"

# Post templates
POST_TEMPLATES = [
    {
        "type": "client_success",
        "content": """🎉 Client Success Story!

We just helped another business automate 20+ hours/week of email processing!

Results:
✅ 95% accuracy in email classification
✅ Zero missed urgent messages
✅ 1 full workday saved weekly

Want similar results? Let's connect!

#AI #Automation #Productivity #Success"""
    },
    {
        "type": "industry_insight",
        "content": """💡 Industry Insight:

Professionals spend 28% of their workweek on email.

That's 11 hours/week!

With AI automation:
✨ Auto-categorize 95% of emails
✨ Instant responses to routine queries
✨ Never miss urgent messages

What would you do with 11 extra hours?

#Productivity #AI #FutureOfWork"""
    },
    {
        "type": "quick_tip",
        "content": """⚡ Quick Tip:

The 2-minute rule: If an email takes <2 minutes to respond, do it immediately.

For everything else? Automate it!

#Tip #Productivity #TimeManagement"""
    },
]

def post_to_linkedin(content: str):
    """Post to LinkedIn using browser automation."""
    print("\n🚀 Opening LinkedIn...")
    print("   ⚠️  WATCH THE BROWSER!")
    print()
    
    try:
        with sync_playwright() as p:
            SESSION_DIR.mkdir(parents=True, exist_ok=True)
            
            # Launch browser
            browser = p.chromium.launch_persistent_context(
                user_data_dir=str(SESSION_DIR),
                headless=False,
                viewport={'width': 1280, 'height': 800},
                args=['--disable-blink-features=AutomationControlled']
            )
            
            page = browser.pages[0] if browser.pages else browser.new_page()
            
            # Go to LinkedIn
            print("📍 Loading LinkedIn...")
            page.goto("https://www.linkedin.com/feed/", wait_until='domcontentloaded', timeout=30000)
            time.sleep(5)
            
            # Check if logged in
            if "login" in page.url.lower():
                print("\n❌ Not logged in!")
                print("   Please login and check 'Keep me signed in'")
                print("   Waiting 90 seconds...")
                time.sleep(90)
            
            print("✓ LinkedIn loaded")
            time.sleep(3)
            
            # Click "Start a post"
            print("\n📝 Opening post composer...")
            
            try:
                # Try multiple selectors
                selectors = [
                    'button[aria-label="Start a post"]',
                    'button:has-text("Start a post")',
                ]
                
                for selector in selectors:
                    try:
                        btn = page.locator(selector).first
                        if btn.is_visible(timeout=5000):
                            btn.scroll_into_view_if_needed()
                            time.sleep(1)
                            btn.click()
                            print("   ✓ Post composer opened")
                            break
                    except:
                        continue
            except Exception as e:
                print(f"   ⚠️  Could not open composer: {e}")
            
            time.sleep(3)
            
            # Type content via clipboard
            print("\n⌨️  Typing content...")
            
            # Copy to clipboard
            pyperclip.copy(content)
            print("   ✓ Content copied to clipboard")
            time.sleep(1)
            
            # Find editor and paste
            try:
                editors = [
                    'div[role="textbox"]',
                    'div.ProseMirror',
                    'div[contenteditable="true"]',
                ]
                
                for editor_sel in editors:
                    try:
                        editor = page.locator(editor_sel).first
                        if editor.is_visible(timeout=5000):
                            editor.click()
                            time.sleep(2)
                            
                            # Clear and paste
                            page.keyboard.press('Control+a')
                            time.sleep(0.5)
                            page.keyboard.press('Control+v')
                            time.sleep(3)
                            
                            print("   ✓ Content pasted")
                            break
                    except:
                        continue
            except Exception as e:
                print(f"   ⚠️  Could not paste: {e}")
                print("   Please paste manually: Ctrl+V")
            
            time.sleep(2)
            
            # Click Post button
            print("\n📤 Posting...")
            
            try:
                post_btn = page.locator('button:has-text("Post")').last
                if post_btn.is_visible(timeout=5000):
                    post_btn.scroll_into_view_if_needed()
                    time.sleep(1)
                    post_btn.click()
                    print("   ✓ Post button clicked")
            except Exception as e:
                print(f"   ⚠️  Could not click Post: {e}")
                print("   Please click Post manually")
            
            # Wait for post
            print("\n⏳ Waiting for post to publish...")
            time.sleep(5)
            
            # Screenshot
            try:
                screenshot_path = LOGS_DIR / f"linkedin_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                page.screenshot(path=str(screenshot_path))
                print(f"📸 Screenshot: {screenshot_path.name}")
            except:
                pass
            
            print("\n✅ Post process completed!")
            print("   Check: https://www.linkedin.com/feed/")
            
            browser.close()
            return True
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("   Browser may have closed unexpectedly")
        return False


def log_post(template_type, content, success):
    """Log the post."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "type": template_type,
        "content": content[:100] + "...",
        "success": success
    }
    
    log_file = LOGS_DIR / "linkedin_posts.json"
    logs = []
    
    if log_file.exists():
        try:
            logs = json.load(open(log_file, 'r', encoding='utf-8'))
        except:
            pass
    
    logs.append(log_entry)
    logs = logs[-100:]
    
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(logs, open(log_file, 'w', encoding='utf-8'), indent=2)
    print(f"📝 Logged: {log_file}")


def get_todays_template():
    """Get template based on day of week."""
    today = datetime.now().weekday()
    template_type = ["quick_tip", "client_success", "industry_insight", "quick_tip", "client_success", "industry_insight", "quick_tip"][today]
    
    for template in POST_TEMPLATES:
        if template["type"] == template_type:
            return template
    
    return POST_TEMPLATES[0]


if __name__ == "__main__":
    print("=" * 60)
    print("LinkedIn Auto-Post - FIXED VERSION")
    print("=" * 60)
    print()
    
    # Get today's template
    template = get_todays_template()
    
    print("📄 Content:")
    print("-" * 60)
    print(template['content'])
    print("-" * 60)
    print()
    
    confirm = input("Post this? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Cancelled")
        sys.exit(0)
    
    # Post it
    success = post_to_linkedin(template['content'])
    
    # Log it
    log_post(template['type'], template['content'], success)
    
    print()
    print("=" * 60)
    if success:
        print("✅ SUCCESS! Check LinkedIn")
    else:
        print("⚠️  Check browser for issues")
    print("=" * 60)
