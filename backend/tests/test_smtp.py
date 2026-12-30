from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from checker.checks import smtp


@pytest.fixture(autouse=True)
def reset_smtp_state():
    smtp.clear_rate_limit()


def _make_mx(exchange="mail.example.com.", preference=10):
    return SimpleNamespace(exchange=exchange, preference=preference)


def test_disabled_by_default(monkeypatch):
    monkeypatch.delenv("SMTP_CHECK_ENABLED", raising=False)
    with patch("checker.checks.smtp.smtplib.SMTP") as mock_smtp:
        assert smtp.check("user@example.com") is None
        mock_smtp.assert_not_called()


def test_valid_mailbox_never_calls_data(monkeypatch):
    monkeypatch.setenv("SMTP_CHECK_ENABLED", "true")
    monkeypatch.setenv("SMTP_DOMAIN_DELAY", "0")

    server = MagicMock()
    server.rcpt.side_effect = [(250, b"OK"), (550, b"No such user")]

    with patch("checker.checks.smtp.dns.resolver.resolve", return_value=[_make_mx()]):
        with patch("checker.checks.smtp.smtplib.SMTP", return_value=server):
            assert smtp.check("user@example.com") is None

    server.ehlo.assert_called_once()
    server.mail.assert_called_once()
    assert server.rcpt.call_count == 2
    server.quit.assert_called_once()
    server.data.assert_not_called()


def test_mailbox_not_found(monkeypatch):
    monkeypatch.setenv("SMTP_CHECK_ENABLED", "true")
    monkeypatch.setenv("SMTP_DOMAIN_DELAY", "0")

    server = MagicMock()
    server.rcpt.return_value = (550, b"User unknown")

    with patch("checker.checks.smtp.dns.resolver.resolve", return_value=[_make_mx()]):
        with patch("checker.checks.smtp.smtplib.SMTP", return_value=server):
            assert smtp.check("missing@example.com") == ("invalid", "Mailbox does not exist")


def test_catch_all_domain(monkeypatch):
    monkeypatch.setenv("SMTP_CHECK_ENABLED", "true")
    monkeypatch.setenv("SMTP_DOMAIN_DELAY", "0")

    server = MagicMock()
    server.rcpt.side_effect = [(250, b"OK"), (250, b"OK")]

    with patch("checker.checks.smtp.dns.resolver.resolve", return_value=[_make_mx()]):
        with patch("checker.checks.smtp.smtplib.SMTP", return_value=server):
            assert smtp.check("user@example.com") == ("risky", "Catch-all domain")


def test_blocked_or_deferred(monkeypatch):
    monkeypatch.setenv("SMTP_CHECK_ENABLED", "true")
    monkeypatch.setenv("SMTP_DOMAIN_DELAY", "0")

    server = MagicMock()
    server.rcpt.return_value = (450, b"Try again later")

    with patch("checker.checks.smtp.dns.resolver.resolve", return_value=[_make_mx()]):
        with patch("checker.checks.smtp.smtplib.SMTP", return_value=server):
            assert smtp.check("user@example.com") == ("risky", "SMTP check blocked or deferred")


def test_timeout(monkeypatch):
    monkeypatch.setenv("SMTP_CHECK_ENABLED", "true")
    monkeypatch.setenv("SMTP_DOMAIN_DELAY", "0")

    with patch("checker.checks.smtp.dns.resolver.resolve", return_value=[_make_mx()]):
        with patch("checker.checks.smtp.smtplib.SMTP", side_effect=TimeoutError("timed out")):
            assert smtp.check("user@example.com") == ("risky", "SMTP timeout")


def test_rate_limits_per_domain(monkeypatch):
    monkeypatch.setenv("SMTP_CHECK_ENABLED", "true")
    monkeypatch.setenv("SMTP_DOMAIN_DELAY", "2.0")

    server = MagicMock()
    server.rcpt.side_effect = [
        (250, b"OK"), (550, b"No"),
        (250, b"OK"), (550, b"No"),
    ]

    with patch("checker.checks.smtp.dns.resolver.resolve", return_value=[_make_mx()]):
        with patch("checker.checks.smtp.smtplib.SMTP", return_value=server):
            with patch("checker.checks.smtp.time.monotonic", side_effect=[10.0, 10.0, 10.5, 10.5]):
                with patch("checker.checks.smtp.time.sleep") as mock_sleep:
                    assert smtp.check("a@example.com") is None
                    assert smtp.check("b@example.com") is None
                    mock_sleep.assert_called_once_with(1.5)
