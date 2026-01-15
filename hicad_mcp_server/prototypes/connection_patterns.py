"""
HiCAD Connection Patterns - Task 1.3

This module defines reusable connection patterns for the HiCAD MCP server.
Includes connection manager class, context lifecycle management, and error translation helpers.
"""

import sys
import clr
import logging
from typing import Optional, Dict, Any, Callable
from threading import Lock, RLock
import time
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConnectionState(Enum):
    """Enumeration for HiCAD connection states."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class HiCADConnectionManager:
    """
    Manages HiCAD connections using pythonnet.
    Implements singleton pattern with thread-safe access.
    """
    
    _instance = None
    _lock = RLock()  # Reentrant lock for thread safety
    
    def __new__(cls):
        """Implement singleton pattern."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the connection manager."""
        # Only initialize once
        if hasattr(self, '_initialized'):
            return
            
        self._initialized = True
        self._state = ConnectionState.DISCONNECTED
        self._hicad_api_path = r"C:\HiCAD\exe\API"
        self._connection_handle = None
        self._last_error = None
        self._health_check_interval = 30  # seconds
        self._last_health_check = 0
        self._script_base_instance = None
        
        # Add HiCAD API path to sys.path if not already there
        if self._hicad_api_path not in sys.path:
            sys.path.append(self._hicad_api_path)
    
    def connect(self) -> bool:
        """
        Establish connection to HiCAD.
        
        Returns:
            True if connection successful, False otherwise
        """
        with self._lock:
            if self._state in [ConnectionState.CONNECTING, ConnectionState.CONNECTED]:
                logger.info("Connection already in progress or established")
                return self._state == ConnectionState.CONNECTED
            
            try:
                self._state = ConnectionState.CONNECTING
                logger.info("Attempting to connect to HiCAD...")
                
                # Load critical assemblies
                critical_assemblies = [
                    "ISD.Scripting",
                    "ISD.CAD.Contexts",
                    "ISD.CAD.Data",
                    "ISD.CAD.Creators"
                ]
                
                for assembly in critical_assemblies:
                    try:
                        clr.AddReference(assembly)
                        logger.debug(f"Loaded assembly: {assembly}")
                    except Exception as e:
                        logger.warning(f"Could not load assembly {assembly}: {e}")
                
                # Initialize ScriptBase (main entry point)
                from ISD.Scripting import ScriptBase
                self._script_base_instance = ScriptBase
                
                # Check if HiCAD is running by attempting to access ScriptBase properties
                # This is a basic check - actual connection may require HiCAD to be running
                script_base_attrs = dir(self._script_base_instance)
                has_expected_attrs = any(attr in script_base_attrs for attr in ['Run', 'Execute', 'Initialize'])
                
                if has_expected_attrs:
                    self._state = ConnectionState.CONNECTED
                    logger.info("Successfully connected to HiCAD API")
                    return True
                else:
                    logger.error("ScriptBase does not have expected attributes - HiCAD may not be running")
                    self._state = ConnectionState.ERROR
                    return False
                    
            except Exception as e:
                logger.error(f"Connection failed: {e}")
                self._last_error = str(e)
                self._state = ConnectionState.ERROR
                return False
    
    def disconnect(self) -> bool:
        """
        Disconnect from HiCAD.
        
        Returns:
            True if disconnection successful, False otherwise
        """
        with self._lock:
            try:
                self._script_base_instance = None
                self._connection_handle = None
                self._state = ConnectionState.DISCONNECTED
                logger.info("Disconnected from HiCAD")
                return True
            except Exception as e:
                logger.error(f"Error during disconnection: {e}")
                self._last_error = str(e)
                return False
    
    def is_connected(self) -> bool:
        """
        Check if currently connected to HiCAD.
        
        Returns:
            True if connected, False otherwise
        """
        return self._state == ConnectionState.CONNECTED
    
    def get_state(self) -> ConnectionState:
        """
        Get current connection state.
        
        Returns:
            Current ConnectionState
        """
        return self._state
    
    def execute_with_retry(self, operation: Callable, max_retries: int = 3, retry_delay: float = 1.0):
        """
        Execute an operation with retry logic.
        
        Args:
            operation: Function to execute
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            Result of the operation
        """
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                if not self.is_connected():
                    if not self.connect():
                        raise RuntimeError("Cannot connect to HiCAD")
                
                return operation()
                
            except Exception as e:
                last_exception = e
                logger.warning(f"Operation failed on attempt {attempt + 1}: {e}")
                
                if attempt < max_retries:
                    time.sleep(retry_delay)
                    # Try to reconnect before next attempt
                    self.disconnect()
                    time.sleep(0.5)
                    self.connect()
                else:
                    logger.error(f"Operation failed after {max_retries + 1} attempts")
                    raise last_exception
    
    def health_check(self) -> bool:
        """
        Perform a health check on the connection.
        
        Returns:
            True if connection is healthy, False otherwise
        """
        current_time = time.time()
        
        # Only perform health check if interval has passed
        if current_time - self._last_health_check < self._health_check_interval:
            return self._state == ConnectionState.CONNECTED
        
        self._last_health_check = current_time
        
        if not self.is_connected():
            return False
        
        try:
            # Simple health check - try to access a basic property
            if self._script_base_instance:
                # Check if we can still access the ScriptBase
                attrs = dir(self._script_base_instance)
                return len(attrs) > 0
            
            return False
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            self._state = ConnectionState.ERROR
            return False


class HiCADContextManager:
    """
    Manages HiCAD context lifecycle.
    """
    
    def __init__(self, connection_manager: HiCADConnectionManager):
        """
        Initialize the context manager.
        
        Args:
            connection_manager: Instance of HiCADConnectionManager
        """
        self._conn_mgr = connection_manager
        self._active_contexts = []
        self._context_stack = []
    
    def create_unconstrained_context(self):
        """
        Create an unconstrained context for operations.
        
        Returns:
            Context object or None if failed
        """
        try:
            if not self._conn_mgr.is_connected():
                raise RuntimeError("Not connected to HiCAD")
            
            from ISD.CAD.Contexts import UnconstrainedContext
            context = UnconstrainedContext()
            
            # Store reference to active context
            self._active_contexts.append(context)
            return context
            
        except Exception as e:
            logger.error(f"Failed to create unconstrained context: {e}")
            return None
    
    def create_drawing_context(self):
        """
        Create a drawing context for operations.
        
        Returns:
            Context object or None if failed
        """
        try:
            if not self._conn_mgr.is_connected():
                raise RuntimeError("Not connected to HiCAD")
            
            # Try different context types based on available classes
            try:
                from ISD.CAD.Contexts import DrawingContext
                context = DrawingContext()
                self._active_contexts.append(context)
                return context
            except ImportError:
                logger.warning("DrawingContext not available, trying alternative")
                # Try other potential context classes
                try:
                    from ISD.CAD.Contexts import PartContext
                    context = PartContext()
                    self._active_contexts.append(context)
                    return context
                except ImportError:
                    logger.error("No drawing/part context available")
                    return None
            
        except Exception as e:
            logger.error(f"Failed to create drawing context: {e}")
            return None
    
    def begin_context(self, context_obj) -> bool:
        """
        Begin a context operation.
        
        Args:
            context_obj: Context object to begin
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Push context onto stack
            self._context_stack.append(context_obj)
            
            # Try to activate the context
            if hasattr(context_obj, 'Begin'):
                context_obj.Begin()
            elif hasattr(context_obj, 'Activate'):
                context_obj.Activate()
            else:
                logger.warning("Context object has no Begin/Activate method")
            
            return True
        except Exception as e:
            logger.error(f"Failed to begin context: {e}")
            if self._context_stack and self._context_stack[-1] == context_obj:
                self._context_stack.pop()
            return False
    
    def end_context(self) -> bool:
        """
        End the current context operation.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self._context_stack:
                logger.warning("No active context to end")
                return True
            
            context_obj = self._context_stack.pop()
            
            # Try to deactivate the context
            if hasattr(context_obj, 'End'):
                context_obj.End()
            elif hasattr(context_obj, 'Deactivate'):
                context_obj.Deactivate()
            else:
                logger.warning("Context object has no End/Deactivate method")
            
            return True
        except Exception as e:
            logger.error(f"Failed to end context: {e}")
            return False
    
    def cleanup_contexts(self):
        """
        Clean up all active contexts.
        """
        # End all contexts in reverse order
        while self._context_stack:
            self.end_context()
        
        # Clear active contexts list
        self._active_contexts.clear()


class HiCADErrorMapper:
    """
    Translates HiCAD-specific exceptions to standard Python exceptions.
    """
    
    @staticmethod
    def map_error(exception: Exception) -> Exception:
        """
        Map HiCAD exception to appropriate Python exception.
        
        Args:
            exception: Original HiCAD exception
            
        Returns:
            Mapped Python exception
        """
        error_msg = str(exception)
        
        # Map common HiCAD error patterns to appropriate Python exceptions
        if "connection" in error_msg.lower() or "connect" in error_msg.lower():
            return ConnectionError(f"HiCAD connection error: {error_msg}")
        elif "license" in error_msg.lower() or "licens" in error_msg.lower():
            return PermissionError(f"HiCAD licensing error: {error_msg}")
        elif "access" in error_msg.lower() or "permission" in error_msg.lower():
            return PermissionError(f"HiCAD permission error: {error_msg}")
        elif "not found" in error_msg.lower() or "missing" in error_msg.lower():
            return FileNotFoundError(f"HiCAD resource not found: {error_msg}")
        elif "invalid" in error_msg.lower() or "wrong" in error_msg.lower():
            return ValueError(f"HiCAD invalid parameter: {error_msg}")
        else:
            # Return original exception if no specific mapping found
            return exception


def get_connection_manager() -> HiCADConnectionManager:
    """
    Get singleton instance of HiCADConnectionManager.
    
    Returns:
        HiCADConnectionManager instance
    """
    return HiCADConnectionManager()


def example_usage():
    """
    Example of how to use the connection patterns.
    """
    logger.info("=== HiCAD Connection Patterns Example ===")
    
    # Get connection manager (singleton)
    conn_mgr = get_connection_manager()
    
    # Connect to HiCAD
    if conn_mgr.connect():
        logger.info("Connected successfully!")
        
        # Create context manager
        ctx_mgr = HiCADContextManager(conn_mgr)
        
        # Create and use a context
        context = ctx_mgr.create_unconstrained_context()
        if context:
            logger.info("Context created successfully")
            
            if ctx_mgr.begin_context(context):
                logger.info("Context activated")
                
                # Perform operations here
                # ...
                
                ctx_mgr.end_context()
                logger.info("Context deactivated")
        
        # Clean up
        ctx_mgr.cleanup_contexts()
        conn_mgr.disconnect()
        logger.info("Disconnected")
    else:
        logger.error("Failed to connect")


if __name__ == "__main__":
    example_usage()