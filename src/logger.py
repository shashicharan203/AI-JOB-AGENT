"""
Logging configuration module for Job Agent.
Provides centralized logging setup with both file and console handlers.
"""

import logging
import logging.handlers
from pathlib import Path
from config.config import LOG_LEVEL, LOG_FILE_PATH, PROJECT_ROOT

# Create logs directory if it doesn't exist
log_file_path = PROJECT_ROOT / LOG_FILE_PATH
log_file_path.parent.mkdir(parents=True, exist_ok=True)


def setup_logger(name: str, level: str = LOG_LEVEL) -> logging.Logger:
    """
    Setup and configure a logger with both file and console handlers.
    
    Args:
        name: Logger name (typically __name__)
        level: Logging level (INFO, DEBUG, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    
    # Remove existing handlers to avoid duplicates
    logger.handlers = []
    
    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # File handler
    try:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file_path,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        file_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        print(f"Failed to setup file handler: {e}")
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger


# Create a default logger for the application
logger = setup_logger("job_agent")
