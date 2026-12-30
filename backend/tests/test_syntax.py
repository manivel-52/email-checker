import pytest

from checker.checks import syntax


@pytest.mark.parametrize(
    "email",
    [
        "user@example.com",
        "first.last+tag@sub.example.co.uk",
        "user_123@my-domain.io",
        "a%b'c@example.org",
    ],
)
def test_valid_emails(email):
    assert syntax.check(email) is None


@pytest.mark.parametrize(
    "email",
    [
        "",
        "plainaddress",
        "@example.com",
        "user@",
        "user@example",
        "user@example.c",
        "user name@example.com",
        "user@@example.com",
        "user@.example.com",
    ],
)
def test_invalid_emails(email):
    assert syntax.check(email) == ("invalid", "Wrong format")
