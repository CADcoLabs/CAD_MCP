#!/usr/bin/env python
"""View the panel creation diagnostic log in real-time."""

import time
import sys
from pathlib import Path

log_file = Path(__file__).parent.parent / "logs" / "PANEL_CREATION_LOG.txt"

if not log_file.exists():
    print(f"❌ Log file not found: {log_file}")
    print("   Start the Gradio UI (demo_run.cmd) and create a panel to generate logs.")
    sys.exit(1)

print(f"📋 Viewing Panel Creation Log: {log_file}")
print("=" * 80)

# Watch mode: continuously display new lines
if len(sys.argv) > 1 and sys.argv[1] == "--watch":
    print("(Watching for new entries... Press Ctrl+C to stop)")
    last_size = 0
    while True:
        try:
            current_size = log_file.stat().st_size
            if current_size > last_size:
                with open(log_file, "r", encoding="utf-8") as f:
                    f.seek(last_size)
                    new_lines = f.read()
                    if new_lines:
                        print(new_lines, end="")
                    last_size = current_size
            time.sleep(0.5)
        except KeyboardInterrupt:
            print("\n✓ Stopped watching log file")
            break
else:
    # Read entire log
    with open(log_file, "r", encoding="utf-8") as f:
        content = f.read()
        print(content)
    print("=" * 80)
    print(f"📄 Log file size: {len(content)} bytes")
    print("💡 To watch in real-time: python view_panel_log.py --watch")
