"""
HiCAD Connection Manager - Production Ready Implementation

Implements a thread-safe singleton connection manager for HiCAD API access.
Integrates with MCP server lifecycle and provides connection pooling, health checks,
and error handling for reliable HiCAD connectivity.
"""

import os
import sys
import clr
import importlib
import logging
from typing import Optional, Dict, Any, Callable
from threading import Lock, RLock
import time
from enum import Enum
from .config import ServerConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConnectionState(Enum):
    """Enumeration for HiCAD connection states."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class HiCADConnectionError(Exception):
    """Base exception for HiCAD connection errors."""
    pass


class HiCADAPIError(Exception):
    """Base exception for HiCAD API errors."""
    pass


class HiCADTimeoutError(Exception):
    """Exception for HiCAD timeout errors."""
    pass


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
        self._hicad_exe_path = r"C:\HiCAD\exe"
        self._hicad_api_path = r"C:\HiCAD\exe\API"
        self._connection_handle = None
        self._last_error = None
        self._health_check_interval = 30  # seconds
        self._last_health_check = 0
        self._script_base_instance = None
        self._config = ServerConfig.load_from_env()

        self._ensure_hicad_dll_paths()

        # Add HiCAD API path to sys.path if not already there
        if self._hicad_api_path not in sys.path:
            sys.path.append(self._hicad_api_path)

    def _ensure_hicad_dll_paths(self) -> None:
        """Ensure HiCAD DLL directories are on PATH for mixed-mode dependencies."""
        dll_paths = [self._hicad_exe_path, self._hicad_api_path]
        path_entries = os.environ.get("PATH", "").split(os.pathsep)

        updated = False
        for dll_path in dll_paths:
            if dll_path not in path_entries:
                path_entries.insert(0, dll_path)
                updated = True

        if updated:
            os.environ["PATH"] = os.pathsep.join(path_entries)

        if hasattr(os, "add_dll_directory"):
            for dll_path in dll_paths:
                try:
                    os.add_dll_directory(dll_path)
                except Exception as e:
                    logger.warning(f"Failed to add DLL directory {dll_path}: {e}")

    def _initialize_hicad_factories(self) -> None:
        """Initialize HiCAD assembly factories when available."""
        init_targets = [
            ("HiCAD.Contexts", "AssemblyInit", "InitFactories"),
            ("HiCAD.Creators", "AssemblyInit", "InitFactories"),
            ("HiCAD.Data", "AssemblyInit", "InitFactories"),
            ("HiCAD.IO", "AssemblyInit", "InitFactories"),
        ]

        for assembly, init_type, init_method in init_targets:
            try:
                clr.AddReference(assembly)
                module = importlib.import_module(assembly)
                init_cls = getattr(module, init_type, None)
                init_func = getattr(init_cls, init_method, None) if init_cls else None
                if init_func:
                    init_func()
                    logger.debug(f"Initialized factories for {assembly}")
            except Exception as e:
                logger.warning(f"Failed to initialize factories for {assembly}: {e}")

    def _get_context_class(self, context_name: str):
        """Resolve a context class from HiCAD or ISD namespaces."""
        for module_name in ("HiCAD.Contexts", "ISD.CAD.Contexts"):
            try:
                module = importlib.import_module(module_name)
            except Exception as e:
                logger.debug(f"Context module {module_name} not available: {e}")
                continue
            try:
                return getattr(module, context_name)
            except Exception as e:
                logger.debug(f"Context {context_name} not found in {module_name}: {e}")
                continue
        return None

    def _get_base_context(self, script_base):
        """Get ScriptBase.BaseContext if available."""
        try:
            if hasattr(script_base, "BaseContext"):
                return script_base.BaseContext
            return None
        except Exception as e:
            logger.warning(f"Failed to access ScriptBase.BaseContext: {e}")
            return None

    def _get_has_context(self, script_base) -> bool:
        """Get ScriptBase.HasContext if available."""
        try:
            if hasattr(script_base, "HasContext"):
                return bool(script_base.HasContext)
            return False
        except Exception as e:
            logger.warning(f"Failed to access ScriptBase.HasContext: {e}")
            return False

    def _create_context(self) -> Optional[Any]:
        """Create a context instance from available context types."""
        for context_name in ("UnconstrainedContext", "DrawingContext", "PartContext"):
            context_cls = self._get_context_class(context_name)
            if context_cls is None:
                continue
            try:
                return context_cls()
            except Exception as e:
                logger.warning(f"Failed to instantiate {context_name}: {e}")

        return None

    def _has_active_context(self, script_base) -> bool:
        has_context = self._get_has_context(script_base)
        if has_context:
            base_context = self._get_base_context(script_base)
            if base_context is not None:
                self._connection_handle = base_context
            return True

        base_context = self._get_base_context(script_base)
        if base_context is not None:
            self._connection_handle = base_context
            return True
        return False

    def _ensure_context(self, script_base) -> bool:
        if self._has_active_context(script_base):
            return True

        if not hasattr(script_base, "InitContext"):
            logger.warning("ScriptBase has no InitContext; cannot initialize context")
            return False

        context = self._create_context()
        if context is None:
            logger.warning("No available context types to initialize ScriptBase")
            return False

        script_base.InitContext(context)
        if self._has_active_context(script_base):
            return True

        logger.warning("ScriptBase context initialization did not yield an active context")
        return False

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
                    "ISD.Math",
                    "ISD.BaseTypes",
                    "ISD.Utilities",
                    "ISD.Scripting",
                    "ISD.CAD.Contexts",
                    "ISD.CAD.Data",
                    "ISD.CAD.Creators",
                    "HiCAD.Contexts",
                    "HiCAD.Creators",
                    "HiCAD.Data",
                    "HiCAD.IO",
                ]

                for assembly in critical_assemblies:
                    try:
                        clr.AddReference(assembly)
                        logger.debug(f"Loaded assembly: {assembly}")
                    except Exception as e:
                        logger.warning(f"Could not load assembly {assembly}: {e}")

                self._initialize_hicad_factories()

                # Initialize ScriptBase (main entry point)
                from ISD.Scripting import ScriptBase
                self._script_base_instance = ScriptBase

                # Check for ScriptBase context entry points
                script_base_attrs = dir(self._script_base_instance)
                has_context_attrs = any(
                    attr in script_base_attrs for attr in ['BaseContext', 'HasContext', 'InitContext']
                )
                has_legacy_attrs = any(
                    attr in script_base_attrs for attr in ['Run', 'Execute', 'Initialize']
                )

                if has_context_attrs:
                    if not self._ensure_context(self._script_base_instance):
                        logger.warning(
                            "ScriptBase context not active; continuing without context"
                        )
                        self._last_error = "ScriptBase context not active"

                    self._state = ConnectionState.CONNECTED
                    logger.info("Successfully connected to HiCAD API")
                    return True

                if has_legacy_attrs:
                    self._state = ConnectionState.CONNECTED
                    logger.info("Successfully connected to HiCAD API")
                    return True

                logger.error("ScriptBase does not have expected attributes - HiCAD may not be running")
                self._last_error = "ScriptBase missing expected attributes"
                self._state = ConnectionState.ERROR
                return False

            except Exception as e:
                logger.error(f"Connection failed: {e}")
                self._last_error = str(e)
                self._state = ConnectionState.ERROR
                raise HiCADConnectionError(f"Failed to connect to HiCAD: {e}")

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
                raise HiCADConnectionError(f"Error during disconnection: {e}")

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
                        raise HiCADConnectionError("Cannot connect to HiCAD")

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
                return self._has_active_context(self._script_base_instance)

            return False
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            self._state = ConnectionState.ERROR
            return False

    def execute_hicad_operation(self, operation_func: Callable, *args, **kwargs):
        """
        Execute a HiCAD operation with proper error handling and retry logic.

        Args:
            operation_func: The HiCAD operation function to execute
            *args: Arguments to pass to the operation
            **kwargs: Keyword arguments to pass to the operation

        Returns:
            Result of the operation
        """
        def operation_wrapper():
            return operation_func(*args, **kwargs)

        try:
            result = self.execute_with_retry(operation_wrapper)
            return result
        except HiCADConnectionError as e:
            logger.error(f"Connection error during HiCAD operation: {e}")
            raise
        except Exception as e:
            logger.error(f"Error during HiCAD operation: {e}")
            raise HiCADAPIError(f"HiCAD API error: {e}")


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
                raise HiCADConnectionError("Not connected to HiCAD")

            context_cls = self._conn_mgr._get_context_class("UnconstrainedContext")
            if context_cls is None:
                raise HiCADAPIError("UnconstrainedContext not available")
            context = context_cls()

            # Store reference to active context
            self._active_contexts.append(context)
            return context

        except Exception as e:
            logger.error(f"Failed to create unconstrained context: {e}")
            raise HiCADAPIError(f"Failed to create unconstrained context: {e}")

    def create_drawing_context(self):
        """
        Create a drawing context for operations.

        Returns:
            Context object or None if failed
        """
        try:
            if not self._conn_mgr.is_connected():
                raise HiCADConnectionError("Not connected to HiCAD")

            # Try different context types based on available classes
            try:
                context_cls = self._conn_mgr._get_context_class("DrawingContext")
                if context_cls is None:
                    raise ImportError("DrawingContext not available")
                context = context_cls()
                self._active_contexts.append(context)
                return context
            except ImportError:
                logger.warning("DrawingContext not available, trying alternative")
                # Try other potential context classes
                try:
                    context_cls = self._conn_mgr._get_context_class("PartContext")
                    if context_cls is None:
                        raise ImportError("PartContext not available")
                    context = context_cls()
                    self._active_contexts.append(context)
                    return context
                except ImportError:
                    logger.error("No drawing/part context available")
                    raise HiCADAPIError("No drawing/part context available")

        except Exception as e:
            logger.error(f"Failed to create drawing context: {e}")
            raise HiCADAPIError(f"Failed to create drawing context: {e}")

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
                try:
                    from ISD.Scripting import ScriptBase
                    ScriptBase.InitContext(context_obj)
                except Exception as e:
                    logger.warning(f"Context object has no Begin/Activate method: {e}")

            return True
        except Exception as e:
            logger.error(f"Failed to begin context: {e}")
            if self._context_stack and self._context_stack[-1] == context_obj:
                self._context_stack.pop()
            raise HiCADAPIError(f"Failed to begin context: {e}")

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
                try:
                    from ISD.Scripting import ScriptBase
                    if hasattr(ScriptBase, "DisposeContext"):
                        ScriptBase.DisposeContext()
                except Exception as e:
                    logger.warning(f"Context object has no End/Deactivate method: {e}")

            return True
        except Exception as e:
            logger.error(f"Failed to end context: {e}")
            raise HiCADAPIError(f"Failed to end context: {e}")

    def cleanup_contexts(self):
        """
        Clean up all active contexts.
        """
        # End all contexts in reverse order
        while self._context_stack:
            try:
                self.end_context()
            except Exception as e:
                logger.error(f"Error ending context during cleanup: {e}")

        # Clear active contexts list
        self._active_contexts.clear()


def get_connection_manager() -> HiCADConnectionManager:
    """
    Get singleton instance of HiCADConnectionManager.

    Returns:
        HiCADConnectionManager instance
    """
    return HiCADConnectionManager()
