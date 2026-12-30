from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "disposable_domains.txt"


def _load_domains():
    domains = set()
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        domain = line.strip().lower()
        if domain and not domain.startswith("#"):
            domains.add(domain)
    return domains


DISPOSABLE_DOMAINS = _load_domains()


def check(email):
    domain = email.split("@")[1].lower()
    if domain in DISPOSABLE_DOMAINS:
        return ("risky", "Disposable email domain")
    return None
