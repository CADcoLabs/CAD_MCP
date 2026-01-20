"""
Sidecar utilities for communicating with the in-process HiCAD pipe.
"""

from .client import (
    NamedPipeConnector,
    SidecarClient,
    SidecarConnectionError,
    SidecarError,
    SidecarProtocolError,
    SidecarResponseError,
    SidecarTimeout,
)
from .fake_server import FakePipeConnector, FakeSidecarServer
from .router import SidecarRouter, get_sidecar_router

__all__ = [
    "NamedPipeConnector",
    "SidecarClient",
    "SidecarConnectionError",
    "SidecarError",
    "SidecarProtocolError",
    "SidecarResponseError",
    "SidecarTimeout",
    "FakePipeConnector",
    "FakeSidecarServer",
    "SidecarRouter",
    "get_sidecar_router",
]
