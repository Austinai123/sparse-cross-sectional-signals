"""Shared pytest configuration.

The one rule enforced here is that the test suite never touches the network.
CI runs a bare `pytest`, and several modules in this project exist to download
things -- Ken French factors, CRSP tables, EDGAR filings. It is easy for a
test to start reaching out by accident, at which point CI becomes slow,
flaky, and dependent on a third party's uptime for results that are supposed
to be deterministic.

Rather than rely on reviewers noticing, every outbound socket connection
raises. A test that genuinely needs the network must say so explicitly:

    @pytest.mark.network
    def test_the_real_download():
        ...

and those are deselected by default. Run them with `pytest -m network`.
"""

import socket

import pytest

_real_socket_connect = socket.socket.connect
_real_create_connection = socket.create_connection


class NetworkAccessAttempted(RuntimeError):
    """Raised when a test tries to open a socket."""


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "network: test needs real network access; deselected unless -m network")


def pytest_collection_modifyitems(config, items):
    """Skip network-marked tests unless they were asked for by name."""
    if "network" in (config.getoption("-m") or ""):
        return
    skip = pytest.mark.skip(reason="needs network; run with -m network")
    for item in items:
        if "network" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def no_network(request, monkeypatch):
    """Make any socket connection raise, for every test but the marked ones."""
    if "network" in request.keywords:
        return

    def blocked(*args, **kwargs):
        raise NetworkAccessAttempted(
            "this test tried to open a network connection. Tests must run "
            "offline so CI is deterministic; use a fixture or monkeypatch the "
            "download, or mark the test with @pytest.mark.network.")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
