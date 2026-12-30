import dns.resolver

def check(email):
    domain = email.split("@")[1]
    try:
        records = dns.resolver.resolve(domain, "MX")
    except dns.resolver.NXDOMAIN:
        return ("invalid", "Domain does not exist")
    except dns.resolver.NoAnswer:
        return ("risky", "No MX record")
    except Exception:
        return ("risky", "Could not check domain")
    if all(str(r.exchange) == "." for r in records):
        return ("invalid", "Domain does not accept mail")
    return None