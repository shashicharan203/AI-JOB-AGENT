"""
Global error handling and exception classes.
"""

from typing import Optional, Callable, Any
from functools import wraps
from src.logger import setup_logger

logger = setup_logger(__name__)


class JobAgentException(Exception):
    """Base exception for Job Agent."""
    pass


class ScraperException(JobAgentException):
    """Exception raised during scraping operations."""
    pass


class DataValidationException(JobAgentException):
    """Exception raised during data validation."""
    pass


class ExportException(JobAgentException):
    """Exception raised during data export."""
    pass


class ConfigurationException(JobAgentException):
    """Exception raised due to configuration issues."""
    pass


class APIException(JobAgentException):
    """Exception raised during API calls."""
    pass


class ErrorHandler:
    """Centralized error handling utilities."""
    
    @staticmethod
    def handle_error(error: Exception, context: Optional[str] = None, 
                    reraise: bool = False) -> Optional[str]:
        """
        Handle and log exceptions.
        
        Args:
            error: Exception to handle
            context: Additional context information
            reraise: Whether to re-raise the exception
            
        Returns:
            Error message
            
        Raises:
            Exception: If reraise is True
        """
        error_msg = f"Error: {str(error)}"
        if context:
            error_msg = f"{context} - {error_msg}"
        
        logger.error(error_msg, exc_info=True)
        
        if reraise:
            raise error
        
        return error_msg
    
    @staticmethod
    def retry_on_error(max_attempts: int = 3, delay: float = 1.0, 
                      backoff: float = 2.0) -> Callable:
        """
        Decorator for retrying function calls on error.
        
        Args:
            max_attempts: Maximum number of retry attempts
            delay: Initial delay between retries in seconds
            backoff: Multiplier for delay after each retry
            
        Returns:
            Decorator function
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                import time
                current_delay = delay
                last_exception = None
                
                for attempt in range(1, max_attempts + 1):
                    try:
                        return func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        
                        if attempt < max_attempts:
                            logger.warning(
                                f"Attempt {attempt}/{max_attempts} failed for {func.__name__}: {e}. "
                                f"Retrying in {current_delay}s..."
                            )
                            time.sleep(current_delay)
                            current_delay *= backoff
                        else:
                            logger.error(
                                f"All {max_attempts} attempts failed for {func.__name__}: {e}"
                            )
                
                raise last_exception if last_exception else Exception(
                    f"Function {func.__name__} failed after {max_attempts} attempts"
                )
            
            return wrapper
        return decorator
    
    @staticmethod
    def validate_not_none(value: Any, field_name: str = "value") -> Any:
        """
        Validate that a value is not None.
        
        Args:
            value: Value to validate
            field_name: Name of the field for error message
            
        Returns:
            The value if valid
            
        Raises:
            ValueError: If value is None
        """
        if value is None:
            raise ValueError(f"{field_name} cannot be None")
        return value
    
    @staticmethod
    def validate_not_empty(value: str, field_name: str = "value") -> str:
        """
        Validate that a string is not empty.
        
        Args:
            value: String to validate
            field_name: Name of the field for error message
            
        Returns:
            The value if valid
            
        Raises:
            ValueError: If string is empty
        """
        if not value or not value.strip():
            raise ValueError(f"{field_name} cannot be empty")
        return value
    
    @staticmethod
    def safe_get(data: dict, key: str, default: Any = None, 
                expected_type: type = None) -> Any:
        """
        Safely get value from dictionary with type checking.
        
        Args:
            data: Dictionary to get value from
            key: Key to retrieve
            default: Default value if key not found
            expected_type: Expected type of the value
            
        Returns:
            Value from dictionary or default
            
        Raises:
            TypeError: If value is not of expected type
        """
        if not isinstance(data, dict):
            logger.warning(f"Expected dict but got {type(data)}")
            return default
        
        value = data.get(key, default)
        
        if expected_type is not None and value is not None:
            if not isinstance(value, expected_type):
                raise TypeError(
                    f"Expected {key} to be {expected_type.__name__} "
                    f"but got {type(value).__name__}"
                )
        
        return value
    
    @staticmethod
    def sanitize_filepath(filepath: str) -> str:
        """
        Sanitize filepath to prevent directory traversal attacks.
        
        Args:
            filepath: Filepath to sanitize
            
        Returns:
            Sanitized filepath
        """
        import os
        
        # Remove path separators
        filepath = filepath.replace('\\', '/').replace('..', '')
        
        # Get only the filename
        filepath = os.path.basename(filepath)
        
        return filepath
