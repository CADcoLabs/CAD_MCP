"""
HiCAD Error Mapper - Exception Translation Module

Translates HiCAD-specific exceptions to MCP-compliant error responses.
Maps HiCAD exceptions to appropriate MCP error codes and user-friendly messages.
"""

import logging
from typing import Dict, Any, Union
from .connection_manager import HiCADConnectionError, HiCADAPIError, HiCADTimeoutError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MCPCodes:
    """MCP error codes for standardized error responses."""
    CONNECTION_ERROR = "hicad_connection_error"
    API_ERROR = "hicad_api_error"
    TIMEOUT_ERROR = "hicad_timeout_error"
    VALIDATION_ERROR = "hicad_validation_error"
    INTERNAL_ERROR = "hicad_internal_error"
    NOT_FOUND = "hicad_not_found"
    PERMISSION_ERROR = "hicad_permission_error"


class HiCADErrorMapper:
    """
    Translates HiCAD-specific exceptions to MCP-compliant error responses.
    """

    @staticmethod
    def _friendly_hint(exception: Exception) -> str | None:
        message = str(exception)
        lowered = message.lower()

        if isinstance(exception, (HiCADConnectionError, HiCADTimeoutError)):
            if "sidecar" in lowered or "pipe" in lowered:
                return (
                    "HiCAD sidecar unavailable or unresponsive. Ensure HiCAD is running and the "
                    "sidecar DLL is loaded, or set HICAD_SIDECAR_MODE=off for offline use."
                )

        if "activescene" in lowered or "active scene" in lowered:
            return "No active scene detected in HiCAD. Open or create a document and retry."

        return None

    @staticmethod
    def map_error(exception: Exception) -> Dict[str, Any]:
        """
        Map HiCAD exception to MCP-compliant error response.

        Args:
            exception: Original HiCAD exception

        Returns:
            Dictionary with MCP error code, message, and details
        """
        error_msg = str(exception)
        hint = HiCADErrorMapper._friendly_hint(exception)
        
        # Determine error type and map to appropriate MCP code
        if isinstance(exception, HiCADConnectionError):
            message = hint or error_msg
            details = {
                "original_error": str(type(exception).__name__),
                "error_message": error_msg,
            }
            if hint:
                details["hint"] = hint
            return {
                "error_code": MCPCodes.CONNECTION_ERROR,
                "message": f"HiCAD connection error: {message}",
                "details": details,
            }
        elif isinstance(exception, HiCADAPIError):
            message = hint or error_msg
            details = {
                "original_error": str(type(exception).__name__),
                "error_message": error_msg,
            }
            if hint:
                details["hint"] = hint
            return {
                "error_code": MCPCodes.API_ERROR,
                "message": f"HiCAD API error: {message}",
                "details": details,
            }
        elif isinstance(exception, HiCADTimeoutError):
            message = hint or error_msg
            details = {
                "original_error": str(type(exception).__name__),
                "error_message": error_msg,
            }
            if hint:
                details["hint"] = hint
            return {
                "error_code": MCPCodes.TIMEOUT_ERROR,
                "message": f"HiCAD timeout error: {message}",
                "details": details,
            }
        elif isinstance(exception, ValueError):
            message = hint or error_msg
            details = {
                "original_error": str(type(exception).__name__),
                "error_message": error_msg,
            }
            if hint:
                details["hint"] = hint
            return {
                "error_code": MCPCodes.VALIDATION_ERROR,
                "message": f"Invalid parameter: {message}",
                "details": details,
            }
        elif isinstance(exception, FileNotFoundError):
            return {
                "error_code": MCPCodes.NOT_FOUND,
                "message": f"Resource not found: {error_msg}",
                "details": {
                    "original_error": str(type(exception).__name__),
                    "error_message": error_msg
                }
            }
        elif isinstance(exception, PermissionError):
            return {
                "error_code": MCPCodes.PERMISSION_ERROR,
                "message": f"Permission denied: {error_msg}",
                "details": {
                    "original_error": str(type(exception).__name__),
                    "error_message": error_msg
                }
            }
        else:
            # For unknown exceptions, map to internal error
            logger.warning(f"Unknown exception type mapped to internal error: {type(exception)} - {exception}")
            message = hint or error_msg
            details = {
                "original_error": str(type(exception).__name__),
                "error_message": error_msg,
                "traceback": str(exception.__traceback__) if exception.__traceback__ else None,
            }
            if hint:
                details["hint"] = hint
            return {
                "error_code": MCPCodes.INTERNAL_ERROR,
                "message": f"Internal error: {message}",
                "details": details,
            }

    @staticmethod
    def create_success_response(result: Any) -> Dict[str, Any]:
        """
        Create a standardized success response.

        Args:
            result: The result of the successful operation

        Returns:
            Dictionary with success status and result
        """
        return {
            "success": True,
            "result": result,
            "error": None
        }

    @staticmethod
    def create_error_response(exception: Exception) -> Dict[str, Any]:
        """
        Create a standardized error response.

        Args:
            exception: The exception that occurred

        Returns:
            Dictionary with error status and error details
        """
        error_details = HiCADErrorMapper.map_error(exception)
        
        return {
            "success": False,
            "result": None,
            "error": error_details
        }


def handle_hicad_operation(operation_func, *args, **kwargs) -> Dict[str, Any]:
    """
    Execute a HiCAD operation with standardized error handling.

    Args:
        operation_func: The function to execute
        *args: Arguments to pass to the function
        **kwargs: Keyword arguments to pass to the function

    Returns:
        Standardized response dictionary
    """
    try:
        result = operation_func(*args, **kwargs)
        return HiCADErrorMapper.create_success_response(result)
    except Exception as e:
        logger.error(f"Error in HiCAD operation: {e}")
        return HiCADErrorMapper.create_error_response(e)
