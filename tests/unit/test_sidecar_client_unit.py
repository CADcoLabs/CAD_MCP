"""
Unit tests for the HiCAD sidecar client and fake pipe server.
"""

import pytest

from hicad_mcp_server.sidecar.client import (
    SidecarClient,
    SidecarProtocolError,
    SidecarResponseError,
    SidecarTimeout,
)
from hicad_mcp_server.sidecar.fake_server import FakePipeConnector, FakeSidecarServer


def test_sidecar_client_ping_success():
    connector = FakePipeConnector()
    client = SidecarClient(connector=connector, response_timeout=0.2, connect_timeout=0.2)

    response = client.ping()
    assert response["status"] == "ok"
    assert response["message"] == "pong"


def test_sidecar_client_unknown_command_raises():
    connector = FakePipeConnector()
    client = SidecarClient(connector=connector)

    with pytest.raises(SidecarResponseError):
        client.request("no_such_command")


def test_sidecar_client_request_raw_allows_error():
    connector = FakePipeConnector()
    client = SidecarClient(connector=connector)

    response = client.request_raw("no_such_command")
    assert response["status"] == "error"
    assert "unknown command" in response["message"]


def test_sidecar_client_invalid_json_response():
    connector = FakePipeConnector(raw_response="not-json")
    client = SidecarClient(connector=connector)

    with pytest.raises(SidecarProtocolError):
        client.ping()


def test_sidecar_client_retries_on_open_failure():
    connector = FakePipeConnector(open_failures=2)
    client = SidecarClient(connector=connector, max_retries=3, retry_delay=0.0, connect_timeout=1.0)

    response = client.ping()
    assert response["status"] == "ok"
    assert connector.open_attempts == 3


def test_sidecar_client_response_timeout():
    connector = FakePipeConnector(no_response=True)
    client = SidecarClient(connector=connector, response_timeout=0.05)

    with pytest.raises(SidecarTimeout):
        client.ping()


def test_sidecar_client_custom_handler_error():
    def handler(command, _payload):
        if command == "ping":
            return {"status": "error", "message": "fail", "exception": "FakeError"}
        return {"status": "ok"}

    server = FakeSidecarServer(handler=handler)
    connector = FakePipeConnector(server=server)
    client = SidecarClient(connector=connector)

    with pytest.raises(SidecarResponseError) as exc_info:
        client.ping()

    assert "FakeError" in str(exc_info.value)
