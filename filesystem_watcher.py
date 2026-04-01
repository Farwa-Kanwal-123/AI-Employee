import time
import logging
from pathlib import Path
import shutil
from datetime import datetime
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Watcher")

class InboxHandler(FileSystemEventHandler):
    def __init__(self, inbox_path: Path, needs_action_path: Path, logs_path: Path):
        self.inbox = inbox_path
        self.needs_action = needs_action_path
        self.logs = logs_path
        self.processed = set()

        self.logs.mkdir(exist_ok=True)
        self.needs_action.mkdir(exist_ok=True)

    def on_created(self, event):
        if event.is_directory:
            return
        self.process_file(event.src_path)

    def process_file(self, src_path_str):
        src = Path(src_path_str)
        if src.name in self.processed:
            return

        logger.info(f"New file detected in Inbox: {src.name}")

        timestamp = datetime.now().strftime("%Y-%m-%dT%H_%M_%S")
        dest_name = f"FILE_{src.stem}_{timestamp}{src.suffix}"
        dest = self.needs_action / dest_name

        try:
            shutil.copy2(src, dest)
            logger.info(f"Successfully copied to Needs_Action: {dest_name}")
        except Exception as e:
            logger.error(f"ERROR copying file to Needs_Action: {e}")
            return

        # Metadata add
        meta = f"""---
type: file_drop
original_name: {src.name}
created: {datetime.now().isoformat()}
size_bytes: {src.stat().st_size}
---
## Original content follows below

"""
        try:
            with open(dest, 'r+', encoding='utf-8') as f:
                content = f.read()
                f.seek(0)
                f.write(meta + content)
                f.truncate()
            logger.info(f"Metadata added to: {dest_name}")
        except Exception as e:
            logger.error(f"ERROR adding metadata: {e}")

        self.processed.add(src.name)

        # Log file creation
        log_filename = f"task_{timestamp}.md"
        log_path = self.logs / log_filename

        try:
            preview = ""
            try:
                full_text = src.read_text(encoding='utf-8')
                preview = full_text[:600]
                if len(full_text) > 600:
                    preview += "\n... (truncated)"
            except:
                preview = "[Non-text file]"

            log_content = f"""---
task_id: {timestamp}
status: detected
file_name: {src.name}
original_path: {src}
detected_at: {datetime.now().isoformat()}
size_bytes: {src.stat().st_size}
processed_at: null
plan_created: null
---
# Task Lifecycle

**Detected:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**File dropped in Inbox:** {src.name}
**Size:** {src.stat().st_size} bytes

**Preview:**
{preview}

**Status:** detected
**Processed At:** null

**Actions taken:** (will be updated after processing)
- Waiting in Needs_Action

**Next:** Task pending processing
"""

            log_path.write_text(log_content)
            logger.info(f"Initial log created successfully: Logs/{log_filename}")
        except Exception as e:
            logger.error(f"ERROR creating log file: {e}")

def main():
    vault_root = Path(r"D:\Quarter_4\hackathone-0-FTE\silver_tier")
    inbox = vault_root / "Inbox"
    needs_action = vault_root / "Needs_Action"
    logs = vault_root / "Logs"

    inbox.mkdir(exist_ok=True)
    needs_action.mkdir(exist_ok=True)
    logs.mkdir(exist_ok=True)

    handler = InboxHandler(inbox, needs_action, logs)
    observer = PollingObserver(timeout=5)
    observer.schedule(handler, str(inbox), recursive=False)
    observer.start()

    logger.info(f"Monitoring Inbox: {inbox}")
    logger.info("Watcher is running... Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    main()