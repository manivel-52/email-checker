from types import SimpleNamespace
from unittest.mock import patch

import dns.resolver

from checker.checks import domain


def make_mx(exchange):
    return SimpleNamespace(exchange=exchange)


def test_valid_mx_record():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [make_mx("mail.example.com.")]
        assert domain.check("user@example.com") is None
        mock_resolve.assert_called_once_with("example.com", "MX")


def test_nxdomain():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = dns.resolver.NXDOMAIN()
        assert domain.check("user@missing.example") == ("invalid", "Domain does not exist")


def test_no_mx_record():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = dns.resolver.NoAnswer()
        assert domain.check("user@nomx.example") == ("risky", "No MX record")


def test_dns_error():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = RuntimeError("DNS timeout")
        assert domain.check("user@error.example") == ("risky", "Could not check domain")


def test_null_mx_record():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [make_mx(".")]
        assert domain.check("user@nullmx.example") == ("invalid", "Domain does not accept mail")


def test_mixed_null_and_valid_mx():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [make_mx("."), make_mx("mail.example.com.")]
        assert domain.check("user@example.com") is None


def test_caches_domain_lookup():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.return_value = [make_mx("mail.example.com.")]
        assert domain.check("alice@example.com") is None
        assert domain.check("bob@EXAMPLE.COM") is None
        mock_resolve.assert_called_once_with("example.com", "MX")


def test_does_not_cache_transient_dns_error():
    with patch("checker.checks.domain.dns.resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = [
            RuntimeError("DNS timeout"),
            [make_mx("mail.example.com.")],
        ]
        assert domain.check("alice@flaky.example") == ("risky", "Could not check domain")
        assert domain.check("bob@flaky.example") is None
        assert mock_resolve.call_count == 2
