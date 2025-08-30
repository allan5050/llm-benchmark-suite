"""
Centralized Logging Configuration for LLM Optimizer

This module provides a single point of configuration for all logging across the application,
preventing duplicate handlers and ensuring consistent logging behavior.
"""

import logging
import colorlog
from typing import Optional
from config.settings import settings

# Global flag to track if logging has been configured
_logging_configured = False

def configure_logging(
    level: Optional[str] = None,
    use_color: bool = True,
    add_file_handler: bool = False,
    log_file: Optional[str] = None
) -> None:
    """
    Configure logging for the application.
    
    This function ensures logging is only configured once, preventing duplicate handlers.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        use_color: Whether to use colored output
        add_file_handler: Whether to add a file handler
        log_file: Path to log file if add_file_handler is True
    """
    global _logging_configured
    
    if _logging_configured:
        return
    
    # Use provided level or default from settings
    log_level = level or settings.log_level
    
    # Create formatter
    if use_color:
        formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(formatter)
    
    # Create handlers list
    handlers = [console_handler]
    
    # Add file handler if requested
    if add_file_handler and log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)  # File handler captures all levels
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Add all handlers
    for handler in handlers:
        root_logger.addHandler(handler)
    
    # Reduce noise from HTTP libraries and web frameworks
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    logging.getLogger("dash").setLevel(logging.WARNING)
    
    # Reduce noise from our own modules when not needed
    if not settings.verbose_logging:
        logging.getLogger("src.dashboard.callbacks.tab_callbacks").setLevel(logging.INFO)
        logging.getLogger("src.dashboard.callbacks.general_callbacks").setLevel(logging.INFO)
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
    
    _logging_configured = True
    
    # Log that configuration is complete
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured with level: {log_level}, handlers: {len(handlers)}")

def is_logging_configured() -> bool:
    """Check if logging has already been configured."""
    return _logging_configured

def get_logger(name: str) -> logging.Logger:
    """Get a logger instance, ensuring logging is configured first."""
    if not _logging_configured:
        configure_logging()
    return logging.getLogger(name)
