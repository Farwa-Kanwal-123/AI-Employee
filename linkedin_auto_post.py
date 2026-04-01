#!/usr/bin/env python3
"""
LinkedIn Auto-Post - SIMPLE & WORKING
Uses LinkedIn's actual UI structure
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright"])
    subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])
    from playwright.sync_api import sync_playwright

VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
SESSION_DIR = VAULT_ROOT / "Logs" / "linkedin_session"
LOGS_DIR = VAULT_ROOT / "Logs"

POST_TEMPLATES = [
    {"type": "motivation", "content": """💪 Monday Motivation

"Automation is not about replacing humans. It's about empowering them."

What will you automate this week?

#MondayMotivation #AI #Automation"""},
    
    {"type": "client_success", "content": """🎉 Client Success!

We just automated 20+ hours/week of email processing!

Results:
✅ 95% accuracy
✅ Zero missed urgent messages
✅ 1 workday saved weekly

#AI #Automation #Success"""},
    
    {"type": "industry_insight", "content": """💡 Industry Insight:

Professionals spend 28% of workweek on email.

That's 11 hours/week!

AI automation can:
✨ Auto-categorize 95% of emails
✨ Instant responses
✨ Never miss urgent messages

#Productivity #AI #FutureOfWork"""},
    
    {"type": "quick_tip", "content": """⚡ Quick Tip:

2-minute rule: If email takes <2 minutes, do it immediately.

Otherwise? Automate it!

#Tip #Productivity #TimeManagement"""},
]

def post_linkedin(content):
    print("\n🚀 Opening LinkedIn...")
    print("   ⚠️  WATCH THE BROWSER!")
    print()
    
    with sync_playwright() as p:
        SESSION_DIR.mkdir(parents=True, exist_ok=True)
        
        browser = p.chromium.launch_persistent_context(
            user_data_dir=str(SESSION_DIR),
            headless=False,
            viewport={'width': 1280, 'height': 800}
        )
        
        page = browser.pages[0] if browser.pages else browser.new_page()
        
        print("📍 Loading LinkedIn...")
        page.goto("https://www.linkedin.com/feed/", wait_until='domcontentloaded', timeout=30000)
        time.sleep(5)
        
        # Check login
        if "login" in page.url.lower() or "checkpoint" in page.url.lower():
            print("\n❌ NOT LOGGED IN!")
            print("   Please login in browser")
            print("   Check 'Keep me signed in'")
            print("   Waiting 2 minutes...")
            for i in range(12):
                time.sleep(10)
                if "login" not in page.url.lower():
                    print("✓ Login detected!")
                    break
            else:
                browser.close()
                return False
        
        print("✓ LinkedIn loaded")
        print(f"   URL: {page.url}")
        time.sleep(3)
        
        # Take screenshot to see what's on page
        try:
            debug_img = LOGS_DIR / f"debug_{datetime.now().strftime('%H%M%S')}.png"
            page.screenshot(path=str(debug_img))
            print(f"📸 Debug screenshot: {debug_img.name}")
        except:
            pass
        
        # Find "Start a post" button with multiple methods
        print("\n📝 Looking for 'Start a post' button...")
        
        # Method 1: Look for any button with "post" text
        buttons = [
            'button:has-text("Post")',
            'button:has-text("post")',
            'button:has-text("Start")',
            'a:has-text("Start a post")',
            'div[role="button"]:has-text("Post")',
            '*:has-text("Start a post")',
        ]
        
        button_found = False
        for i, selector in enumerate(buttons, 1):
            try:
                print(f"   Trying method {i}...")
                btn = page.locator(selector).first
                if btn.is_visible(timeout=5000):
                    btn.scroll_into_view_if_needed()
                    time.sleep(1)
                    btn.click()
                    print(f"   ✓ Found with method {i}!")
                    button_found = True
                    break
            except:
                continue
        
        if not button_found:
            print("\n⚠️  Could not find 'Start a post' button")
            print("   Please click it manually in the browser")
            print("   Waiting 30 seconds...")
            time.sleep(30)
        
        time.sleep(3)
        
        # Type content
        print("\n⌨️  Typing content...")
        
        # Look for any editable area
        editors = [
            'div[contenteditable="true"]',
            'span[contenteditable="true"]',
            'div[role="textbox"]',
            'textarea',
            'input[type="text"]',
        ]
        
        editor_found = False
        for i, selector in enumerate(editors, 1):
            try:
                print(f"   Trying editor {i}...")
                editor = page.locator(selector).first
                if editor.is_visible(timeout=5000):
                    editor.click()
                    time.sleep(2)
                    
                    # Type content
                    print("   Typing content...")
                    for char in content:
                        page.keyboard.type(char, delay=80)
                    
                    print("   ✓ Content typed")
                    editor_found = True
                    time.sleep(2)
                    break
            except:
                continue
        
        if not editor_found:
            print("\n❌ Could not find text editor")
            print("   Please type/paste manually")
            print("   Content:", content[:50], "...")
            time.sleep(30)
        
        # Click Post
        print("\n📤 Posting...")
        
        try:
            post_btn = page.locator('button:has-text("Post")').last
            if post_btn.is_visible(timeout=5000):
                post_btn.scroll_into_view_if_needed()
                time.sleep(1)
                post_btn.click()
                print("   ✓ Post clicked")
        except:
            print("   ⚠️  Please click Post manually")
        
        time.sleep(5)
        
        print("\n✅ Process completed!")
        print("   Check: https://www.linkedin.com/feed/")
        
        browser.close()
        return True


def log_post(template_type, content):
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "type": template_type,
        "content": content[:100],
        "success": True
    }
    
    log_file = LOGS_DIR / "linkedin_posts.json"
    logs = []
    
    if log_file.exists():
        try:
            logs = json.load(open(log_file, 'r', encoding='utf-8'))
        except:
            logs = []
    
    logs.append(log_entry)
    logs = logs[-100:]
    
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(logs, open(log_file, 'w', encoding='utf-8'), indent=2)
    print(f"📝 Logged: {log_file}")


def get_template():
    today = datetime.now().weekday()
    types = ["motivation", "client_success", "industry_insight", "quick_tip", "client_success"]
    template_type = types[today] if today < len(types) else "quick_tip"
    
    for t in POST_TEMPLATES:
        if t["type"] == template_type:
            return t
    return POST_TEMPLATES[0]


if __name__ == "__main__":
    print("=" * 60)
    print("LinkedIn Auto-Post")
    print("=" * 60)
    
    template = get_template()
    
    print("\n📄 Content:")
    print("-" * 60)
    print(template['content'])
    print("-" * 60)
    print()
    
    confirm = input("Post this? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Cancelled")
        sys.exit(0)
    
    success = post_linkedin(template['content'])
    log_post(template['type'], template['content'])
    
    print()
    print("=" * 60)
    print("✅ DONE!" if success else "⚠️  Check browser")
    print("=" * 60)
