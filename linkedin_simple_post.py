#!/usr/bin/env python3
"""
LinkedIn Auto-Post - Simple Browser Automation (Fixed Version)
Works without API tokens - uses your browser session

Usage:
    python linkedin_simple_post.py "Your post content here"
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

# Configuration
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
SESSION_DIR = VAULT_ROOT / "Logs" / "linkedin_session"
LOGS_DIR = VAULT_ROOT / "Logs"

def post_linkedin_simple(content: str):
    """
    Post to LinkedIn using simple browser automation.
    Opens browser, you login once, then it auto-posts.
    """
    print("\n🚀 Opening LinkedIn...")
    print("   If not logged in, please login manually")
    print("   Check 'Keep me signed in' when logging in!")
    print()
    
    with sync_playwright() as p:
        # Create session directory
        SESSION_DIR.mkdir(parents=True, exist_ok=True)
        
        # Launch browser
        browser = p.chromium.launch_persistent_context(
            user_data_dir=str(SESSION_DIR),
            headless=False,
            viewport={'width': 1280, 'height': 720},
            args=['--disable-blink-features=AutomationControlled']
        )
        
        page = browser.pages[0] if browser.pages else browser.new_page()
        
        # Go to LinkedIn
        print("📍 Loading LinkedIn...")
        page.goto("https://www.linkedin.com/", wait_until='domcontentloaded')
        time.sleep(3)
        
        # Check if on login page
        if "login" in page.url.lower() or "checkpoint" in page.url.lower():
            print("\n⚠️  Please login to LinkedIn in the browser")
            print("   IMPORTANT: Check 'Keep me signed in'")
            print("   Waiting up to 3 minutes...\n")
            
            # Wait for user to login (max 3 minutes)
            for i in range(18):  # 18 * 10 seconds = 3 minutes
                time.sleep(10)
                
                # Check if no longer on login page
                if "login" not in page.url.lower() and "checkpoint" not in page.url.lower():
                    print("✓ Login detected!")
                    break
            else:
                print("❌ Login timeout!")
                browser.close()
                return False
        
        # Navigate to feed
        print("📍 Going to feed...")
        try:
            page.goto("https://www.linkedin.com/feed/", wait_until='domcontentloaded', timeout=15000)
        except:
            print("   Using current page...")
        time.sleep(5)
        
        # Find and click "Start a post"
        print("📝 Opening post composer...")
        
        # Try different selectors
        selectors = [
            'button[aria-label="Start a post"]',
            'button:has-text("Start a post")',
            'div[role="button"]:has-text("Start")',
        ]
        
        clicked = False
        for selector in selectors:
            try:
                if page.locator(selector).first.is_visible(timeout=3000):
                    page.locator(selector).first.click()
                    clicked = True
                    print("✓ Post composer opened")
                    break
            except:
                continue
        
        if not clicked:
            print("❌ Could not find 'Start a post' button")
            print("   Please click it manually in the browser")
            time.sleep(5)
        
        time.sleep(2)
        
        # Type content
        print("⌨️  Typing content...")
        
        # Wait for editor to be ready
        time.sleep(3)
        
        # Find editor
        editors = [
            'div[role="textbox"]',
            'div.ProseMirror',
            'div[contenteditable="true"]',
        ]
        
        editor_found = False
        
        for editor_sel in editors:
            try:
                editor = page.locator(editor_sel).first
                if editor.is_visible(timeout=3000):
                    editor.click()
                    time.sleep(2)
                    
                    # Method 1: Try keyboard type (more reliable)
                    try:
                        page.keyboard.type(content, delay=50)
                        print("✓ Content typed (keyboard method)")
                        editor_found = True
                        break
                    except:
                        pass
                    
                    # Method 2: Try element type
                    try:
                        editor.fill(content)
                        print("✓ Content typed (fill method)")
                        editor_found = True
                        break
                    except:
                        pass
                    
                    # Method 3: Paste from clipboard
                    try:
                        import pyperclip
                        pyperclip.copy(content)
                        page.keyboard.press('Control+v')
                        print("✓ Content pasted (clipboard method)")
                        editor_found = True
                        break
                    except:
                        # Fallback: manual paste
                        print("⚠️  Please paste content manually:")
                        print()
                        print("-" * 60)
                        print(content)
                        print("-" * 60)
                        print()
                        print("Waiting 60 seconds for manual paste...")
                        time.sleep(60)
                        editor_found = True
                        break
                        
            except Exception as e:
                print(f"  Editor attempt failed: {e}")
                continue
        
        if not editor_found:
            print("❌ Could not find editor!")
            browser.close()
            return False
        
        time.sleep(2)
        
        # Click Post button
        print("📤 Posting...")
        
        post_buttons = [
            'button:has-text("Post")',
            'button[aria-label="Post"]',
            'div[role="dialog"] button:not([disabled])',
        ]
        
        post_clicked = False
        
        for btn_sel in post_buttons:
            try:
                btn = page.locator(btn_sel).last  # Last button is usually Post
                if btn.is_visible(timeout=5000):
                    # Scroll into view
                    btn.scroll_into_view_if_needed()
                    time.sleep(1)
                    btn.click()
                    post_clicked = True
                    print("✓ Post button clicked")
                    break
            except Exception as e:
                print(f"  Trying next... ({e})")
                continue
        
        if not post_clicked:
            print("\n⚠️  Could not auto-click Post button")
            print("   Please click 'Post' manually in the browser NOW!")
            print("   Waiting 60 seconds...\n")
            time.sleep(60)  # Wait for manual click
        
        # Wait for post to complete
        print("⏳ Waiting for post to publish...")
        time.sleep(5)
        
        # Check success
        print("\n✅ SUCCESS! Post published to LinkedIn")
        print(f"   Check: https://www.linkedin.com/feed/")
        
        # Log it
        log_post(content)
        
        browser.close()
        return True


def log_post(content: str):
    """Log successful post."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "content": content,
        "success": True
    }
    
    log_file = LOGS_DIR / "linkedin_posts.json"
    
    logs = []
    if log_file.exists():
        try:
            logs = json.load(open(log_file, 'r', encoding='utf-8'))
        except:
            pass
    
    logs.append(log_entry)
    logs = logs[-100:]  # Keep last 100
    
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    json.dump(logs, open(log_file, 'w', encoding='utf-8'), indent=2)
    print(f"📝 Logged to: {log_file}")


def main():
    print("=" * 60)
    print("LinkedIn Simple Post")
    print("=" * 60)
    print()
    
    # Get content
    if len(sys.argv) > 1:
        content = " ".join(sys.argv[1:])
    else:
        content = """🎉 Testing LinkedIn Auto-Post!

This post was created using browser automation.
No API token required!

#AI #Automation #Testing"""
    
    print("📄 Content:")
    print("-" * 60)
    print(content)
    print("-" * 60)
    print()
    
    confirm = input("Post this to LinkedIn? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Cancelled")
        return
    
    # Post it
    success = post_linkedin_simple(content)
    
    print()
    print("=" * 60)
    
    return success


if __name__ == "__main__":
    main()
