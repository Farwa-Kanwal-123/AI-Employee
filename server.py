#!/usr/bin/env python3
"""
FTE Silver Tier - Master Server
Run this ONE file and everything starts automatically!

What it runs:
- Gmail Watcher
- WhatsApp Watcher
- Approval Handler
- Process Needs Action (every 30 min)
- LinkedIn Auto-Post (Mon/Wed/Fri 10 AM)
"""

import subprocess
import threading
import time
import signal
import sys
from pathlib import Path
from datetime import datetime

# Configuration
VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
LOGS_DIR = VAULT_ROOT / "Logs"

# Create logs directory
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Stop flag
stop_all = False

def log(message):
    """Print with timestamp."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {message}")

def run_gmail_watcher():
    """Run Gmail Watcher."""
    log("📧 Starting Gmail Watcher...")
    try:
        subprocess.run([sys.executable, str(VAULT_ROOT / "Gmail_Watcher.py")])
    except Exception as e:
        log(f"❌ Gmail Watcher error: {e}")

def run_whatsapp_watcher():
    """Run WhatsApp Watcher."""
    log("💬 Starting WhatsApp Watcher...")
    try:
        subprocess.run([sys.executable, str(VAULT_ROOT / "whatsapp_watcher.py")])
    except Exception as e:
        log(f"❌ WhatsApp Watcher error: {e}")

def run_approval_handler():
    """Run Approval Handler."""
    log("✅ Starting Approval Handler...")
    try:
        subprocess.run([sys.executable, str(VAULT_ROOT / "approval_handler.py")])
    except Exception as e:
        log(f"❌ Approval Handler error: {e}")

def run_process_needs_action():
    """Run Process Needs Action periodically."""
    log("🔄 Starting Process Needs Action (every 30 min)...")
    while not stop_all:
        try:
            log("Running process_needs_action.py...")
            subprocess.run([sys.executable, str(VAULT_ROOT / "process_needs_action.py")], timeout=300)
            log("✓ Process complete")
        except Exception as e:
            log(f"⚠️  Process error: {e}")
        
        # Wait 30 minutes
        for _ in range(1800):  # 30 min * 60 sec
            if stop_all:
                break
            time.sleep(1)

def run_linkedin_scheduler():
    """Run LinkedIn Auto-Post on schedule (Mon/Wed/Fri 10 AM)."""
    log("📱 Starting LinkedIn Scheduler (Mon/Wed/Fri 10 AM)...")
    
    while not stop_all:
        now = datetime.now()
        
        # Check if Monday, Wednesday, or Friday at 10:00 AM
        if now.weekday() in [0, 2, 4] and now.hour == 10 and now.minute == 0:
            log("📱 Running LinkedIn Auto-Post...")
            try:
                subprocess.run([sys.executable, str(VAULT_ROOT / "linkedin_auto_post.py"), "--schedule"], timeout=300)
                log("✓ LinkedIn post complete")
            except Exception as e:
                log(f"⚠️  LinkedIn error: {e}")
            
            # Wait 5 minutes to avoid multiple runs
            for _ in range(300):
                if stop_all:
                    break
                time.sleep(1)
        
        # Check every minute
        time.sleep(60)

def run_dashboard_auto_update():
    """Auto-update dashboard every 2 minutes."""
    log("📊 Starting Dashboard Auto-Update (every 2 min)...")
    
    # Import the updater
    sys.path.insert(0, str(VAULT_ROOT))
    
    while not stop_all:
        try:
            from dashboard_updater import refresh_dashboard
            refresh_dashboard()
        except Exception as e:
            log(f"⚠️  Dashboard update error: {e}")
        
        # Wait 2 minutes
        for _ in range(120):
            if stop_all:
                break
            time.sleep(1)

def signal_handler(sig, frame):
    """Handle Ctrl+C."""
    global stop_all
    log("\n\n🛑 Stopping all services...")
    stop_all = True
    log("Goodbye!")
    sys.exit(0)

def main():
    """Main function - starts all services."""
    print("=" * 60)
    print("🚀 FTE SILVER TIER - MASTER SERVER")
    print("=" * 60)
    print()
    print("Starting all services...")
    print()
    
    # Register Ctrl+C handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Start all services in threads
    threads = [
        threading.Thread(target=run_gmail_watcher, daemon=True),
        threading.Thread(target=run_whatsapp_watcher, daemon=True),
        threading.Thread(target=run_approval_handler, daemon=True),
        threading.Thread(target=run_process_needs_action, daemon=True),
        threading.Thread(target=run_linkedin_scheduler, daemon=True),
        threading.Thread(target=run_dashboard_auto_update, daemon=True),
    ]
    
    for thread in threads:
        thread.start()
        time.sleep(1)  # Stagger startup
    
    log("✅ All services started!")
    log("Press Ctrl+C to stop\n")
    
    # Keep main thread alive
    while not stop_all:
        time.sleep(1)

if __name__ == "__main__":
    main()
