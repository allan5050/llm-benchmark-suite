"""
Console Logging Utility for LLM Optimizer Dashboard

This module provides comprehensive logging capabilities for both server-side and client-side errors,
automatically capturing console logs, errors, and warnings for easier debugging.
"""

import json
import logging
import os
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List
import traceback
import re
from .logging_config import configure_logging

class ConsoleLogger:
    """Automated console logging utility for the dashboard."""
    
    def __init__(self, log_dir: str = "debug_output/console_logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create timestamped log file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"console_logs_{timestamp}.log"
        
        # In-memory log storage for immediate access
        self._log_buffer: List[Dict[str, Any]] = []
        self._buffer_lock = threading.Lock()
        
        # Set up logging using centralized configuration
        self.setup_logging()
        
        # Start background log writer
        self._start_background_writer()
        
    def setup_logging(self):
        """Set up the logging configuration."""
        # Ensure centralized logging is configured first
        configure_logging()
        
        # Create our own file handler for console logs
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create file handler for this specific console logger instance
        file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        
        # Get the root logger and add our file handler
        root_logger = logging.getLogger()
        root_logger.addHandler(file_handler)
        
        # Set up global exception handler to catch ALL unhandled errors
        import sys
        sys.excepthook = self._global_exception_handler
        
        # Log initialization
        self.log_info("Console Logger initialized", {
            "log_file": str(self.log_file),
            "timestamp": datetime.now().isoformat()
        })
    
    def _start_background_writer(self):
        """Start background thread to write logs to JSON file."""
        def writer_thread():
            while True:
                try:
                    time.sleep(5)  # Write every 5 seconds
                    self._flush_buffer_to_file()
                except Exception as e:
                    # Fallback logging if JSON writing fails
                    logging.error(f"Background log writer error: {e}")
        
        thread = threading.Thread(target=writer_thread, daemon=True)
        thread.start()
    
    def _flush_buffer_to_file(self):
        """Flush in-memory logs to JSON file."""
        if not self._log_buffer:
            return
            
        with self._buffer_lock:
            try:
                # Load existing logs
                json_file = self.log_dir / "structured_logs.json"
                existing_logs = []
                
                if json_file.exists():
                    try:
                        with open(json_file, 'r', encoding='utf-8') as f:
                            content = f.read().strip()
                            if content:
                                existing_logs = json.loads(content)
                    except (json.JSONDecodeError, IOError):
                        # If file is corrupted, start fresh
                        existing_logs = []
                
                # Add new logs
                all_logs = existing_logs + self._log_buffer
                
                # Keep only last 1000 logs to prevent file from growing too large
                if len(all_logs) > 1000:
                    all_logs = all_logs[-1000:]
                
                # Write to file atomically
                temp_file = json_file.with_suffix('.tmp')
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(all_logs, f, indent=2, ensure_ascii=False)
                
                # Replace original file
                temp_file.replace(json_file)
                
                # Clear buffer
                self._log_buffer.clear()
                
            except Exception as e:
                logging.error(f"Failed to write structured logs: {e}")
    
    def _global_exception_handler(self, exc_type, exc_value, exc_traceback):
        """Global exception handler to catch ALL unhandled errors."""
        import sys
        if issubclass(exc_type, KeyboardInterrupt):
            # Don't log keyboard interrupts
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        # Log the error
        self.log_error(
            f"Unhandled exception: {exc_type.__name__}: {exc_value}",
            exc_value,
            {"traceback": exc_traceback}
        )
        
        # Call the original exception handler
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
    
    def log_error(self, message: str, error: Optional[Exception] = None, context: Optional[Dict] = None):
        """Log an error with full context."""
        log_data = {
            "type": "ERROR",
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "context": context or {}
        }
        
        if error:
            log_data["error_type"] = type(error).__name__
            log_data["error_message"] = str(error)
            log_data["traceback"] = traceback.format_exc()
        
        # Log to file
        logging.error(f"ERROR: {message}")
        if error:
            logging.error(f"Exception: {type(error).__name__}: {str(error)}")
            logging.error(f"Traceback: {traceback.format_exc()}")
        
        # Add to buffer for JSON writing
        self._add_to_buffer(log_data)
    
    def log_warning(self, message: str, context: Optional[Dict] = None):
        """Log a warning."""
        log_data = {
            "type": "WARNING",
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "context": context or {}
        }
        
        logging.warning(f"WARNING: {message}")
        self._add_to_buffer(log_data)
    
    def log_info(self, message: str, context: Optional[Dict] = None):
        """Log an info message."""
        log_data = {
            "type": "INFO",
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "context": context or {}
        }
        
        logging.info(f"INFO: {message}")
        self._add_to_buffer(log_data)
    
    def log_client_error(self, error_data: Dict[str, Any]):
        """Log client-side (browser) errors."""
        log_data = {
            "type": "CLIENT_ERROR",
            "timestamp": datetime.now().isoformat(),
            "error_data": error_data
        }
        
        logging.error(f"CLIENT ERROR: {error_data.get('message', 'Unknown error')}")
        self._add_to_buffer(log_data)
    
    def _add_to_buffer(self, log_data: Dict[str, Any]):
        """Add log data to in-memory buffer."""
        with self._buffer_lock:
            self._log_buffer.append(log_data)
    

# Global instance
console_logger = ConsoleLogger()

# Global functions for easy access
def log_error(message: str, error: Optional[Exception] = None, context: Optional[Dict] = None):
    """Global function to log errors."""
    console_logger.log_error(message, error, context)

def log_warning(message: str, context: Optional[Dict] = None):
    """Global function to log warnings."""
    console_logger.log_warning(message, context)

def log_info(message: str, context: Optional[Dict] = None):
    """Global function to log info messages."""
    console_logger.log_info(message, context)

def log_client_error(error_data: Dict[str, Any]):
    """Global function to log client-side errors."""
    console_logger.log_client_error(error_data)
