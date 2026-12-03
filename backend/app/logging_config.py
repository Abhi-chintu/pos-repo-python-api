import logging
import json
from datetime import datetime
from typing import Any
from pythonjsonlogger import jsonlogger


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter for structured logging"""
    
    def add_fields(self, log_record: dict, record: logging.LogRecord, message_dict: dict) -> None:
        super().add_fields(log_record, record, message_dict)
        # Add timestamp in ISO format
        log_record['timestamp'] = datetime.utcnow().isoformat()
        # Add log level
        log_record['level'] = record.levelname
        # Add logger name (service name)
        log_record['service'] = record.name
        # Add additional context if available
        if hasattr(record, 'user_id'):
            log_record['user_id'] = record.user_id
        if hasattr(record, 'request_id'):
            log_record['request_id'] = record.request_id
        if hasattr(record, 'endpoint'):
            log_record['endpoint'] = record.endpoint
        if hasattr(record, 'method'):
            log_record['method'] = record.method
        if hasattr(record, 'status_code'):
            log_record['status_code'] = record.status_code
        if hasattr(record, 'duration_ms'):
            log_record['duration_ms'] = record.duration_ms


def setup_logging(service_name: str, level: str = "INFO") -> logging.Logger:
    """
    Setup structured logging for a service
    
    Args:
        service_name: Name of the service (auth, products, orders, kitchen)
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(service_name)
    logger.setLevel(getattr(logging, level))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Console handler with JSON formatter
    console_handler = logging.StreamHandler()
    formatter = CustomJsonFormatter('%(message)s')
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Prevent propagation to root logger
    logger.propagate = False
    
    return logger


class LoggerAdapter:
    """Helper class to log requests and operations with context"""
    
    def __init__(self, logger: logging.Logger, service_name: str):
        self.logger = logger
        self.service_name = service_name
    
    def log_request(self, method: str, endpoint: str, user_id: int = None, **kwargs):
        """Log incoming request"""
        self.logger.info(
            f"Incoming request",
            extra={
                'method': method,
                'endpoint': endpoint,
                'user_id': user_id,
                'event': 'request_start',
                **kwargs
            }
        )
    
    def log_response(self, endpoint: str, status_code: int, duration_ms: float, **kwargs):
        """Log outgoing response"""
        log_level = logging.INFO if 200 <= status_code < 400 else logging.WARNING if 400 <= status_code < 500 else logging.ERROR
        self.logger.log(
            log_level,
            f"Response sent",
            extra={
                'endpoint': endpoint,
                'status_code': status_code,
                'duration_ms': duration_ms,
                'event': 'request_end',
                **kwargs
            }
        )
    
    def log_database_operation(self, operation: str, table: str, duration_ms: float = None, **kwargs):
        """Log database operation"""
        self.logger.debug(
            f"Database operation: {operation}",
            extra={
                'operation': operation,
                'table': table,
                'duration_ms': duration_ms,
                'event': 'db_operation',
                **kwargs
            }
        )
    
    def log_error(self, error_msg: str, exception: Exception = None, **kwargs):
        """Log error with exception details"""
        self.logger.error(
            error_msg,
            extra={
                'event': 'error',
                'error_type': type(exception).__name__ if exception else 'Unknown',
                **kwargs
            },
            exc_info=exception
        )
    
    def log_auth_event(self, event: str, user_email: str = None, success: bool = True, **kwargs):
        """Log authentication events"""
        level = logging.INFO if success else logging.WARNING
        self.logger.log(
            level,
            f"Auth event: {event}",
            extra={
                'event': f'auth_{event}',
                'user_email': user_email,
                'success': success,
                **kwargs
            }
        )
    
    def log_business_operation(self, operation: str, entity_type: str = None, entity_id: int = None, **kwargs):
        """Log business logic operations (create, update, delete)"""
        self.logger.info(
            f"Business operation: {operation}",
            extra={
                'event': f'business_{operation}',
                'entity_type': entity_type,
                'entity_id': entity_id,
                **kwargs
            }
        )

