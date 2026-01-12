"""
Logging configuration for SGX downloader
Sets up dual output: console (INFO+) and file (DEBUG+)
"""

import logging
import logging.handlers
from pathlib import Path
from typing import Dict, Any


def setup_logging(config: Dict[str, Any]) -> logging.Logger:
    """
    Setup logging with both console and file handlers
    
    Args:
        config: Logging configuration dictionary
        
    Returns:
        Configured logger instance
    """
    # Extract config
    log_config = config.get('logging', {})
    console_level = getattr(logging, log_config.get('console_level', 'INFO'))
    file_level = getattr(logging, log_config.get('file_level', 'DEBUG'))
    log_file = log_config.get('log_file', 'logs/sgx_downloader.log')
    error_log_file = log_config.get('error_log_file', 'logs/sgx_errors.log')
    log_format = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    max_bytes = log_config.get('max_bytes', 10485760)  # 10MB
    backup_count = log_config.get('backup_count', 5)
    
    # Create logs directory
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    Path(error_log_file).parent.mkdir(parents=True, exist_ok=True)
    
    # Create formatter
    formatter = logging.Formatter(log_format)
    
    # Get root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)  # Set to DEBUG to capture all levels
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler - INFO and above
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler - DEBUG and above (rotating)
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count
    )
    file_handler.setLevel(file_level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Error file handler - ERROR and above only
    error_handler = logging.handlers.RotatingFileHandler(
        error_log_file,
        maxBytes=max_bytes,
        backupCount=backup_count
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    
    # Suppress noisy third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    
    logger.info("Logging initialized")
    logger.debug(f"Console level: {logging.getLevelName(console_level)}")
    logger.debug(f"File level: {logging.getLevelName(file_level)}")
    logger.debug(f"Log file: {log_file}")
    logger.debug(f"Error log file: {error_log_file}")
    
    return logger


class LogColors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def log_download_start(logger: logging.Logger, date: str, file_type: str):
    """Log download start with consistent format"""
    logger.info(f"[{date}] Starting download: {file_type}")


def log_download_success(logger: logging.Logger, date: str, file_type: str, 
                         file_size: int, duration: float):
    """Log successful download with details"""
    size_mb = file_size / (1024 * 1024)
    logger.info(f"[{date}] ✓ Downloaded {file_type} ({size_mb:.2f} MB) in {duration:.1f}s")


def log_download_failure(logger: logging.Logger, date: str, file_type: str, 
                         error: str, retry_count: int):
    """Log download failure with error details"""
    logger.error(f"[{date}] ✗ Failed to download {file_type}: {error} (retry {retry_count}/3)")


def log_summary(logger: logging.Logger, total: int, success: int, 
                failed: int, pending: int):
    """Log download summary"""
    logger.info(f"\n{'='*60}")
    logger.info(f"Download Summary:")
    logger.info(f"  Total files:  {total}")
    logger.info(f"  Successful:   {success} ({success/total*100 if total > 0 else 0:.1f}%)")
    logger.info(f"  Failed:       {failed} ({failed/total*100 if total > 0 else 0:.1f}%)")
    logger.info(f"  Pending:      {pending}")
    logger.info(f"{'='*60}\n")
