import dns.resolver

MAX_CACHE_SIZE = 4096
_DOMAIN_CACHE = {}


def clear_cache():
    _DOMAIN_CACHE.clear()


def check(email):
    domain = email.split("@")[1].lower()
    if domain in _DOMAIN_CACHE:
        return _DOMAIN_CACHE[domain]

    try:
        records = dns.resolver.resolve(domain, "MX")
    except dns.resolver.NXDOMAIN:
        result = ("invalid", "Domain does not exist")
    except dns.resolver.NoAnswer:
        result = ("risky", "No MX record")
    except Exception:
        return ("risky", "Could not check domain")
    else:
        if all(str(r.exchange) == "." for r in records):
            result = ("invalid", "Domain does not accept mail")
        else:
            result = None

    if len(_DOMAIN_CACHE) >= MAX_CACHE_SIZE:
        _DOMAIN_CACHE.clear()
    _DOMAIN_CACHE[domain] = result
    return result
