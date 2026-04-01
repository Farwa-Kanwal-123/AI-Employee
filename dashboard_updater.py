#!/usr/bin/env python3
"""
Dashboard Updater for FTE Silver Tier
Updates Dashboard.md with real-time status and recent activity
"""

from pathlib import Path
from datetime import datetime
import re

VAULT_ROOT = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
DASHBOARD_FILE = VAULT_ROOT / "Dashboard.md"
NEEDS_ACTION_DIR = VAULT_ROOT / "Needs_Action"
PENDING_APPROVAL_DIR = VAULT_ROOT / "Pending_Approval"
DONE_DIR = VAULT_ROOT / "Done"
LOGS_DIR = VAULT_ROOT / "Logs"

def update_dashboard(activity_text: str = ""):
    """
    Update Dashboard.md with latest status
    
    Args:
        activity_text: New activity to add (optional)
    """
    if not DASHBOARD_FILE.exists():
        create_dashboard()
        return
    
    try:
        # Read current dashboard
        content = DASHBOARD_FILE.read_text(encoding='utf-8')
        
        # Update timestamp
        now = datetime.now()
        content = re.sub(
            r'last_updated: .*',
            f'last_updated: {now.strftime("%Y-%m-%d")}',
            content
        )
        
        # Update pending count
        pending_count = len([f for f in PENDING_APPROVAL_DIR.iterdir() if f.is_file()]) if PENDING_APPROVAL_DIR.exists() else 0
        content = re.sub(
            r'Pending items in Needs_Action: \d+',
            f'Pending items in Needs_Action: {pending_count}',
            content
        )
        
        # Update last activity time
        content = re.sub(
            r'Last activity: .*',
            f'Last activity: {now.strftime("%Y-%m-%d %H:%M:%S")}',
            content
        )
        
        # Add new activity if provided
        if activity_text:
            activity_line = f"- {activity_text} at {now.strftime('%Y-%m-%d %H:%M:%S')}"
            
            # Find Recent Activity section
            if '## Recent Activity' in content:
                lines = content.split('\n')
                new_lines = []
                activity_added = False
                
                for i, line in enumerate(lines):
                    new_lines.append(line)
                    if line.strip() == '## Recent Activity' and not activity_added:
                        # Add new activity as first item
                        new_lines.append(activity_line)
                        activity_added = True
                
                content = '\n'.join(new_lines)
                
                # Keep only last 50 activities
                activity_section = content.split('## Recent Activity')[1].split('##')[0]
                activities = [l for l in activity_section.split('\n') if l.strip().startswith('- Processed') or l.strip().startswith('-')]
                
                if len(activities) > 50:
                    # Remove old activities
                    lines = content.split('\n')
                    activity_count = 0
                    new_lines = []
                    skip_until_next_section = False
                    
                    for line in lines:
                        if '## Recent Activity' in line:
                            skip_until_next_section = False
                            new_lines.append(line)
                        elif skip_until_next_section and line.startswith('##'):
                            skip_until_next_section = False
                            new_lines.append(line)
                        elif '## Recent Activity' in '\n'.join(new_lines[-3:]) and line.strip().startswith('- Processed'):
                            activity_count += 1
                            if activity_count <= 50:
                                new_lines.append(line)
                        elif not skip_until_next_section:
                            new_lines.append(line)
                    
                    content = '\n'.join(new_lines)
        
        # Write updated dashboard
        DASHBOARD_FILE.write_text(content, encoding='utf-8')
        print(f"✓ Dashboard updated: {activity_text[:50] if activity_text else 'Status refresh'}")
        
    except Exception as e:
        print(f"❌ Dashboard update failed: {e}")


def create_dashboard():
    """Create new Dashboard.md if it doesn't exist."""
    now = datetime.now()
    
    dashboard_content = f"""---
title: AI Employee Dashboard
last_updated: {now.strftime("%Y-%m-%d")}
version: silver_tier-1.0
---
# AI Employee Dashboard

## Status
- Pending items in Needs_Action: 0
- Last activity: {now.strftime("%Y-%m-%d %H:%M:%S")}

## Recent Activity
- Dashboard created at {now.strftime("%Y-%m-%d %H:%M:%S")}

## Quick Stats
- Total Processed: 0
- Pending Approvals: 0
- LinkedIn Posts: 0

---
*Last updated: {now.strftime("%Y-%m-%d %H:%M:%S")}*
"""
    
    DASHBOARD_FILE.write_text(dashboard_content, encoding='utf-8')
    print("✓ Dashboard created")


def refresh_dashboard():
    """Refresh dashboard with current stats."""
    now = datetime.now()
    
    # Count items
    needs_action_count = len([f for f in NEEDS_ACTION_DIR.iterdir() if f.is_file()]) if NEEDS_ACTION_DIR.exists() else 0
    pending_count = len([f for f in PENDING_APPROVAL_DIR.iterdir() if f.is_file()]) if PENDING_APPROVAL_DIR.exists() else 0
    done_count = len([f for f in DONE_DIR.iterdir() if f.is_file()]) if DONE_DIR.exists() else 0
    
    # Count LinkedIn posts
    linkedin_log = LOGS_DIR / "linkedin_posts.json"
    linkedin_count = 0
    if linkedin_log.exists():
        try:
            import json
            logs = json.load(open(linkedin_log, 'r', encoding='utf-8'))
            linkedin_count = len(logs)
        except:
            pass
    
    activity_text = f"Dashboard refreshed ({needs_action_count} in Needs_Action, {pending_count} pending approval)"
    update_dashboard(activity_text)
    
    print(f"📊 Dashboard Stats:")
    print(f"   Needs_Action: {needs_action_count}")
    print(f"   Pending Approval: {pending_count}")
    print(f"   Done: {done_count}")
    print(f"   LinkedIn Posts: {linkedin_count}")


if __name__ == "__main__":
    refresh_dashboard()
