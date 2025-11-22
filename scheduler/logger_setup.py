import logging
import os
from logging.handlers import RotatingFileHandler

def setup_logger(log_dir, log_filename, logger_name='scraper_logger'):
    """
    Set up a logger that writes to both console and file
    
    Args:
        log_dir: Directory where log file should be created
        log_filename: Name of the log file
        logger_name: Name of the logger (default: 'scraper_logger')
    
    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    logs_path = os.path.join(log_dir, 'logs')
    os.makedirs(logs_path, exist_ok=True)
    
    # Full path to log file
    log_file_path = os.path.join(logs_path, log_filename)
    
    # Get or create logger
    logger = logging.getLogger(logger_name)
    
    # Only configure if not already configured (prevent duplicate handlers)
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        
        # Create formatters
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # File handler with rotation
        file_handler = RotatingFileHandler(
            log_file_path,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        # Add handlers to logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        logger.info(f"Logger initialized. Log file: {log_file_path}")
    
    return logger