import pytest

from checker.checks import role


@pytest.mark.parametrize(
    "email",
    [
        "info@example.com",
        "admin@example.com",
        "support@example.com",
        "sales@example.com",
        "ADMIN@example.com",
    ],
)
def test_role_addresses_are_risky(email):
    assert role.check(email) == ("risky", "Role-based email address")


def test_personal_address_passes():
    assert role.check("alice@example.com") is None
