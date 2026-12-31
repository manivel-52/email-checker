from .checks import syntax, domain, disposable, smtp, role

CHECKS = [syntax, domain, disposable, smtp, role]

def check_email(email):
    for step in CHECKS:
        result = step.check(email)
        if result:
            return result
    if smtp._is_enabled():
        return ("valid", "Format, domain and mailbox accepted")
    return ("valid", "Format and domain OK")