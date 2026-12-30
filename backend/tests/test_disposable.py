import pytest

from checker.checks import disposable


@pytest.mark.parametrize(
    "email",
    [
        "user@mailinator.com",
        "user@TEMPMAIL.COM",
        "user@yopmail.com",
    ],
)
def test_disposable_domains_are_risky(email):
    assert disposable.check(email) == ("risky", "Disposable email domain")


def test_normal_domain_passes():
    assert disposable.check("user@example.com") is None
