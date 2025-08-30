#!/usr/bin/env python3
"""
Console Log Viewer for LLM Optimizer Dashboard

This script provides an easy way to view recent console logs, errors, and warnings
without manually checking log files.
"""

import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.utils.console_logger import console_logger

def view_recent_logs(hours: int = 24):
    """View recent logs from the last N hours."""
    print(f"🔍 Viewing logs from the last {hours} hours...")
    print("=" * 60)
    
    recent_logs = console_logger.get_recent_errors(hours)
    
    if not recent_logs:
        print("✅ No logs found in the specified time period.")
        return
    
    for i, log in enumerate(recent_logs, 1):
        print(f"\n📝 Log Entry {i}:")
        print(f"   Type: {log.get('type', 'Unknown')}")
        print(f"   Time: {log.get('timestamp', 'Unknown')}")
        print(f"   Message: {log.get('message', 'No message')}")
        
        if log.get('error_type'):
            print(f"   Error Type: {log['error_type']}")
            print(f"   Error Message: {log['error_message']}")
        
        if log.get('context'):
            print(f"   Context: {log['context']}")
        
        if log.get('error_data'):
            print(f"   Client Error: {log['error_data']}")
        
        print("-" * 40)

def view_log_file():
    """View the current log file."""
    log_file = console_logger.log_file
    
    if not log_file.exists():
        print("[ERROR] No log file found.")
        return
    
    print(f"📄 Viewing log file: {log_file}")
    print("=" * 60)
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            if content.strip():
                print(content)
            else:
                print("📝 Log file is empty.")
    except Exception as e:
        print(f"[ERROR] Error reading log file: {e}")

def clear_old_logs(days: int = 7):
    """Clear logs older than N days."""
    print(f"🧹 Clearing logs older than {days} days...")
    console_logger.clear_old_logs(days)
    print("✅ Old logs cleared.")

def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("🔍 Console Log Viewer for LLM Optimizer Dashboard")
        print("=" * 60)
        print("Usage:")
        print("  python view_logs.py recent [hours]  - View recent logs (default: 24 hours)")
        print("  python view_logs.py file            - View current log file")
        print("  python view_logs.py clear [days]    - Clear old logs (default: 7 days)")
        print("  python view_logs.py all             - View all available logs")
        print("\nExamples:")
        print("  python view_logs.py recent          - View last 24 hours")
        print("  python view_logs.py recent 48       - View last 48 hours")
        print("  python view_logs.py clear 3         - Clear logs older than 3 days")
        return
    
    command = sys.argv[1].lower()
    
    if command == "recent":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        view_recent_logs(hours)
    
    elif command == "file":
        view_log_file()
    
    elif command == "clear":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
        clear_old_logs(days)
    
    elif command == "all":
        view_recent_logs(168)  # 1 week
    
    else:
        print(f"[ERROR] Unknown command: {command}")
        print("Run 'python view_logs.py' for usage information.")

if __name__ == "__main__":
    main()
