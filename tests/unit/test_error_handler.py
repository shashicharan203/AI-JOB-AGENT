"""
Unit tests for ErrorHandler utility.
"""

import pytest
from src.utils.error_handler import (
    ErrorHandler,
    JobAgentException,
    ScraperException,
    DataValidationException,
    ExportException,
    ConfigurationException,
    APIException,
)


class TestCustomExceptions:
    """Test custom exception classes."""
    
    def test_job_agent_exception(self):
        """Test JobAgentException."""
        with pytest.raises(JobAgentException):
            raise JobAgentException("Test error")
    
    def test_scraper_exception(self):
        """Test ScraperException."""
        with pytest.raises(ScraperException):
            raise ScraperException("Scraper failed")
    
    def test_data_validation_exception(self):
        """Test DataValidationException."""
        with pytest.raises(DataValidationException):
            raise DataValidationException("Invalid data")
    
    def test_export_exception(self):
        """Test ExportException."""
        with pytest.raises(ExportException):
            raise ExportException("Export failed")
    
    def test_configuration_exception(self):
        """Test ConfigurationException."""
        with pytest.raises(ConfigurationException):
            raise ConfigurationException("Config error")
    
    def test_api_exception(self):
        """Test APIException."""
        with pytest.raises(APIException):
            raise APIException("API error")


class TestErrorHandling:
    """Test error handling methods."""
    
    def test_handle_error_basic(self):
        """Test basic error handling."""
        error = ValueError("Test error")
        message = ErrorHandler.handle_error(error)
        
        assert "Test error" in message
        assert message is not None
    
    def test_handle_error_with_context(self):
        """Test error handling with context."""
        error = ValueError("Test error")
        message = ErrorHandler.handle_error(error, context="Database operation")
        
        assert "Database operation" in message
        assert "Test error" in message
    
    def test_handle_error_reraise(self):
        """Test that reraise works."""
        error = ValueError("Test error")
        
        with pytest.raises(ValueError):
            ErrorHandler.handle_error(error, reraise=True)


class TestRetryDecorator:
    """Test retry decorator."""
    
    def test_retry_success_first_attempt(self):
        """Test retry when function succeeds on first attempt."""
        @ErrorHandler.retry_on_error(max_attempts=3)
        def successful_function():
            return "success"
        
        result = successful_function()
        assert result == "success"
    
    def test_retry_success_after_failures(self):
        """Test retry when function succeeds after failures."""
        attempt_count = [0]
        
        @ErrorHandler.retry_on_error(max_attempts=3, delay=0.1)
        def failing_then_success():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise ValueError("Temporary failure")
            return "success"
        
        result = failing_then_success()
        assert result == "success"
        assert attempt_count[0] == 3
    
    def test_retry_all_attempts_fail(self):
        """Test retry when all attempts fail."""
        @ErrorHandler.retry_on_error(max_attempts=3, delay=0.01)
        def always_fails():
            raise ValueError("Always fails")
        
        with pytest.raises(ValueError):
            always_fails()


class TestValidation:
    """Test validation methods."""
    
    def test_validate_not_none_valid(self):
        """Test validating non-None value."""
        result = ErrorHandler.validate_not_none("value")
        assert result == "value"
    
    def test_validate_not_none_invalid(self):
        """Test validating None value."""
        with pytest.raises(ValueError, match="cannot be None"):
            ErrorHandler.validate_not_none(None, field_name="test_field")
    
    def test_validate_not_empty_valid(self):
        """Test validating non-empty string."""
        result = ErrorHandler.validate_not_empty("value")
        assert result == "value"
    
    def test_validate_not_empty_invalid_empty(self):
        """Test validating empty string."""
        with pytest.raises(ValueError, match="cannot be empty"):
            ErrorHandler.validate_not_empty("", field_name="test_field")
    
    def test_validate_not_empty_invalid_whitespace(self):
        """Test validating whitespace-only string."""
        with pytest.raises(ValueError, match="cannot be empty"):
            ErrorHandler.validate_not_empty("   ", field_name="test_field")


class TestSafeGet:
    """Test safe dictionary access."""
    
    def test_safe_get_existing_key(self):
        """Test safe get with existing key."""
        data = {"key": "value"}
        result = ErrorHandler.safe_get(data, "key")
        
        assert result == "value"
    
    def test_safe_get_missing_key_default(self):
        """Test safe get with missing key and default."""
        data = {"key": "value"}
        result = ErrorHandler.safe_get(data, "missing", default="default_value")
        
        assert result == "default_value"
    
    def test_safe_get_type_checking_valid(self):
        """Test safe get with type checking - valid."""
        data = {"key": "value"}
        result = ErrorHandler.safe_get(data, "key", expected_type=str)
        
        assert result == "value"
    
    def test_safe_get_type_checking_invalid(self):
        """Test safe get with type checking - invalid."""
        data = {"key": "value"}
        
        with pytest.raises(TypeError):
            ErrorHandler.safe_get(data, "key", expected_type=int)
    
    def test_safe_get_non_dict_input(self):
        """Test safe get with non-dict input."""
        result = ErrorHandler.safe_get("not_a_dict", "key", default="default")
        
        assert result == "default"


class TestFilePathSanitization:
    """Test filepath sanitization."""
    
    def test_sanitize_filepath_normal(self):
        """Test sanitizing normal filepath."""
        result = ErrorHandler.sanitize_filepath("folder/file.csv")
        
        assert result == "file.csv"
    
    def test_sanitize_filepath_directory_traversal(self):
        """Test sanitizing filepath with directory traversal."""
        result = ErrorHandler.sanitize_filepath("../../../etc/passwd")
        
        assert ".." not in result
        assert "etc" in result or "passwd" in result
    
    def test_sanitize_filepath_backslashes(self):
        """Test sanitizing filepath with backslashes."""
        result = ErrorHandler.sanitize_filepath("folder\\file.csv")
        
        assert "\\" not in result
        assert "file.csv" in result
