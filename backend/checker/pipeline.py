from .checks import syntax, domain

CHECKS = [syntax, domain]

def check_email(email):
    for step in CHECKS:
        result = step.check(email)
        if result:
            return result
    return ("valid", "Format and domain OK")