#!/usr/bin/env python3
"""
LinkedIn Quick Post - Simple & Reliable
Opens browser, you just press Ctrl+V and Enter!
"""

import sys
import time
import pyperclip
from playwright.sync_api import sync_playwright

print("=" * 60)
print("LinkedIn Quick Post")
print("=" * 60)

# Get content
content = sys.argv[1] if len(sys.argv) > 1 else "Test post from my AI Employee! #AI #Automation"

print(f"\n📄 Content: {content[:50]}...")
print("\n🚀 Opening LinkedIn...")

with sync_playwright() as p:
    browser = p.chromium.launch_persistent_context(
        user_data_dir=r"D:\Quarter_4\hackathone-0-FTE\silver_tier\Logs\linkedin_session",
        headless=False,
        viewport={'width': 1280, 'height': 800}
    )
    
    page = browser.pages[0] if browser.pages else browser.new_page()
    
    # Go to LinkedIn
    page.goto("https://www.linkedin.com/feed/", wait_until='domcontentloaded')
    time.sleep(5)
    
    print("✓ LinkedIn opened")
    print("\n⌨️  Copying content to clipboard...")
    pyperclip.copy(content)
    print("✓ Content ready!")
    
    print("\n" + "=" * 60)
    print("INSTRUCTIONS:")
    print("=" * 60)
    print("1. Click 'Start a post' button (if not already open)")
    print("2. Click in the text box")
    print("3. Press Ctrl+V to paste")
    print("4. Press Ctrl+Enter to post")
    print("=" * 60)
    print("\n⏳ Waiting 60 seconds for you to post...")
    
    time.sleep(60)
    
    browser.close()

print("\n✅ Done! Check LinkedIn")
