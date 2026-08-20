import socket

from app.core.database import _neon_endpoint_id, _resolve_ipv4_hosts


def test_neon_endpoint_id_uses_the_first_hostname_label():
    assert _neon_endpoint_id("ep-example-123.pooler.neon.tech") == "ep-example-123"


def test_ipv4_resolver_deduplicates_addresses(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *_args: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.10", 5432)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.10", 5432)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("203.0.113.11", 5432)),
        ],
    )

    assert _resolve_ipv4_hosts("example.neon.tech", 5432) == ["203.0.113.10", "203.0.113.11"]
