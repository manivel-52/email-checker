from types import SimpleNamespace
from unittest.mock import patch

import dns.resolver

from checker.checks import disposable, domain, role, smtp, syntax
from checker.pipeline import CHECKS, check_email


def test_stops_on_invalid_syntax():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        assert check_email("not-an-email") == ("invalid", "Wrong format")
        mock_resolve.assert_not_called()


def test_returns_invalid_on_nxdomain():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = dns.resolver.NXDOMAIN()
        assert check_email("user@missing.example") == ("invalid", "Domain does not exist")


def test_returns_risky_on_no_mx():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = dns.resolver.NoAnswer()
        assert check_email("user@nomx.example") == ("risky", "No MX record")


def test_returns_valid_when_all_pass():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [SimpleNamespace(exchange="mail.example.com.")]
        assert check_email("user@example.com") == ("valid", "Format and domain OK")


def test_checks_order():
    assert CHECKS == [syntax, domain, disposable, smtp, role]


def test_returns_risky_on_disposable():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [SimpleNamespace(exchange="mail.mailinator.com.")]
        assert check_email("user@mailinator.com") == ("risky", "Disposable email domain")


def test_returns_risky_on_role():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [SimpleNamespace(exchange="mail.example.com.")]
        assert check_email("info@example.com") == ("risky", "Role-based email address")


def test_disposable_runs_before_role():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [SimpleNamespace(exchange="mail.mailinator.com.")]
        assert check_email("info@mailinator.com") == ("risky", "Disposable email domain")
