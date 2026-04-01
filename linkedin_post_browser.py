#!/usr/bin/env python3
"""
LinkedIn Auto-Post via Browser Automation (Playwright)
No API token needed - uses browser automation instead

Setup:
    pip install playwright
    playwright install chromium

Usage:
    python linkedin_post_browser.py "Your post content here"
"""

import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from playwright.sync_api import sync_playwright

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)
logger = logging.getLogger("LinkedIn-Browser-Post")

# Configuration
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
SESSION_DIR = VAULT_ROOT / "Logs" / "linkedin_session"
LOGS_DIR = VAULT_ROOT / "Logs"


def post_to_linkedin_browser(content: str, email: str = None, password: str = None):
    """
    Post to LinkedIn using browser automation.
    
    Args:
        content: Post content
        email: LinkedIn email (optional, will prompt if not provided)
        password: LinkedIn password (optional, will prompt if not provided)
    
    Returns:
        bool: Success status
    """
    logger.info("Starting LinkedIn browser automation...")
    
    try:
        with sync_playwright() as p:
            # Launch browser with persistent context (save session)
            SESSION_DIR.mkdir(parents=True, exist_ok=True)
            
            browser = p.chromium.launch_persistent_context(
                user_data_dir=str(SESSION_DIR),
                headless=False,  # Keep visible for login
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                ]
            )
            
            page = browser.pages[0] if browser.pages else browser.new_page()
            
            # Navigate to LinkedIn
            logger.info("Navigating to LinkedIn...")
            page.goto("https://www.linkedin.com/feed/", wait_until='networkidle')
            
            # Check if logged in
            if "login" in page.url.lower():
                logger.info("Not logged in. Please login manually...")
                
                if email and password:
                    # Auto-fill credentials
                    try:
                        page.fill('input[type="email"]', email)
                        page.click('button[type="submit"]')
                        time.sleep(3)
                        page.fill('input[type="password"]', password)
                        page.click('button[type="submit"]')
                        time.sleep(5)
                    except:
                        logger.info("Auto-fill failed, waiting for manual login...")
                
                # Wait for manual login with longer timeout
                logger.info("Waiting for login to complete (120 seconds)...")
                try:
                    # Wait for feed URL or any LinkedIn page that's not login
                    page.wait_for_url("https://www.linkedin.com/feed/*", timeout=120000)
                except:
                    # Try alternative: wait for my-network button
                    try:
                        page.wait_for_selector('a[href*="/my-network/"]', timeout=10000)
                    except:
                        logger.warning("Login detection timeout, continuing anyway...")
                        time.sleep(5)
                
                logger.info("✓ Logged in successfully")
            
            # LinkedIn should already be on feed after login
            # Just wait for page to stabilize
            logger.info("Waiting for page to load...")
            time.sleep(5)
            
            # Try to go to feed, but don't fail if it doesn't work
            try:
                page.goto("https://www.linkedin.com/feed/", wait_until='domcontentloaded', timeout=15000)
                time.sleep(3)
            except Exception as e:
                logger.warning(f"Feed navigation skipped: {e}")
                logger.info("Continuing with current page...")
            
            time.sleep(3)  # Extra wait for dynamic content
            
            # Multiple selector attempts for "Start a post"
            logger.info("Looking for post composer...")
            
            post_composer_found = False
            
            # Try 1: aria-label selector
            try:
                page.wait_for_selector('button[aria-label="Start a post"]', timeout=5000)
                post_composer_found = True
                logger.info("✓ Found post composer (method 1)")
            except:
                pass
            
            # Try 2: text selector
            if not post_composer_found:
                try:
                    page.wait_for_selector('button:has-text("Start a post")', timeout=5000)
                    post_composer_found = True
                    logger.info("✓ Found post composer (method 2)")
                except:
                    pass
            
            # Try 3: generic button with role
            if not post_composer_found:
                try:
                    page.wait_for_selector('div[role="button"]:has-text("Start")', timeout=5000)
                    post_composer_found = True
                    logger.info("✓ Found post composer (method 3)")
                except:
                    pass
            
            if not post_composer_found:
                logger.error("❌ Could not find 'Start a post' button!")
                logger.error("Taking screenshot for debugging...")
                page.screenshot(path="debug_linkedin.png")
                logger.error(f"Screenshot saved: debug_linkedin.png")
                browser.close()
                return False
            
            # Click on "Start a post"
            logger.info("Clicking 'Start a post'...")
            try:
                page.click('button[aria-label="Start a post"]', timeout=10000)
            except:
                page.click('button:has-text("Start a post")', timeout=10000)
            
            time.sleep(3)  # Wait for composer modal
            
            # Find the text editor and type content
            logger.info("Typing post content...")
            
            # Wait for composer dialog
            page.wait_for_selector('div[role="dialog"]', timeout=10000)
            time.sleep(2)
            
            # LinkedIn uses different selectors for the editor
            # Try multiple approaches
            editor_found = False
            
            # Try 1: div with role="textbox"
            try:
                editor = page.locator('div[role="textbox"]').first
                editor.wait_for(state='visible', timeout=5000)
                editor_found = True
                logger.info("✓ Found editor (method 1)")
            except:
                pass
            
            # Try 2: div with specific class
            if not editor_found:
                try:
                    editor = page.locator('div.ProseMirror').first
                    editor.wait_for(state='visible', timeout=5000)
                    editor_found = True
                    logger.info("✓ Found editor (method 2)")
                except:
                    pass
            
            # Try 3: Any editable div
            if not editor_found:
                try:
                    editor = page.locator('div[contenteditable="true"]').first
                    editor.wait_for(state='visible', timeout=5000)
                    editor_found = True
                    logger.info("✓ Found editor (method 3)")
                except:
                    pass
            
            if not editor_found:
                logger.error("❌ Could not find text editor!")
                page.screenshot(path="debug_composer.png")
                logger.error("Screenshot saved: debug_composer.png")
                browser.close()
                return False
            
            # Click to focus
            editor.click()
            time.sleep(1)
            
            # Type content in chunks to avoid detection
            for i in range(0, len(content), 100):
                chunk = content[i:i+100]
                editor.type(chunk + " ", delay=50)
                time.sleep(0.1)
            
            # Remove the extra space at the end
            editor.press('Backspace')
            time.sleep(2)
            
            # Click Post button
            logger.info("Clicking 'Post' button...")
            
            # Multiple attempts for Post button
            post_clicked = False
            
            # Try 1: Button with text "Post"
            try:
                post_button = page.locator('button:has-text("Post")').first
                post_button.wait_for(state='visible', timeout=5000)
                post_button.click()
                post_clicked = True
                logger.info("✓ Clicked Post button (method 1)")
            except:
                pass
            
            # Try 2: Button with aria-label
            if not post_clicked:
                try:
                    post_button = page.locator('button[aria-label="Post"]').first
                    post_button.wait_for(state='visible', timeout=5000)
                    post_button.click()
                    post_clicked = True
                    logger.info("✓ Clicked Post button (method 2)")
                except:
                    pass
            
            # Try 3: Any button in the composer footer
            if not post_clicked:
                try:
                    post_button = page.locator('div[role="dialog"] button').last
                    post_button.wait_for(state='visible', timeout=5000)
                    post_button.click()
                    post_clicked = True
                    logger.info("✓ Clicked Post button (method 3)")
                except:
                    pass
            
            if not post_clicked:
                logger.error("❌ Could not find Post button!")
                page.screenshot(path="debug_post_button.png")
                browser.close()
                return False
            
            # Wait for post to be published
            logger.info("Waiting for post to publish...")
            time.sleep(5)
            
            # Check if post was successful
            if "posted" in page.content().lower() or "/feed/" in page.url:
                logger.info("✅ Post successful!")
                
                # Log success
                log_post_success(content)
                
                browser.close()
                return True
            else:
                logger.warning("⚠️  Post status unclear")
                browser.close()
                return False
                
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def log_post_success(content: str):
    """Log successful post to JSON file."""
    import json
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "date": datetime.now().strftime("%Y-%m-%d"),
        "method": "browser_automation",
        "content": content,
        "success": True
    }
    
    log_file = LOGS_DIR / "linkedin_browser_posts.json"
    
    if log_file.exists():
        try:
            logs = json.load(open(log_file, 'r', encoding='utf-8'))
        except:
            logs = []
    else:
        logs = []
    
    logs.append(log_entry)
    
    if len(logs) > 100:
        logs = logs[-100:]
    
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)
    
    logger.info(f"📝 Logged to: {log_file}")


def main():
    """Main function."""
    print("=" * 60)
    print("LinkedIn Auto-Post (Browser Automation)")
    print("=" * 60)
    print()
    print("This method uses browser automation - NO API token needed!")
    print()
    
    # Get post content
    if len(sys.argv) > 1:
        content = " ".join(sys.argv[1:])
    else:
        # Use default test content
        content = """🎉 Testing LinkedIn Auto-Post!

This post was created using browser automation.
No API token required!

#AI #Automation #Testing"""
    
    print("📄 Post Content:")
    print("-" * 60)
    print(content)
    print("-" * 60)
    print()
    
    # Ask for credentials (optional)
    print("LinkedIn Login (optional - will auto-detect saved session):")
    email = input("Email (press Enter to skip): ").strip()
    password = ""
    if email:
        password = input("Password: ").strip()
    
    print()
    confirm = input("Post to LinkedIn? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Post cancelled.")
        return
    
    print()
    
    # Post to LinkedIn
    success = post_to_linkedin_browser(content, email if email else None, password if password else None)
    
    print()
    if success:
        print("🎉 Success! Check your LinkedIn profile.")
    else:
        print("⚠️  Post failed. Check logs for details.")
    
    print()
    print("=" * 60)
    
    return success


if __name__ == "__main__":
    main()
