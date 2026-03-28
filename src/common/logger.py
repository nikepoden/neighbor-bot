"""Loguru-based logger configuration for neighbor-bot application."""
from loguru import logger
import sys
import os
from pathlib import Path
from typing import Optional, Union


def setup_logger(
    log_level: str = "INFO",
    log_file: Optional[Union[str, Path]] = None,
    rotation: str = "10 MB",
    retention: str = "30 days",
    compression: str = "zip",
    format: str = None
) -> None:
    """
    Configure loguru logger with best practices.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (if None, only console logging)
        rotation: Log rotation size (e.g., "10 MB", "1 day")
        retention: Log retention period (e.g., "30 days", "1 week")
        compression: Compression format for old logs (e.g., "zip", "gz")
        format: Custom log format (if None, uses default)
    """
    # Remove default handler
    logger.remove()
    
    # Default format with module name and function name
    if format is None:
        format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        )
    
    # Console handler with color
    logger.add(
        sys.stdout,
        format=format,
        level=log_level,
        colorize=True,
        backtrace=True,  # Show traceback for errors
        diagnose=True    # Show variable values in traceback
    )
    
    # File handler with rotation
    if log_file:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logger.add(
            log_file,
            format=format,
            level=log_level,
            rotation=rotation,
            retention=retention,
            compression=compression,
            backtrace=True,
            diagnose=True
        )


def get_logger(name: Optional[str] = None):
    """
    Get a logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Logger instance
    """
    return logger


# Configure default logger on import
setup_logger(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file=os.getenv("LOG_FILE", "logs/app.log"),
    rotation=os.getenv("LOG_ROTATION", "10 MB"),
    retention=os.getenv("LOG_RETENTION", "30 days"),
    compression=os.getenv("LOG_COMPRESSION", "zip")
)


# Convenience functions for backward compatibility
def debug(msg, *args, **kwargs):
    logger.debug(msg, *args, **kwargs)

def info(msg, *args, **kwargs):
    logger.info(msg, *args, **kwargs)

def warning(msg, *args, **kwargs):
    logger.warning(msg, *args, **kwargs)

def error(msg, *args, **kwargs):
    logger.error(msg, *args, **kwargs)

def critical(msg, *args, **kwargs):
    logger.critical(msg, *args, **kwargs)


# Export logger as default instance
__all__ = ["logger", "setup_logger", "get_logger", "debug", "info", "warning", "error", "critical"]
