import pytest

from checker.checks import domain


@pytest.fixture(autouse=True)
def clear_domain_cache():
    domain.clear_cache()
